"""Agrupación de conceptos en partidas y cálculo de costo (M3) — funciones puras.

Agrupación genérica por ``(acero, acabado, MEDIDA mostrada)`` SIN catálogo de
aceros (ver CLAUDE.md §4.1). El recubrimiento NO entra en la llave pero sí en la
seriación.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field

from app.domain.conversions import ConversionTables, convertir_medida, default_tables
from app.models import FacturaDoc, LineaProforma, Orden, Partida, ProformaDoc


def seriacion(acero: str, acabado: str, recubrimiento: str) -> str:
    """``f"{acero} {acabado}{recub}"`` (recub pegado): ``304 2B``, ``430 P3LFC``."""

    return f"{acero} {acabado}{recubrimiento}".rstrip()


@dataclass
class _Grupo:
    acero: str
    acabado: str
    recubrimiento: str
    calibre: str
    medida: str
    espesor_mm: float
    ancho_mm: float
    orden_acero: int
    total: float = 0.0
    empaques: list[str] = field(default_factory=list)
    motivos: list[str] = field(default_factory=list)
    needs_review: bool = False


def agrupar_partidas(
    factura: FacturaDoc,
    proforma: ProformaDoc | list[LineaProforma],
    tables: ConversionTables | None = None,
) -> Orden:
    """Construye la :class:`Orden` (partidas + totales) de una factura."""

    t = tables or default_tables()
    lineas = proforma.lineas if isinstance(proforma, ProformaDoc) else list(proforma)

    # Piezas y tarimas por empaque desde la proforma.
    piezas_por_emp: dict[str, int] = defaultdict(int)
    tarimas_por_emp: dict[str, int] = defaultdict(int)
    for ln in lineas:
        piezas_por_emp[ln.empaque] += ln.piezas
        tarimas_por_emp[ln.empaque] += 1

    grupos: dict[tuple[object, ...], _Grupo] = {}
    orden_acero: dict[str, int] = {}
    avisos: list[str] = []

    for c in factura.conceptos:
        mc = convertir_medida(c.espesor_mm, c.ancho_mm, c.largo, t)
        calibre = mc.calibre_o_fraccion or f"? {c.espesor_mm}mm"
        # Llave de agrupación: acero + acabado + medida mostrada (calibre + medida_str).
        # En revisión, incluir el espesor crudo para no fusionar medidas desconocidas.
        key: tuple[object, ...]
        if mc.needs_review and mc.calibre_o_fraccion is None:
            key = (c.acero, c.acabado, "REVIEW", round(c.espesor_mm, 3), mc.medida_str)
        else:
            key = (c.acero, c.acabado, calibre, mc.medida_str)

        if c.acero not in orden_acero:
            orden_acero[c.acero] = len(orden_acero)

        g = grupos.get(key)
        if g is None:
            g = _Grupo(
                acero=c.acero,
                acabado=c.acabado,
                recubrimiento=c.recubrimiento,
                calibre=calibre,
                medida=mc.medida_str,
                espesor_mm=c.espesor_mm,
                ancho_mm=c.ancho_mm,
                orden_acero=orden_acero[c.acero],
            )
            grupos[key] = g
        g.total += c.importe
        g.empaques.append(c.empaque)
        if mc.needs_review:
            g.needs_review = True
            if mc.motivo:
                g.motivos.append(f"{c.empaque}: {mc.motivo}")
        # Recubrimiento inconsistente dentro del grupo (no agrupa, pero se muestra).
        if c.recubrimiento != g.recubrimiento:
            g.motivos.append(
                f"recubrimiento distinto en grupo: {g.recubrimiento!r} vs {c.recubrimiento!r}"
            )
            g.needs_review = True

    partidas: list[Partida] = []
    for g in grupos.values():
        piezas = sum(piezas_por_emp.get(e, 0) for e in g.empaques)
        tarimas = sum(tarimas_por_emp.get(e, 0) for e in g.empaques)
        motivos = list(g.motivos)
        needs_review = g.needs_review
        sin_proforma = [e for e in g.empaques if e not in piezas_por_emp]
        if sin_proforma:
            needs_review = True
            motivos.append(
                "sin línea de proforma para: " + ", ".join(sorted(set(sin_proforma)))
            )
        costo: float | None
        if piezas > 0:
            costo = round(g.total / piezas, 2)
        else:
            costo = None
            needs_review = True
            motivos.append("PIEZAS = 0: no se puede calcular costo")

        partidas.append(
            Partida(
                calibre=g.calibre,
                seriacion=seriacion(g.acero, g.acabado, g.recubrimiento),
                medida=g.medida,
                piezas=piezas,
                tarimas=tarimas,
                total=round(g.total, 2),
                costo=costo,
                needs_review=needs_review,
                motivos=motivos,
                empaques=list(g.empaques),
            )
        )

    # Orden de salida: seguir la aparición física en la proforma para capturar en
    # SAP "de corrido". La clave de cada partida es el índice de su PRIMERA línea en
    # la secuencia leída de la proforma (ya viene en orden de documento, página tras
    # página). Las partidas sin línea en la proforma van al final, conservando su
    # orden estable de construcción (sort estable de Python).
    primer_indice: dict[str, int] = {}
    for i, ln in enumerate(lineas):
        primer_indice.setdefault(ln.empaque, i)
    sin_proforma_pos = len(lineas)

    def _pos_en_proforma(p: Partida) -> int:
        indices = [primer_indice[e] for e in p.empaques if e in primer_indice]
        return min(indices) if indices else sin_proforma_pos

    partidas.sort(key=_pos_en_proforma)

    orden = Orden(
        oc_ant=factura.oc_ant,
        remision=factura.remision,
        factura=factura.folio,
        serie=factura.serie,
        subtotal_cfdi=factura.subtotal,
        partidas=partidas,
        total_piezas=sum(p.piezas for p in partidas),
        total_tarimas=sum(p.tarimas for p in partidas),
        total_importe=round(sum(p.total for p in partidas), 2),
        needs_review=any(p.needs_review for p in partidas),
        avisos=avisos,
    )
    return orden

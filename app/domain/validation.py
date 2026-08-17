"""Validaciones / cuadres (M4) — marcan ``needs_review`` y avisos, nunca abortan."""

from __future__ import annotations

from app.models import FacturaDoc, Orden, ProformaDoc

# Tolerancia de cuadre de importe (centavos por redondeo acumulado).
CUADRE_TOLERANCIA = 0.05
# Tolerancia de cuadre de peso en toneladas (TotalTN trae 3 decimales).
TN_TOLERANCIA = 0.01


def validar_orden(
    orden: Orden,
    factura: FacturaDoc | None = None,
    proforma: ProformaDoc | None = None,
) -> Orden:
    """Aplica validaciones de cuadre sobre una orden ya agrupada.

    Cuadres contra los totales de control que el propio comprobante provee, para
    que cualquier fallo de lectura (PDF defectuoso, línea perdida, formato raro) se
    detecte y avise en lugar de entregar un número incorrecto en silencio:

    - Σ importe del bloque ≠ ``SubTotal`` del CFDI → descuadre (revisión).
    - Σ ``Cantidad`` (TN) de los conceptos ≠ ``TotalTN`` de la addenda → revisión.
    - Conceptos del CFDI sin línea cruzada en la proforma → revisión.
    """

    avisos = list(orden.avisos)

    if orden.subtotal_cfdi is not None:
        diff = round(orden.total_importe - orden.subtotal_cfdi, 2)
        if abs(diff) > CUADRE_TOLERANCIA:
            orden.needs_review = True
            avisos.append(
                f"Descuadre: Σ importes {orden.total_importe:.2f} ≠ "
                f"SubTotal CFDI {orden.subtotal_cfdi:.2f} (dif {diff:+.2f})."
            )

    if factura is not None:
        _reconciliar_factura(orden, factura, proforma, avisos)

    for p in orden.partidas:
        if p.needs_review:
            detalle = "; ".join(p.motivos) if p.motivos else "revisar"
            avisos.append(f"Partida {p.seriacion} {p.calibre} {p.medida}: {detalle}")

    if not orden.partidas:
        orden.needs_review = True
        avisos.append("La factura no produjo partidas (¿XML/proforma vacíos?).")

    orden.needs_review = orden.needs_review or any(p.needs_review for p in orden.partidas)
    orden.avisos = avisos
    return orden


def _reconciliar_factura(
    orden: Orden,
    factura: FacturaDoc,
    proforma: ProformaDoc | None,
    avisos: list[str],
) -> None:
    """Cuadres adicionales usando los totales de control del CFDI/addenda."""

    # Peso: Σ Cantidad (TN) de los conceptos vs TotalTN declarado en la addenda.
    if factura.total_tn is not None:
        suma_tn = round(sum(c.cantidad_tn for c in factura.conceptos), 3)
        diff_tn = round(suma_tn - factura.total_tn, 3)
        if abs(diff_tn) > TN_TOLERANCIA:
            orden.needs_review = True
            avisos.append(
                f"Descuadre de peso: Σ Cantidad {suma_tn:.3f} TN ≠ "
                f"TotalTN addenda {factura.total_tn:.3f} TN (dif {diff_tn:+.3f})."
            )

    # Cruce conceptos↔proforma: todo concepto del CFDI debe tener su línea física.
    if proforma is not None:
        emp_xml = {c.empaque for c in factura.conceptos}
        emp_pf = {ln.empaque for ln in proforma.lineas}
        sin_proforma = sorted(emp_xml - emp_pf)
        if sin_proforma:
            orden.needs_review = True
            avisos.append(
                f"Conteo: {len(emp_xml)} conceptos en el CFDI vs "
                f"{len(emp_xml) - len(sin_proforma)} cruzados con la proforma; "
                f"sin línea: {', '.join(sin_proforma)}."
            )
        # Líneas de la proforma con código que no existe en el CFDI (posible mala lectura).
        sin_cfdi = sorted(emp_pf - emp_xml)
        if sin_cfdi:
            orden.needs_review = True
            avisos.append(
                f"Líneas de proforma sin concepto en el CFDI: {', '.join(sin_cfdi)}."
            )

"""Orquestación: de archivos crudos (XML/PDF) a :class:`Resultado`.

Detecta el tipo de cada archivo, agrupa por factura (Folio) y produce una orden
por factura. Nunca aborta el lote por una factura mala: registra avisos.
"""

from __future__ import annotations

import logging

from app.domain.grouping import agrupar_partidas
from app.domain.validation import validar_orden
from app.models import FacturaDoc, Orden, ProformaDoc, Resultado
from app.parsers.outokumpu import _extract_text
from app.parsers.registry import es_proforma_pdf, es_xml_cfdi, parser_para_xml

logger = logging.getLogger(__name__)


def clasificar_archivo(nombre: str, data: bytes) -> str:
    """Devuelve ``"factura_xml"`` | ``"proforma"`` | ``"factura_pdf"`` | ``"desconocido"``."""

    if es_xml_cfdi(data):
        return "factura_xml"
    if data[:5] == b"%PDF-":
        try:
            text = _extract_text(data)
        except Exception:  # noqa: BLE001 - PDF corrupto: no abortar
            logger.warning("No se pudo leer el PDF %s", nombre)
            return "desconocido"
        return "proforma" if es_proforma_pdf(text) else "factura_pdf"
    # Fallback por extensión.
    low = nombre.lower()
    if low.endswith(".xml"):
        return "factura_xml"
    if low.endswith(".pdf"):
        return "factura_pdf"
    return "desconocido"


def _emparejar_proforma(
    factura: FacturaDoc, proformas: list[ProformaDoc]
) -> ProformaDoc | None:
    """Encuentra la proforma que corresponde a una factura."""

    # 1) Por folio (No. de documento compartido).
    for pf in proformas:
        if pf.folio and pf.folio == factura.folio:
            return pf
    # 2) Por intersección de códigos de empaque.
    codigos = {c.empaque for c in factura.conceptos}
    for pf in proformas:
        if codigos & {ln.empaque for ln in pf.lineas}:
            return pf
    # 3) Si solo hay una proforma, usarla.
    if len(proformas) == 1:
        return proformas[0]
    return None


def procesar_archivos(archivos: list[tuple[str, bytes]]) -> Resultado:
    """Procesa un lote de archivos y devuelve las órdenes + avisos."""

    facturas: list[FacturaDoc] = []
    proformas: list[ProformaDoc] = []
    avisos: list[str] = []

    for nombre, data in archivos:
        tipo = clasificar_archivo(nombre, data)
        try:
            if tipo == "factura_xml":
                parser = parser_para_xml(data)
                facturas.append(parser.parse_factura_xml(data))
            elif tipo == "proforma":
                parser = parser_para_xml(b"")  # default Outokumpu
                proformas.append(parser.parse_proforma_doc(data))
            elif tipo == "factura_pdf":
                parser = parser_para_xml(b"")
                facturas.append(parser.parse_factura_pdf(data))
                avisos.append(
                    f"{nombre}: factura leída de PDF (respaldo frágil; se prefiere XML)."
                )
            else:
                avisos.append(f"{nombre}: tipo de archivo no reconocido; ignorado.")
        except Exception as exc:  # noqa: BLE001 - no abortar el lote
            logger.exception("Error procesando %s", nombre)
            avisos.append(f"{nombre}: error al procesar ({exc}).")

    # Preferir XML sobre PDF cuando hay dos facturas del mismo folio.
    facturas = _preferir_xml(facturas, avisos)

    ordenes: list[Orden] = []
    for factura in facturas:
        pf = _emparejar_proforma(factura, proformas)
        if pf is None:
            avisos.append(
                f"Factura {factura.folio}: sin proforma; piezas/tarimas en 0 (revisión)."
            )
            pf = ProformaDoc(folio=factura.folio, lineas=[])
        orden = validar_orden(agrupar_partidas(factura, pf), factura, pf)
        ordenes.append(orden)

    if not facturas:
        avisos.append("No se recibió ninguna factura (XML o PDF).")

    return Resultado(ordenes=ordenes, avisos=avisos)


def _preferir_xml(facturas: list[FacturaDoc], avisos: list[str]) -> list[FacturaDoc]:
    """Si llega XML y PDF del mismo folio, conservar el XML."""

    by_folio: dict[str, FacturaDoc] = {}
    for f in facturas:
        existente = by_folio.get(f.folio)
        if existente is None:
            by_folio[f.folio] = f
        elif existente.fuente == "pdf" and f.fuente == "xml":
            by_folio[f.folio] = f
            avisos.append(f"Factura {f.folio}: se usa el XML en lugar del PDF.")
        elif existente.fuente == "xml" and f.fuente == "pdf":
            avisos.append(f"Factura {f.folio}: se ignora el PDF (ya hay XML).")
    return list(by_folio.values())

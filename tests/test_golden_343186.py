"""Caso DORADO ROLLO — Factura 343186. Reproduce docs/salida_esperada_343186.md."""

from __future__ import annotations

from app.domain.grouping import agrupar_partidas
from app.domain.validation import validar_orden
from app.parsers.outokumpu import OutokumpuParser

parser = OutokumpuParser()

ESPERADO = {
    ("CAL. 20", "430 R3PF4", "4' X ROLLO", 1, 1, 103855.77, 103855.77),
    ("CAL. 24", "430 R3PF4", "3' X ROLLO", 1, 1, 133488.93, 133488.93),
}


def _build(xml: bytes, pdf: bytes):
    factura = parser.parse_factura_xml(xml)
    proforma = parser.parse_proforma_doc(pdf)
    return validar_orden(agrupar_partidas(factura, proforma), factura, proforma)


def test_encabezado(xml_343186: bytes, proforma_343186: bytes) -> None:
    orden = _build(xml_343186, proforma_343186)
    assert orden.oc_ant == "21005132"
    assert orden.remision == "44270"
    assert orden.factura == "343186"


def test_dos_partidas_rollo(xml_343186: bytes, proforma_343186: bytes) -> None:
    orden = _build(xml_343186, proforma_343186)
    assert len(orden.partidas) == 2
    obtenido = {
        (p.calibre, p.seriacion, p.medida, p.piezas, p.tarimas, p.total, p.costo)
        for p in orden.partidas
    }
    assert obtenido == ESPERADO


def test_totales(xml_343186: bytes, proforma_343186: bytes) -> None:
    orden = _build(xml_343186, proforma_343186)
    assert orden.total_piezas == 2
    assert orden.total_tarimas == 2
    assert orden.total_importe == 237344.70
    assert orden.subtotal_cfdi == 237344.70
    assert orden.needs_review is False

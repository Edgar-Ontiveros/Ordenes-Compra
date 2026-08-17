"""Caso DORADO PLACA — Factura 343184.

Placa 1/4" con código de producto de prefijo ``P`` (P012002600); confirma que el
parser reconoce prefijos distintos de H/B y procesa la orden sin avisos de revisión.
"""

from __future__ import annotations

from app.domain.grouping import agrupar_partidas
from app.domain.validation import validar_orden
from app.parsers.outokumpu import OutokumpuParser

parser = OutokumpuParser()

ESPERADO = {
    ('1/4"', "304 1", "4' X 10'", 13, 1, 140139.23, 10779.94),
}


def _build(xml: bytes, pdf: bytes):
    factura = parser.parse_factura_xml(xml)
    proforma = parser.parse_proforma_doc(pdf)
    return validar_orden(agrupar_partidas(factura, proforma), factura, proforma)


def test_encabezado(xml_343184: bytes, proforma_343184: bytes) -> None:
    orden = _build(xml_343184, proforma_343184)
    assert orden.oc_ant == "21005131"
    assert orden.remision == "5088"
    assert orden.factura == "343184"


def test_una_partida_placa(xml_343184: bytes, proforma_343184: bytes) -> None:
    orden = _build(xml_343184, proforma_343184)
    assert len(orden.partidas) == 1
    obtenido = {
        (p.calibre, p.seriacion, p.medida, p.piezas, p.tarimas, p.total, p.costo)
        for p in orden.partidas
    }
    assert obtenido == ESPERADO


def test_totales_sin_revision(xml_343184: bytes, proforma_343184: bytes) -> None:
    orden = _build(xml_343184, proforma_343184)
    assert orden.total_piezas == 13
    assert orden.total_tarimas == 1
    assert orden.total_importe == 140139.23
    assert orden.subtotal_cfdi == 140139.23
    assert orden.needs_review is False

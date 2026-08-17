"""Caso DORADO PRINCIPAL — Factura 343185 (lámina, multi-partida, multi-tarima).

Reproduce docs/salida_esperada_343185.md. El orden de filas histórico se tecleó a
mano y no es reproducible por regla; por eso se compara el CONTENIDO de las partidas
como conjunto, más los totales y las filas multi-tarima específicas.
"""

from __future__ import annotations

from app.domain.grouping import agrupar_partidas
from app.domain.validation import validar_orden
from app.parsers.outokumpu import OutokumpuParser

parser = OutokumpuParser()

# (calibre, seriacion, medida, piezas, tarimas, total, costo)
ESPERADO = {
    ("CAL. 12", "304 2B", "4' X 10'", 18, 1, 94862.40, 5270.13),
    ("CAL. 14", "304 2B", "4' X 10'", 38, 1, 145673.06, 3833.50),
    ("CAL. 16", "304 2B", "4' X 10'", 212, 4, 643530.97, 3035.52),
    ("CAL. 18", "304 2B", "4' X 10'", 132, 2, 332988.59, 2522.64),
    ("CAL. 20", "304 2B", "4' X 10'", 59, 1, 107730.94, 1825.95),
    ("CAL. 18", "430 P3LFC", "3' X 10'", 42, 1, 57005.19, 1357.27),
    ("CAL. 20", "430 P3LFC", "4' X 10'", 99, 1, 127709.52, 1290.00),
    ("CAL. 18", "430 P3LFC", "4' X 10'", 171, 3, 287369.38, 1680.52),
}


def _build(xml: bytes, pdf: bytes):
    factura = parser.parse_factura_xml(xml)
    proforma = parser.parse_proforma_doc(pdf)
    return validar_orden(agrupar_partidas(factura, proforma), factura, proforma)


def test_encabezado(xml_343185: bytes, proforma_343185: bytes) -> None:
    orden = _build(xml_343185, proforma_343185)
    assert orden.oc_ant == "21005403"
    assert orden.remision == "5088"
    assert orden.factura == "343185"


def test_ocho_partidas_y_contenido(xml_343185: bytes, proforma_343185: bytes) -> None:
    orden = _build(xml_343185, proforma_343185)
    assert len(orden.partidas) == 8
    obtenido = {
        (p.calibre, p.seriacion, p.medida, p.piezas, p.tarimas, p.total, p.costo)
        for p in orden.partidas
    }
    assert obtenido == ESPERADO


def test_totales(xml_343185: bytes, proforma_343185: bytes) -> None:
    orden = _build(xml_343185, proforma_343185)
    assert orden.total_piezas == 771
    assert orden.total_tarimas == 14
    assert orden.total_importe == 1796870.05
    # Cuadre con SubTotal del CFDI.
    assert orden.subtotal_cfdi == 1796870.05
    assert orden.needs_review is False


def test_partidas_multitarima(xml_343185: bytes, proforma_343185: bytes) -> None:
    orden = _build(xml_343185, proforma_343185)
    by = {(p.calibre, p.seriacion, p.medida): p for p in orden.partidas}
    cal16 = by[("CAL. 16", "304 2B", "4' X 10'")]
    assert cal16.piezas == 212 and cal16.tarimas == 4 and cal16.costo == 3035.52
    cal18_430 = by[("CAL. 18", "430 P3LFC", "4' X 10'")]
    assert cal18_430.piezas == 171 and cal18_430.tarimas == 3 and cal18_430.costo == 1680.52


def test_no_se_incluye_skid(xml_343185: bytes, proforma_343185: bytes) -> None:
    # El "Cargo por Skid Emp." no aporta tarimas: total 14, no 15.
    orden = _build(xml_343185, proforma_343185)
    assert orden.total_tarimas == 14

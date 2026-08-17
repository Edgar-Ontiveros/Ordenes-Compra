"""Caso DORADO 343333 — regresión del bug del parser de proforma.

Una línea de producto (H271152600) quedaba en un renglón cuyos caracteres se
fusionaban con un renglón-bandera casi vacío situado 2.45 pt arriba; ``extract_text``
intercalaba espacios dentro del código y la línea se perdía en silencio, inflando el
costo por pieza de la partida CAL. 14. Reproduce docs/salida_esperada_343333.md.
"""

from __future__ import annotations

from app.domain.grouping import agrupar_partidas
from app.domain.validation import validar_orden
from app.parsers.outokumpu import OutokumpuParser

parser = OutokumpuParser()

# (calibre, seriacion, medida, piezas, tarimas, total, costo)
ESPERADO = {
    ("CAL. 24", "304 2B", "4' X 10'", 136, 2, 191565.76, 1408.57),
    ("CAL. 14", "304 2B", "4' X 10'", 175, 6, 660632.70, 3775.04),
    ("CAL. 16", "304 2B", "4' X 10'", 53, 1, 159392.20, 3007.40),
}


def _build(xml: bytes, pdf: bytes):
    factura = parser.parse_factura_xml(xml)
    proforma = parser.parse_proforma_doc(pdf)
    return validar_orden(agrupar_partidas(factura, proforma), factura, proforma)


def test_encabezado(xml_343333: bytes, proforma_343333: bytes) -> None:
    orden = _build(xml_343333, proforma_343333)
    assert orden.oc_ant == "21005403"
    assert orden.remision == "5110"
    assert orden.factura == "343333"


def test_linea_antes_perdida_se_lee(xml_343333: bytes, proforma_343333: bytes) -> None:
    # La línea H271152600 (14 piezas) ahora SÍ se lee de la proforma.
    proforma = parser.parse_proforma_doc(proforma_343333)
    por_codigo = {ln.empaque: ln.piezas for ln in proforma.lineas}
    assert por_codigo.get("H271152600") == 14
    assert len(proforma.lineas) == 9


def test_tres_partidas_y_contenido(xml_343333: bytes, proforma_343333: bytes) -> None:
    orden = _build(xml_343333, proforma_343333)
    assert len(orden.partidas) == 3
    obtenido = {
        (p.calibre, p.seriacion, p.medida, p.piezas, p.tarimas, p.total, p.costo)
        for p in orden.partidas
    }
    assert obtenido == ESPERADO


def test_totales_y_cuadre_sin_revision(
    xml_343333: bytes, proforma_343333: bytes
) -> None:
    orden = _build(xml_343333, proforma_343333)
    assert orden.total_piezas == 364
    assert orden.total_tarimas == 9
    assert orden.total_importe == 1011590.66
    assert orden.subtotal_cfdi == 1011590.66
    # Sin avisos de partida faltante ni descuadres: reconciliación cuadra.
    assert orden.needs_review is False
    assert orden.avisos == []

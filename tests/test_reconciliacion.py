"""Red de seguridad: las validaciones de reconciliación detectan fallos de lectura.

No basta con que cuadren cuando todo está bien; estos tests SIMULAN un fallo
(línea de proforma perdida, descuadre de peso, código sin concepto) y exigen que
el sistema lo marque para revisión con un aviso claro, en lugar de entregar un
número incorrecto en silencio.
"""

from __future__ import annotations

from app.domain.grouping import agrupar_partidas
from app.domain.validation import validar_orden
from app.models import LineaProforma, ProformaDoc
from app.parsers.outokumpu import OutokumpuParser

parser = OutokumpuParser()


def _docs(xml: bytes, pdf: bytes):
    return parser.parse_factura_xml(xml), parser.parse_proforma_doc(pdf)


def test_linea_de_proforma_faltante_se_detecta(
    xml_343333: bytes, proforma_343333: bytes
) -> None:
    """Si una línea no se lee, el cruce conceptos↔proforma debe avisar."""

    factura, proforma = _docs(xml_343333, proforma_343333)
    # Simula que el parser perdió la línea H271152600 (el bug original).
    recortada = ProformaDoc(
        folio=proforma.folio,
        lineas=[ln for ln in proforma.lineas if ln.empaque != "H271152600"],
    )
    assert len(recortada.lineas) == len(proforma.lineas) - 1

    orden = validar_orden(agrupar_partidas(factura, recortada), factura, recortada)

    assert orden.needs_review is True
    assert any("H271152600" in a and "sin línea" in a for a in orden.avisos)


def test_descuadre_de_peso_se_detecta(
    xml_343333: bytes, proforma_343333: bytes
) -> None:
    """Si Σ Cantidad (TN) ≠ TotalTN de la addenda, debe avisar (peso)."""

    factura, proforma = _docs(xml_343333, proforma_343333)
    assert factura.total_tn is not None
    factura.total_tn = factura.total_tn + 1.0  # TotalTN inconsistente

    orden = validar_orden(agrupar_partidas(factura, proforma), factura, proforma)

    assert orden.needs_review is True
    assert any("Descuadre de peso" in a for a in orden.avisos)


def test_linea_de_proforma_sin_concepto_se_detecta(
    xml_343333: bytes, proforma_343333: bytes
) -> None:
    """Una línea con código que no existe en el CFDI (mala lectura) debe avisar."""

    factura, proforma = _docs(xml_343333, proforma_343333)
    proforma.lineas.append(LineaProforma(empaque="H999999999", piezas=7))

    orden = validar_orden(agrupar_partidas(factura, proforma), factura, proforma)

    assert orden.needs_review is True
    assert any("H999999999" in a for a in orden.avisos)


def test_reconciliacion_cuadra_cuando_todo_esta_bien(
    xml_343333: bytes, proforma_343333: bytes
) -> None:
    """Caso de control: sin manipular, no debe haber avisos ni revisión."""

    factura, proforma = _docs(xml_343333, proforma_343333)
    orden = validar_orden(agrupar_partidas(factura, proforma), factura, proforma)
    assert orden.needs_review is False
    assert orden.avisos == []

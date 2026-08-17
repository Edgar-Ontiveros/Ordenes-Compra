"""M2: extracción de la proforma. Criterio de aceptación #4: 14 tarimas, sin skid."""

from __future__ import annotations

from app.parsers.outokumpu import OutokumpuParser

parser = OutokumpuParser()


def test_proforma_343185_14_lineas_sin_skid(proforma_343185: bytes) -> None:
    lineas = parser.parse_proforma(proforma_343185)
    # 14 líneas de producto = 14 tarimas (excluye "Cargo por Skid Emp." y subtotales).
    assert len(lineas) == 14
    # Suma de piezas == 771 (cuadre con el caso dorado).
    assert sum(line.piezas for line in lineas) == 771
    # Ningún empaque corresponde al skid (sin código de producto).
    assert all(line.empaque[0] in "HB" for line in lineas)


def test_proforma_343185_piezas_por_empaque(proforma_343185: bytes) -> None:
    lineas = parser.parse_proforma(proforma_343185)
    piezas = {}
    tarimas = {}
    for line in lineas:
        piezas[line.empaque] = piezas.get(line.empaque, 0) + line.piezas
        tarimas[line.empaque] = tarimas.get(line.empaque, 0) + 1
    # CAL.16 304 2B: 4 tarimas de 53 piezas c/u.
    for code in ("H272502600", "H272522600", "H272532600", "H272552600"):
        assert piezas[code] == 53
        assert tarimas[code] == 1
    # CAL.20 430: 99 piezas en 1 tarima.
    assert piezas["H231412600"] == 99
    # CAL.18 304: 2 tarimas de 66.
    assert piezas["H286122600"] == 66
    assert piezas["H286152600"] == 66


def test_proforma_343186_rollo_dos_lineas(proforma_343186: bytes) -> None:
    lineas = parser.parse_proforma(proforma_343186)
    assert len(lineas) == 2
    by_code = {line.empaque: line.piezas for line in lineas}
    assert by_code["B030642600"] == 1
    assert by_code["B043922600"] == 1


def test_proforma_reconoce_prefijo_p_y_otros() -> None:
    """Regresión 343184: el código puede empezar con cualquier letra, no solo H/B.

    La proforma de la placa 1/4" de la factura 343184 usa el código P012002600;
    antes el parser lo ignoraba (prefijo hardcodeado a H/B) y dejaba PIEZAS=0.
    """
    # Línea estilo proforma: el primer entero tras el código es PIEZAS.
    ln = parser._parse_linea_proforma("P012002600 13 PLACA 304 1 1/4")
    assert ln is not None
    assert ln.empaque == "P012002600"
    assert ln.piezas == 13
    # Otros prefijos arbitrarios (una o dos letras) también se reconocen.
    for code in ("P012002600", "A123456789", "ZZ987654321"):
        assert parser._parse_linea_proforma(f"{code} 7").empaque == code
    # Una línea sin código de producto sigue ignorándose (skid, subtotales...).
    assert parser._parse_linea_proforma("Cargo por Skid Emp. 1 1234.56") is None


def test_parse_factura_xml_343185(xml_343185: bytes) -> None:
    doc = parser.parse_factura_xml(xml_343185)
    assert doc.folio == "343185"
    assert doc.serie == "B"
    assert doc.oc_ant == "21005403"
    assert doc.remision == "5088"
    assert doc.subtotal == 1796870.05
    assert len(doc.conceptos) == 14
    # Importe cruzado por NoIdentificacion.
    by_code = {c.empaque: c for c in doc.conceptos}
    assert by_code["H228252600"].importe == 94862.40
    assert by_code["H228252600"].acero == "304"
    assert by_code["H228252600"].acabado == "2B"
    assert by_code["H228252600"].recubrimiento == ""
    assert by_code["H231412600"].recubrimiento == "LFC"


def test_parse_factura_xml_343186_rollo(xml_343186: bytes) -> None:
    doc = parser.parse_factura_xml(xml_343186)
    assert doc.folio == "343186"
    assert doc.oc_ant == "21005132"
    assert doc.remision == "44270"
    assert doc.subtotal == 237344.70
    by_code = {c.empaque: c for c in doc.conceptos}
    assert by_code["B030642600"].largo == "ROLLO"
    assert by_code["B030642600"].importe == 103855.77
    assert by_code["B030642600"].acabado == "R3"
    assert by_code["B030642600"].recubrimiento == "PF4"

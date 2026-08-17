"""M5/M6: salida xlsx (formato) y API end-to-end."""

from __future__ import annotations

import io

import openpyxl
from fastapi.testclient import TestClient

from app.io.xlsx_writer import escribir_xlsx_bytes
from app.main import app
from app.processing import procesar_archivos


def test_xlsx_formato_y_contenido(xml_343185: bytes, proforma_343185: bytes) -> None:
    resultado = procesar_archivos(
        [("f.xml", xml_343185), ("p.PDF", proforma_343185)]
    )
    xlsx = escribir_xlsx_bytes(resultado.ordenes)
    wb = openpyxl.load_workbook(io.BytesIO(xlsx))
    assert wb.sheetnames == ["343185"]
    ws = wb["343185"]
    # Encabezado.
    assert ws["A1"].value == "O.C. ANT"
    assert ws["C1"].value == 21005403
    assert ws["D1"].value == "REMISION"
    assert ws["E1"].value == 5088
    assert ws["F1"].value == "FACTURA #"
    assert ws["G1"].value == 343185
    # Headers canónicos.
    assert [ws.cell(row=2, column=c).value for c in range(1, 8)] == [
        "CALIBRE", "SERIACION", "MEDIDA ", "CANTIDAD DE PIEZAS", "# TARIMAS", "TOTAL ", "COSTO"
    ]
    # 8 partidas (filas 3..10), fila 11 = TOTAL.
    assert ws.cell(row=11, column=1).value == "TOTAL"
    # Sumas como fórmula.
    assert ws.cell(row=11, column=4).value == "=SUM(D3:D10)"
    # Verificar que alguna fila tiene COSTO como valor numérico (no fórmula por defecto).
    costos = [ws.cell(row=r, column=7).value for r in range(3, 11)]
    assert any(isinstance(v, (int, float)) for v in costos)


def test_xlsx_una_hoja_por_factura(
    xml_343185: bytes, proforma_343185: bytes, xml_343186: bytes, proforma_343186: bytes
) -> None:
    resultado = procesar_archivos(
        [
            ("f1.xml", xml_343185),
            ("p1.PDF", proforma_343185),
            ("f2.xml", xml_343186),
            ("p2.PDF", proforma_343186),
        ]
    )
    assert len(resultado.ordenes) == 2
    xlsx = escribir_xlsx_bytes(resultado.ordenes)
    wb = openpyxl.load_workbook(io.BytesIO(xlsx))
    assert set(wb.sheetnames) == {"343185", "343186"}


def test_api_procesar_y_descargar(xml_343186: bytes, proforma_343186: bytes) -> None:
    client = TestClient(app)
    resp = client.post(
        "/api/procesar",
        files=[
            ("archivos", ("f.xml", xml_343186, "text/xml")),
            ("archivos", ("p.PDF", proforma_343186, "application/pdf")),
        ],
    )
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["ordenes"]) == 1
    orden = data["ordenes"][0]
    assert orden["factura"] == "343186"
    assert orden["total_piezas"] == 2
    assert len(orden["partidas"]) == 2
    job = data["job"]
    assert job

    dl = client.get(f"/api/descargar/{job}")
    assert dl.status_code == 200
    assert dl.headers["content-type"].startswith(
        "application/vnd.openxmlformats"
    )
    wb = openpyxl.load_workbook(io.BytesIO(dl.content))
    assert "343186" in wb.sheetnames


def test_api_sin_archivos_devuelve_422_o_400() -> None:
    client = TestClient(app)
    resp = client.post("/api/procesar", files=[])
    # FastAPI valida que el campo requerido exista → 422.
    assert resp.status_code in (400, 422)

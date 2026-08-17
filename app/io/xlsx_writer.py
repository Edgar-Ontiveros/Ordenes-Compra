"""Escritura del .xlsx replicando el formato de samples/Formato_Ordenes.xlsx.

Una hoja por factura/orden. Orden canónico de columnas (plantilla EDITABLE):
``A=CALIBRE | B=SERIACION | C=MEDIDA | D=CANTIDAD DE PIEZAS | E=# TARIMAS | F=TOTAL | G=COSTO``.
"""

from __future__ import annotations

import io
import re

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.worksheet import Worksheet

from app.config import settings
from app.models import Orden

# Formatos de número observados en el archivo histórico.
FMT_MONEDA = r'_-"$"* #,##0.00_-;\-"$"* #,##0.00_-;_-"$"* "-"??_-;_-@_-'
FMT_COSTO_FORMULA = r'_-"$"* #,##0.000000000_-;\-"$"* #,##0.000000000_-;_-"$"* "-"??_-;_-@_-'

HEADERS = ["CALIBRE", "SERIACION", "MEDIDA ", "CANTIDAD DE PIEZAS", "# TARIMAS", "TOTAL ", "COSTO"]
COL_WIDTHS = {"A": 10.1, "B": 12.0, "C": 11.0, "D": 13.0, "E": 9.7, "F": 15.9, "G": 19.4}

REVIEW_FILL = PatternFill("solid", fgColor="FFFFC000")  # naranja = needs_review
BOLD = Font(bold=True)
CENTER = Alignment(horizontal="center")


def _sheet_title(orden: Orden, usados: set[str]) -> str:
    base = re.sub(r"[\[\]\:\*\?\/\\]", "_", orden.factura or "ORDEN")[:28] or "ORDEN"
    title = base
    i = 2
    while title in usados:
        title = f"{base[:25]} ({i})"
        i += 1
    usados.add(title)
    return title


def _escribir_hoja(ws: Worksheet, orden: Orden) -> None:
    # Fila 1: encabezado del bloque.
    ws["A1"] = "O.C. ANT"
    ws.merge_cells("A1:B1")
    ws["A1"].font = BOLD
    ws["C1"] = _maybe_int(orden.oc_ant)
    ws["C1"].font = BOLD
    ws["D1"] = "REMISION"
    ws["D1"].font = BOLD
    ws["E1"] = _maybe_int(orden.remision)
    ws["E1"].font = BOLD
    ws["F1"] = "FACTURA #"
    ws["F1"].font = BOLD
    ws["G1"] = _maybe_int(orden.factura)
    ws["G1"].font = BOLD

    # Fila 2: encabezados de columna.
    for col, header in enumerate(HEADERS, start=1):
        c = ws.cell(row=2, column=col, value=header)
        c.font = BOLD
        c.alignment = CENTER

    # Filas de datos.
    row = 3
    for p in orden.partidas:
        ws.cell(row=row, column=1, value=p.calibre)
        ws.cell(row=row, column=2, value=p.seriacion)
        ws.cell(row=row, column=3, value=p.medida)
        ws.cell(row=row, column=4, value=p.piezas)
        ws.cell(row=row, column=5, value=p.tarimas)
        ftotal = ws.cell(row=row, column=6, value=p.total)
        ftotal.number_format = FMT_MONEDA
        gcosto = ws.cell(row=row, column=7)
        if settings.costo_as_formula:
            gcosto.value = f'=IFERROR(F{row}/D{row},"")'
            gcosto.number_format = FMT_COSTO_FORMULA
        else:
            gcosto.value = p.costo
            gcosto.number_format = FMT_MONEDA
        if p.needs_review:
            for col in range(1, 8):
                ws.cell(row=row, column=col).fill = REVIEW_FILL
        row += 1

    # Fila TOTAL.
    total_row = row
    tcell = ws.cell(row=total_row, column=1, value="TOTAL")
    tcell.font = BOLD
    ws.merge_cells(start_row=total_row, start_column=1, end_row=total_row, end_column=3)
    ws.cell(row=total_row, column=4, value=f"=SUM(D3:D{total_row - 1})").font = BOLD
    ws.cell(row=total_row, column=5, value=f"=SUM(E3:E{total_row - 1})").font = BOLD
    ft = ws.cell(row=total_row, column=6, value=f"=SUM(F3:F{total_row - 1})")
    ft.font = BOLD
    ft.number_format = FMT_MONEDA

    for col_letter, width in COL_WIDTHS.items():
        ws.column_dimensions[col_letter].width = width


def _maybe_int(value: str | None) -> int | str | None:
    if value is None:
        return None
    return int(value) if value.isdigit() else value


def construir_workbook(ordenes: list[Orden]) -> Workbook:
    wb = Workbook()
    wb.remove(wb.active)
    usados: set[str] = set()
    for orden in ordenes:
        ws = wb.create_sheet(title=_sheet_title(orden, usados))
        _escribir_hoja(ws, orden)
    if not wb.worksheets:
        wb.create_sheet(title="VACIO")
    return wb


def escribir_xlsx_bytes(ordenes: list[Orden]) -> bytes:
    wb = construir_workbook(ordenes)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()

"""Contrato de parser por proveedor."""

from __future__ import annotations

from typing import Protocol

from app.models import FacturaDoc, LineaProforma, ProformaDoc


class SupplierParser(Protocol):
    """Un parser por proveedor sabe leer su factura y su proforma."""

    nombre: str

    def parse_factura_xml(self, xml_bytes: bytes) -> FacturaDoc:
        """Parsea el XML CFDI (fuente preferente)."""

    def parse_factura_pdf(self, pdf_bytes: bytes) -> FacturaDoc:
        """Parsea el PDF de la factura (respaldo)."""

    def parse_proforma(self, pdf_bytes: bytes) -> list[LineaProforma]:
        """Parsea la proforma/remisión (PDF) → líneas (tarimas)."""

    def parse_proforma_doc(self, pdf_bytes: bytes) -> ProformaDoc:
        """Parsea la proforma → folio + líneas (deduplicando copias)."""

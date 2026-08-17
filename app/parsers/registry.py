"""Selección de parser por proveedor (por ahora, solo Outokumpu)."""

from __future__ import annotations

import re

from lxml import etree

from app.parsers.base import SupplierParser
from app.parsers.outokumpu import OutokumpuParser

_OUTOKUMPU = OutokumpuParser()

# RFC emisor -> parser.
_BY_RFC: dict[str, SupplierParser] = {OutokumpuParser.rfc: _OUTOKUMPU}


def parser_para_xml(xml_bytes: bytes) -> SupplierParser:
    """Devuelve el parser adecuado según el RFC emisor del CFDI."""

    try:
        root = etree.fromstring(xml_bytes)
        emisor = root.find(".//{http://www.sat.gob.mx/cfd/4}Emisor")
        rfc = emisor.get("Rfc") if emisor is not None else None
    except etree.XMLSyntaxError:
        rfc = None
    if rfc and rfc in _BY_RFC:
        return _BY_RFC[rfc]
    # Por defecto Outokumpu (único proveedor soportado en el MVP).
    return _OUTOKUMPU


def es_xml_cfdi(data: bytes) -> bool:
    """Heurística: ¿el contenido es un XML CFDI?"""

    head = data[:4096].lstrip()
    return head.startswith(b"<?xml") or b"cfdi:Comprobante" in data[:4096] or (
        head.startswith(b"<") and b"Comprobante" in data[:4096]
    )


def es_proforma_pdf(text: str) -> bool:
    """Heurística: ¿el texto del PDF corresponde a una proforma (sin valor fiscal)?"""

    return bool(re.search(r"sin valor fiscal|PROFORMA", text, re.IGNORECASE))

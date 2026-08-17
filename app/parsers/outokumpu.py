"""Parser para OUTOKUMPU MEXINOX (RFC emisor TME860930HN9).

Factura: XML CFDI 4.0 con Addenda ``adendaMexinox`` (preferente) o PDF (respaldo).
Proforma: PDF (pdfplumber). Cada línea de producto = una tarima.
"""

from __future__ import annotations

import io
import logging
import re

import pdfplumber
from lxml import etree

from app.domain.conversions import normalizar_largo, normalizar_numero
from app.models import Concepto, FacturaDoc, LineaProforma, ProformaDoc

logger = logging.getLogger(__name__)

CFDI_NS = "http://www.sat.gob.mx/cfd/4"
_NS = {"cfdi": CFDI_NS}

# Código de producto en la proforma / NoIdentificacion en el XML: 1-2 letras de
# prefijo (cualquiera, no solo H/B) + 9 dígitos. p.ej. H272502600, B030642600,
# P012002600. Núcleo único reutilizable para mantener todo sincronizado.
_CODIGO_CORE = r"[A-Z]{1,2}\d{9}"
_CODIGO_RE = re.compile(rf"^{_CODIGO_CORE}$")
# Para reconocer una línea de producto en el texto de la proforma.
_CODIGO_INLINE_RE = re.compile(rf"\b({_CODIGO_CORE})\b")
# Folio del documento en el encabezado de la proforma: "Hoja: No. 343186 Serie B".
_FOLIO_RE = re.compile(r"No\.\s*(\d+)\s*Serie")
# Número de hoja: línea "14:06:17 12/06/26 1" → último entero.
_HOJA_RE = re.compile(r"^\d{1,2}:\d{2}:\d{2}\s+\d{2}/\d{2}/\d{2}\s+(\d+)", re.MULTILINE)


class OutokumpuParser:
    """Implementa el contrato :class:`SupplierParser` para Outokumpu."""

    nombre = "outokumpu"
    rfc = "TME860930HN9"

    # --- Factura (XML) --------------------------------------------------------

    def parse_factura_xml(self, xml_bytes: bytes) -> FacturaDoc:
        root = etree.fromstring(xml_bytes)

        folio = root.get("Folio") or ""
        serie = root.get("Serie")
        subtotal = root.get("SubTotal")

        # Conceptos del CFDI: NoIdentificacion -> Importe + Cantidad (y descripción).
        importes: dict[str, float] = {}
        cantidades: dict[str, float] = {}
        descripciones: dict[str, str] = {}
        for c in root.findall(".//cfdi:Conceptos/cfdi:Concepto", _NS):
            no_id = c.get("NoIdentificacion")
            if not no_id:
                continue
            importe = c.get("Importe")
            if importe is not None:
                # Si el mismo código aparece varias veces, sumar importes.
                importes[no_id] = importes.get(no_id, 0.0) + float(importe)
            cantidad = c.get("Cantidad")
            if cantidad is not None:
                cantidades[no_id] = cantidades.get(no_id, 0.0) + float(cantidad)
            desc = c.get("Descripcion")
            if desc:
                descripciones[no_id] = desc

        # Addenda Mexinox: atributos del material por Empaque + encabezado.
        addenda = root.find(".//cfdi:Addenda", _NS)
        oc_ant: str | None = None
        remision: str | None = None
        total_tn: float | None = None
        conceptos: list[Concepto] = []

        adenda = None
        if addenda is not None:
            # adendaMexinox no tiene prefijo de namespace.
            adenda = addenda.find("adendaMexinox")
        if adenda is not None:
            oc_ant = adenda.get("OrdenCompra")
            remision = adenda.get("Remision")
            total_tn_raw = adenda.get("TotalTN")
            if total_tn_raw is not None:
                try:
                    total_tn = float(total_tn_raw)
                except ValueError:
                    total_tn = None
            for cn in adenda.findall("Conceptos/concepto"):
                empaque = cn.get("Empaque")
                if not empaque:
                    continue
                try:
                    ancho_mm = normalizar_numero(cn.get("Ancho", "0"))
                    espesor_mm = normalizar_numero(cn.get("Espesor", "0"))
                    largo = normalizar_largo(cn.get("Largo", "0"))
                except ValueError:
                    logger.warning("Medida no numérica en concepto %s", empaque)
                    ancho_mm, espesor_mm, largo = 0.0, 0.0, 0.0
                conceptos.append(
                    Concepto(
                        empaque=empaque,
                        acero=(cn.get("Acero") or "").strip(),
                        acabado=(cn.get("Acabado") or "").strip(),
                        recubrimiento=(cn.get("Recubrimiento") or "").strip(),
                        ancho_mm=ancho_mm,
                        largo=largo,
                        espesor_mm=espesor_mm,
                        importe=importes.get(empaque, 0.0),
                        cantidad_tn=cantidades.get(empaque, 0.0),
                        descripcion=cn.get("Descripcion_Adic")
                        or descripciones.get(empaque),
                    )
                )

        return FacturaDoc(
            folio=folio,
            serie=serie,
            oc_ant=oc_ant,
            remision=remision,
            subtotal=float(subtotal) if subtotal is not None else None,
            total_tn=total_tn,
            conceptos=conceptos,
            fuente="xml",
        )

    # --- Factura (PDF, respaldo) ---------------------------------------------

    def parse_factura_pdf(self, pdf_bytes: bytes) -> FacturaDoc:
        """Respaldo frágil: extrae folio/subtotal/conceptos del PDF de la factura.

        Solo se usa cuando no hay XML. El XML es siempre preferente.
        """

        text = _extract_text(pdf_bytes)
        folio = ""
        m = re.search(r"Folio[:\s]*([A-Z]?\d+)", text)
        if m:
            folio = m.group(1)
        subtotal = None
        m = re.search(r"Sub\s*Total[:\s]*\$?\s*([\d,]+\.\d{2})", text, re.IGNORECASE)
        if m:
            subtotal = float(m.group(1).replace(",", ""))
        logger.warning(
            "parse_factura_pdf es un respaldo frágil; se recomienda usar el XML."
        )
        return FacturaDoc(folio=folio, subtotal=subtotal, conceptos=[], fuente="pdf")

    # --- Proforma (PDF) -------------------------------------------------------

    def parse_proforma(self, pdf_bytes: bytes) -> list[LineaProforma]:
        return self.parse_proforma_doc(pdf_bytes).lineas

    def parse_proforma_doc(self, pdf_bytes: bytes) -> ProformaDoc:
        """Parsea la proforma página por página y deduplica copias.

        La proforma puede imprimir la **misma hoja** más de una vez (copia
        cliente/consignatario). Se procesa una sola vez cada número de hoja para
        no duplicar tarimas; las hojas distintas (1, 2, 3 …) se concatenan.
        """

        pages = _extract_pages_lines(pdf_bytes)
        lineas: list[LineaProforma] = []
        folio: str | None = None
        hojas_vistas: set[str] = set()
        for idx, raw_lines in enumerate(pages):
            txt = "\n".join(raw_lines)
            if folio is None:
                mfolio = _FOLIO_RE.search(txt)
                if mfolio:
                    folio = mfolio.group(1)
            mhoja = _HOJA_RE.search(txt)
            # Clave de hoja: número de hoja si se reconoce, si no el índice.
            hoja_key = mhoja.group(1) if mhoja else f"_p{idx}"
            page_lines = [
                line
                for raw in raw_lines
                if (line := self._parse_linea_proforma(raw)) is not None
            ]
            if not page_lines:
                continue
            if hoja_key in hojas_vistas:
                logger.info("Hoja %s repetida en la proforma; se ignora la copia.", hoja_key)
                continue
            hojas_vistas.add(hoja_key)
            lineas.extend(page_lines)
        if not lineas:
            logger.warning("Proforma sin líneas de producto reconocidas.")
        return ProformaDoc(folio=folio, lineas=lineas)

    @staticmethod
    def _parse_linea_proforma(raw: str) -> LineaProforma | None:
        """Extrae (empaque, piezas) de una línea de producto.

        Estrategia robusta e independiente del layout de columnas: localizar el
        código ``[A-Z]{1,2}\\d{9}`` y tomar el siguiente entero como PIEZAS. Ignora las
        líneas sin código (SUBTOTAL, SOBRECARGO, TOTAL, "Cargo por Skid Emp.",
        encabezados, "Num. Parte Cliente", etc.).
        """

        line = raw.strip()
        if not line:
            return None
        m = _CODIGO_INLINE_RE.search(line)
        if not m:
            return None
        empaque = m.group(1)
        # Tokens después del código; el primer entero es PIEZAS.
        resto = line[m.end():].split()
        for tok in resto:
            t = tok.replace(",", "")
            if re.fullmatch(r"\d+", t):
                return LineaProforma(empaque=empaque, piezas=int(t), descripcion=line)
        logger.warning("Línea con código %s sin PIEZAS reconocible: %r", empaque, line)
        return None


def _extract_pages(pdf_bytes: bytes) -> list[str]:
    with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
        return [page.extract_text() or "" for page in pdf.pages]


def _extract_text(pdf_bytes: bytes) -> str:
    return "\n".join(_extract_pages(pdf_bytes))


# Tolerancia vertical (pt) para agrupar caracteres del MISMO renglón impreso.
# Debe ser menor que la separación a la que algunos PDFs colocan renglones-bandera
# casi vacíos (espacios + un carácter de estatus) sobre la línea de datos real:
# si se fusionan, ``extract_text`` intercala esos espacios dentro del código de
# producto y la línea se pierde. Reconstruir por coordenada los mantiene separados.
_LINE_Y_TOL = 1.5


def _lines_from_chars(chars: list[dict]) -> list[str]:
    """Reconstruye renglones a partir de los caracteres crudos del PDF.

    Agrupa por coordenada vertical (``top``) con una tolerancia menor al espacio
    entre renglones, ordena cada grupo por ``x0`` y concatena el texto (el PDF ya
    incluye los espacios de cada renglón). Es robusto ante fragmentos sueltos en
    coordenadas intermedias: caen en su propio grupo y, al no casar el patrón de
    línea de producto, se ignoran sin contaminar los renglones válidos vecinos.
    """

    if not chars:
        return []
    ordenados = sorted(chars, key=lambda c: (c["top"], c["x0"]))
    grupos: list[list[dict]] = [[ordenados[0]]]
    for ch in ordenados[1:]:
        if abs(ch["top"] - grupos[-1][0]["top"]) <= _LINE_Y_TOL:
            grupos[-1].append(ch)
        else:
            grupos.append([ch])
    lineas: list[str] = []
    for grupo in grupos:
        grupo.sort(key=lambda c: c["x0"])
        lineas.append("".join(c["text"] for c in grupo))
    return lineas


def _extract_pages_lines(pdf_bytes: bytes) -> list[list[str]]:
    """Renglones reconstruidos por página (ver :func:`_lines_from_chars`)."""

    with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
        return [_lines_from_chars(page.chars) for page in pdf.pages]

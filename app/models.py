"""Modelos de dominio (pydantic v2). Contratos entre parsers, dominio y salida."""

from __future__ import annotations

from typing import Final, Literal

from pydantic import BaseModel, Field

ROLLO: Final = "ROLLO"
Largo = float | Literal["ROLLO"]


class Concepto(BaseModel):
    """Un concepto de la factura (XML CFDI + Addenda Mexinox)."""

    empaque: str
    acero: str
    acabado: str
    recubrimiento: str = ""
    ancho_mm: float
    largo: Largo
    espesor_mm: float
    importe: float
    cantidad_tn: float = 0.0  # CFDI Concepto/@Cantidad (TN); control de peso.
    descripcion: str | None = None


class LineaProforma(BaseModel):
    """Una línea física de la proforma = una tarima."""

    empaque: str
    piezas: int
    descripcion: str | None = None


class ProformaDoc(BaseModel):
    """Líneas extraídas de una proforma + su folio (No. de documento)."""

    folio: str | None = None
    lineas: list[LineaProforma] = Field(default_factory=list)


class MedidaConvertida(BaseModel):
    """Resultado de convertir (espesor, ancho, largo) a calibre/fracción + pies."""

    calibre_o_fraccion: str | None
    ancho_ft: str | None
    largo_ft: str  # "10'" o "ROLLO"
    medida_str: str  # "4' X 10'" | "4' X ROLLO"
    es_rollo: bool
    tipo: Literal["lamina", "placa", "rollo", "review"]
    needs_review: bool = False
    motivo: str | None = None


class Partida(BaseModel):
    """Un grupo (acero+acabado+medida) = un renglón de la salida."""

    calibre: str
    seriacion: str
    medida: str
    piezas: int
    tarimas: int
    total: float
    costo: float | None
    needs_review: bool = False
    motivos: list[str] = Field(default_factory=list)
    empaques: list[str] = Field(default_factory=list)


class FacturaDoc(BaseModel):
    """Encabezado + conceptos extraídos de una factura (XML CFDI o PDF respaldo)."""

    folio: str
    serie: str | None = None
    oc_ant: str | None = None
    remision: str | None = None
    subtotal: float | None = None
    total_tn: float | None = None  # Addenda @TotalTN; control de peso del comprobante.
    conceptos: list[Concepto] = Field(default_factory=list)
    fuente: Literal["xml", "pdf"] = "xml"


class Orden(BaseModel):
    """Bloque de salida correspondiente a una factura."""

    oc_ant: str | None
    remision: str | None
    factura: str
    serie: str | None = None
    subtotal_cfdi: float | None = None
    partidas: list[Partida] = Field(default_factory=list)
    total_piezas: int = 0
    total_tarimas: int = 0
    total_importe: float = 0.0
    needs_review: bool = False
    avisos: list[str] = Field(default_factory=list)


class Resultado(BaseModel):
    """Respuesta global del procesamiento de un lote de archivos."""

    ordenes: list[Orden] = Field(default_factory=list)
    avisos: list[str] = Field(default_factory=list)
    job: str | None = None

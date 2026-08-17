"""Conversiones de medida — funciones PURAS, sin IO salvo cargar el YAML una vez.

Toda la lógica de tablas vive en ``conversion_tables.yaml`` (no hardcodear).
Estas funciones son independientes del tipo de acero (ver CLAUDE.md §4.1).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Literal

import yaml

from app.config import settings
from app.models import ROLLO, Largo, MedidaConvertida


@dataclass(frozen=True)
class _Entry:
    mm: float
    label: str
    aliases: tuple[float, ...] = ()


@dataclass(frozen=True)
class ConversionTables:
    """Tablas cargadas de ``conversion_tables.yaml``."""

    mm_per_foot: float
    thickness_tolerance_mm: float
    dimension_tolerance_mm: float
    rollo_always_lamina: bool
    lamina_calibre: tuple[_Entry, ...]
    placa_fraccion: tuple[_Entry, ...]
    pies: tuple[_Entry, ...]
    rollo_medida_format: str = field(default="{ancho} X ROLLO")


def _parse_entries(raw: list[dict]) -> tuple[_Entry, ...]:
    out: list[_Entry] = []
    for item in raw:
        out.append(
            _Entry(
                mm=float(item["mm"]),
                label=str(item["label"]),
                aliases=tuple(float(a) for a in item.get("aliases", [])),
            )
        )
    return tuple(out)


def load_conversion_tables(path: Path | None = None) -> ConversionTables:
    """Carga y valida el YAML de conversiones."""

    p = path or settings.conversion_tables_path
    data = yaml.safe_load(Path(p).read_text(encoding="utf-8"))
    units = data["units"]
    classification = data.get("classification", {})
    rollo = data.get("rollo", {})
    return ConversionTables(
        mm_per_foot=float(units["mm_per_foot"]),
        thickness_tolerance_mm=float(units["thickness_tolerance_mm"]),
        dimension_tolerance_mm=float(units["dimension_tolerance_mm"]),
        rollo_always_lamina=bool(classification.get("rollo_always_lamina", True)),
        lamina_calibre=_parse_entries(data["lamina_calibre"]),
        placa_fraccion=_parse_entries(data["placa_fraccion"]),
        pies=_parse_entries(data["pies"]),
        rollo_medida_format=str(rollo.get("medida_format", "{ancho} X ROLLO")),
    )


@lru_cache(maxsize=1)
def default_tables() -> ConversionTables:
    """Tablas por defecto (cacheadas) usadas cuando no se pasa una instancia."""

    return load_conversion_tables()


# --- Normalización de entradas ------------------------------------------------

_NUM_RE = re.compile(r"^-?\d*\.?\d+$")


def normalizar_numero(value: object) -> float:
    """Convierte un valor a float tolerando comas de millar y ceros extra.

    Acepta ``"1,219.2"``, ``"03048.0"``, ``".892"``, ``1219`` …
    """

    if isinstance(value, (int, float)):
        return float(value)
    s = str(value).strip().replace(",", "")
    if not s:
        raise ValueError("número vacío")
    if not _NUM_RE.match(s):
        raise ValueError(f"no es numérico: {value!r}")
    return float(s)


def normalizar_largo(value: object) -> Largo:
    """Devuelve ``ROLLO`` (case-insensitive) o el largo numérico en mm."""

    if isinstance(value, str) and value.strip().upper() == ROLLO:
        return ROLLO
    return normalizar_numero(value)


# --- Match con tolerancia -----------------------------------------------------


def _match(value: float, entries: tuple[_Entry, ...], tol: float) -> str | None:
    best: tuple[float, str] | None = None
    for e in entries:
        candidates = (e.mm, *e.aliases)
        for c in candidates:
            diff = abs(value - c)
            if diff <= tol and (best is None or diff < best[0]):
                best = (diff, e.label)
    return best[1] if best else None


def espesor_a_calibre(mm: float, tables: ConversionTables | None = None) -> str | None:
    """Espesor (mm) → etiqueta de calibre de lámina, o ``None`` si no casa."""

    t = tables or default_tables()
    return _match(mm, t.lamina_calibre, t.thickness_tolerance_mm)


def espesor_a_fraccion(mm: float, tables: ConversionTables | None = None) -> str | None:
    """Espesor (mm) → fracción comercial de placa, o ``None`` si no casa."""

    t = tables or default_tables()
    return _match(mm, t.placa_fraccion, t.thickness_tolerance_mm)


def mm_a_pies(mm: float, tables: ConversionTables | None = None) -> str | None:
    """Ancho/largo (mm) → etiqueta de pies (``"4'"``), o ``None`` si no casa.

    Acepta match por tabla o ``round(mm/304.8)`` dentro de la tolerancia.
    Caso especial: ``0 mm → "0'"`` (se toma literal).
    """

    t = tables or default_tables()
    if mm == 0:
        return "0'"
    by_table = _match(mm, t.pies, t.dimension_tolerance_mm)
    if by_table:
        return by_table
    n = round(mm / t.mm_per_foot)
    if n > 0 and abs(mm - n * t.mm_per_foot) <= t.dimension_tolerance_mm:
        return f"{n}'"
    return None


def clasificar(
    espesor_mm: float, largo: Largo, tables: ConversionTables | None = None
) -> str:
    """Decide ``lamina`` | ``placa`` | ``rollo`` | ``review`` (ver §6)."""

    t = tables or default_tables()
    if largo == ROLLO:
        return "rollo" if t.rollo_always_lamina else "rollo"
    if espesor_a_calibre(espesor_mm, t) is not None:
        return "lamina"
    if espesor_a_fraccion(espesor_mm, t) is not None:
        return "placa"
    return "review"


def convertir_medida(
    espesor_mm: float,
    ancho_mm: float,
    largo: Largo,
    tables: ConversionTables | None = None,
) -> MedidaConvertida:
    """Convierte una medida cruda a su representación final + banderas."""

    t = tables or default_tables()
    motivos: list[str] = []

    ancho_ft = mm_a_pies(ancho_mm, t)
    if ancho_ft is None:
        motivos.append(f"ancho {ancho_mm} mm no casa con pies")

    es_rollo = largo == ROLLO

    if es_rollo:
        # Rollo: SIEMPRE lámina/calibre, nunca fracción.
        calibre = espesor_a_calibre(espesor_mm, t)
        if calibre is None:
            motivos.append(f"espesor {espesor_mm} mm no casa con ningún calibre")
        ancho_label = ancho_ft if ancho_ft is not None else f"{ancho_mm}mm"
        medida_str = t.rollo_medida_format.format(ancho=ancho_label)
        needs_review = bool(motivos)
        return MedidaConvertida(
            calibre_o_fraccion=calibre,
            ancho_ft=ancho_ft,
            largo_ft=ROLLO,
            medida_str=medida_str,
            es_rollo=True,
            tipo="rollo" if not needs_review else "review",
            needs_review=needs_review,
            motivo="; ".join(motivos) or None,
        )

    largo_mm = float(largo)
    largo_ft = mm_a_pies(largo_mm, t)
    if largo_ft is None:
        motivos.append(f"largo {largo_mm} mm no casa con pies")

    calibre = espesor_a_calibre(espesor_mm, t)
    fraccion = espesor_a_fraccion(espesor_mm, t)
    tipo: Literal["lamina", "placa", "rollo", "review"]
    if calibre is not None:
        tipo = "lamina"
        calibre_o_fraccion: str | None = calibre
    elif fraccion is not None:
        tipo = "placa"
        calibre_o_fraccion = fraccion
    else:
        tipo = "review"
        calibre_o_fraccion = None
        motivos.append(f"espesor {espesor_mm} mm no casa con calibre ni fracción")

    ancho_label = ancho_ft if ancho_ft is not None else f"{ancho_mm}mm"
    largo_label = largo_ft if largo_ft is not None else f"{largo_mm}mm"
    if tipo == "review":
        # Mostrar mm crudos para que el operador resuelva.
        medida_str = f"{espesor_mm}mm X {ancho_label} X {largo_label}"
    else:
        medida_str = f"{ancho_label} X {largo_label}"

    needs_review = tipo == "review" or ancho_ft is None or largo_ft is None
    return MedidaConvertida(
        calibre_o_fraccion=calibre_o_fraccion,
        ancho_ft=ancho_ft,
        largo_ft=largo_label,
        medida_str=medida_str,
        es_rollo=False,
        tipo=tipo,
        needs_review=needs_review,
        motivo="; ".join(motivos) or None,
    )

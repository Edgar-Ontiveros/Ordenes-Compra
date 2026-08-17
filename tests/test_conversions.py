"""Unit tests de conversiones (M1). Cubren todos los casos de docs/reglas_conversion.md."""

from __future__ import annotations

import pytest

from app.domain.conversions import (
    clasificar,
    convertir_medida,
    espesor_a_calibre,
    espesor_a_fraccion,
    mm_a_pies,
    normalizar_largo,
    normalizar_numero,
)
from app.models import ROLLO

# Tabla completa de calibres (espesor mm → etiqueta) de reglas_conversion.md
CALIBRES = [
    (4.55, "CAL. 7"),
    (4.18, "CAL. 8"),
    (3.80, "CAL. 9"),
    (3.43, "CAL. 10"),
    (3.42, "CAL. 10"),
    (3.05, "CAL. 11"),
    (3.04, "CAL. 11"),
    (2.67, "CAL. 12"),
    (2.66, "CAL. 12"),
    (2.28, "CAL. 13"),
    (2.27, "CAL. 13"),
    (1.90, "CAL. 14"),
    (1.52, "CAL. 16"),
    (1.22, "CAL. 18"),
    (1.21, "CAL. 18"),
    (0.892, "CAL. 20"),
    (0.890, "CAL. 20"),
    (0.91, "CAL. 20"),
    (0.740, "CAL. 22"),
    (0.76, "CAL. 22"),
    (0.610, "CAL. 24"),
    (0.510, "CAL. 25"),
    (0.455, "CAL. 26"),
    (0.410, "CAL. 27"),
    (0.385, "CAL. 28"),
    (0.330, "CAL. 29"),
    (0.255, "CAL. 30"),
]

FRACCIONES = [
    (4.762, '3/16"'),
    (4.760, '3/16"'),
    (6.350, '1/4"'),
    (7.938, '5/16"'),
    (7.940, '5/16"'),
    (9.525, '3/8"'),
    (9.530, '3/8"'),
    (11.112, '7/16"'),
    (12.70, '1/2"'),
    (14.288, '9/16"'),
    (15.875, '5/8"'),
    (17.462, '11/16"'),
    (19.05, '3/4"'),
    (20.638, '13/16"'),
    (25.40, '1"'),
    (44.45, '1 3/4"'),
    (50.80, '2"'),
    (76.20, '3"'),
    (120.65, '4 3/4"'),
]

PIES = [
    (914.4, "3'"),
    (1219.2, "4'"),
    (1219, "4'"),
    (1524.0, "5'"),
    (1524, "5'"),
    (1828.8, "6'"),
    (2133.6, "7'"),
    (2438.4, "8'"),
    (2438, "8'"),
    (3048.0, "10'"),
    (3048, "10'"),
    (3657.6, "12'"),
    (3658, "12'"),
    (6096.0, "20'"),
    (6096, "20'"),
]


@pytest.mark.parametrize("mm,label", CALIBRES)
def test_espesor_a_calibre(mm: float, label: str) -> None:
    assert espesor_a_calibre(mm) == label


@pytest.mark.parametrize("mm,label", FRACCIONES)
def test_espesor_a_fraccion(mm: float, label: str) -> None:
    assert espesor_a_fraccion(mm) == label


@pytest.mark.parametrize("mm,label", PIES)
def test_mm_a_pies_tabla(mm: float, label: str) -> None:
    assert mm_a_pies(mm) == label


def test_regla_fija_0610_es_cal24_nunca_placa() -> None:
    assert espesor_a_calibre(0.610) == "CAL. 24"
    # 0.610 jamás debe interpretarse como placa (0.024").
    assert clasificar(0.610, 3048.0) == "lamina"


def test_calibre_24_no_es_fraccion() -> None:
    # No hay fracción cercana a 0.610 mm.
    assert espesor_a_fraccion(0.610) is None


def test_pies_no_listado_por_calculo() -> None:
    # 6' no está como ancho típico pero round(1828.8/304.8)=6 dentro de tolerancia.
    assert mm_a_pies(1828.8) == "6'"


def test_pie_cero_literal() -> None:
    assert mm_a_pies(0) == "0'"


def test_espesor_no_listado_marca_review() -> None:
    # Un espesor entre el calibre más grueso (4.55) y la placa más delgada (4.762).
    assert espesor_a_calibre(4.65) is None
    assert espesor_a_fraccion(4.65) is None
    assert clasificar(4.65, 3048.0) == "review"
    mc = convertir_medida(4.65, 1219.2, 3048.0)
    assert mc.needs_review is True
    assert mc.calibre_o_fraccion is None
    assert "4.65" in mc.medida_str  # muestra mm crudos


def test_tolerancia_espesor() -> None:
    # 0.892 ~ 0.890 dentro de thickness_tolerance_mm (0.03).
    assert espesor_a_calibre(0.880) == "CAL. 20"
    # Fuera de tolerancia → no casa.
    assert espesor_a_calibre(0.70) is None


def test_clasificar_rollo_siempre_lamina() -> None:
    assert clasificar(0.892, ROLLO) == "rollo"
    # Aunque el espesor pudiera ser placa, rollo nunca usa fracción.
    assert clasificar(6.350, ROLLO) == "rollo"


def test_convertir_lamina() -> None:
    mc = convertir_medida(2.670, 1219.2, 3048.0)
    assert mc.tipo == "lamina"
    assert mc.calibre_o_fraccion == "CAL. 12"
    assert mc.medida_str == "4' X 10'"
    assert mc.es_rollo is False
    assert mc.needs_review is False


def test_convertir_placa() -> None:
    mc = convertir_medida(6.350, 1219.2, 3048.0)
    assert mc.tipo == "placa"
    assert mc.calibre_o_fraccion == '1/4"'
    assert mc.medida_str == "4' X 10'"
    assert mc.needs_review is False


def test_convertir_rollo() -> None:
    mc = convertir_medida(0.892, 1219.2, ROLLO)
    assert mc.es_rollo is True
    assert mc.tipo == "rollo"
    assert mc.calibre_o_fraccion == "CAL. 20"
    assert mc.medida_str == "4' X ROLLO"
    assert mc.needs_review is False


def test_convertir_rollo_cal24() -> None:
    mc = convertir_medida(0.610, 914.4, ROLLO)
    assert mc.calibre_o_fraccion == "CAL. 24"
    assert mc.medida_str == "3' X ROLLO"


def test_normalizar_numero() -> None:
    assert normalizar_numero("1,219.2") == 1219.2
    assert normalizar_numero("03048.0") == 3048.0
    assert normalizar_numero(".892") == 0.892
    assert normalizar_numero(1219) == 1219.0


def test_normalizar_largo() -> None:
    assert normalizar_largo("ROLLO") == ROLLO
    assert normalizar_largo("rollo") == ROLLO
    assert normalizar_largo("3,048.0") == 3048.0

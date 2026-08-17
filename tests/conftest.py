"""Fixtures compartidos: rutas y bytes de los samples reales."""

from __future__ import annotations

from pathlib import Path

import pytest

SAMPLES = Path(__file__).resolve().parent.parent / "samples"


def _read(name: str) -> bytes:
    path = SAMPLES / name
    if not path.exists():
        pytest.skip(f"sample no disponible: samples/{name}")
    return path.read_bytes()


@pytest.fixture
def xml_343184() -> bytes:
    return _read("1004_B_343184_20260612.xml")


@pytest.fixture
def proforma_343184() -> bytes:
    return _read("1004_B_343184_20260612_PROFORMA.PDF")


@pytest.fixture
def xml_343185() -> bytes:
    return _read("1004_B_343185_20260612.xml")


@pytest.fixture
def proforma_343185() -> bytes:
    return _read("1004_B_343185_20260612_PROFORMA.PDF")


@pytest.fixture
def xml_343186() -> bytes:
    return _read("1004_B_343186_20260612.xml")


@pytest.fixture
def proforma_343186() -> bytes:
    return _read("1004_B_343186_20260612_PROFORMA.PDF")


@pytest.fixture
def xml_343333() -> bytes:
    return _read("1004_B_343333_20260616.xml")


@pytest.fixture
def proforma_343333() -> bytes:
    return _read("1004_B_343333_20260616_PROFORMA.PDF")

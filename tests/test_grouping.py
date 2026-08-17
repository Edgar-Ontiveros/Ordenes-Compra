"""M3: agrupación, suma de importes, piezas, tarimas y costo."""

from __future__ import annotations

from app.domain.grouping import agrupar_partidas, seriacion
from app.models import Concepto, FacturaDoc, LineaProforma


def test_seriacion() -> None:
    assert seriacion("304", "2B", "") == "304 2B"
    assert seriacion("430", "P3", "LFC") == "430 P3LFC"
    assert seriacion("430", "R3", "PF4") == "430 R3PF4"


def _concepto(emp: str, acero: str, acab: str, recub: str, esp: float, importe: float) -> Concepto:
    return Concepto(
        empaque=emp,
        acero=acero,
        acabado=acab,
        recubrimiento=recub,
        ancho_mm=1219.2,
        largo=3048.0,
        espesor_mm=esp,
        importe=importe,
    )


def test_suma_importes_piezas_tarimas_costo() -> None:
    # Dos conceptos mismo acero/acabado/medida (CAL.16) → una partida, 2 tarimas.
    factura = FacturaDoc(
        folio="X",
        conceptos=[
            _concepto("H001", "304", "2B", "", 1.52, 100.0),
            _concepto("H002", "304", "2B", "", 1.52, 200.0),
        ],
    )
    proforma = [
        LineaProforma(empaque="H001", piezas=10),
        LineaProforma(empaque="H002", piezas=20),
    ]
    orden = agrupar_partidas(factura, proforma)
    assert len(orden.partidas) == 1
    p = orden.partidas[0]
    assert p.calibre == "CAL. 16"
    assert p.total == 300.0
    assert p.piezas == 30
    assert p.tarimas == 2
    assert p.costo == 10.0  # 300/30
    assert p.needs_review is False


def test_distinto_acero_separa_partidas() -> None:
    factura = FacturaDoc(
        folio="X",
        conceptos=[
            _concepto("H001", "304", "2B", "", 1.52, 100.0),
            _concepto("H002", "430", "2B", "", 1.52, 100.0),
        ],
    )
    proforma = [LineaProforma(empaque="H001", piezas=5), LineaProforma(empaque="H002", piezas=5)]
    orden = agrupar_partidas(factura, proforma)
    assert len(orden.partidas) == 2


def test_mismo_calibre_distinta_medida_separa() -> None:
    factura = FacturaDoc(
        folio="X",
        conceptos=[
            Concepto(empaque="H1", acero="304", acabado="2B", ancho_mm=1219.2, largo=3048.0,
                     espesor_mm=1.22, importe=100.0),
            Concepto(empaque="H2", acero="304", acabado="2B", ancho_mm=914.4, largo=3048.0,
                     espesor_mm=1.22, importe=100.0),
        ],
    )
    proforma = [LineaProforma(empaque="H1", piezas=5), LineaProforma(empaque="H2", piezas=5)]
    orden = agrupar_partidas(factura, proforma)
    assert len(orden.partidas) == 2  # CAL.18 4'x10' vs CAL.18 3'x10'


def test_recubrimiento_no_agrupa_pero_se_muestra() -> None:
    # Mismo acero+acabado+medida, recub distinto → se agrupa (recub no es llave).
    factura = FacturaDoc(
        folio="X",
        conceptos=[
            _concepto("H1", "430", "P3", "LFC", 1.22, 100.0),
            _concepto("H2", "430", "P3", "LFC", 1.22, 100.0),
        ],
    )
    proforma = [LineaProforma(empaque="H1", piezas=5), LineaProforma(empaque="H2", piezas=5)]
    orden = agrupar_partidas(factura, proforma)
    assert len(orden.partidas) == 1
    assert orden.partidas[0].seriacion == "430 P3LFC"


def test_piezas_cero_marca_review_sin_costo() -> None:
    factura = FacturaDoc(folio="X", conceptos=[_concepto("H1", "304", "2B", "", 1.52, 100.0)])
    orden = agrupar_partidas(factura, [])  # sin proforma
    p = orden.partidas[0]
    assert p.piezas == 0
    assert p.costo is None
    assert p.needs_review is True

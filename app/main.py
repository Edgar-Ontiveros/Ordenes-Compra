"""FastAPI: rutas, wiring y manejo de errores.

- ``POST /api/procesar`` (multipart): N archivos → JSON ``Resultado`` (+ job).
- ``GET  /api/descargar/{job}`` → .xlsx generado.
- Sirve el build de React (``frontend/dist``) como estático si existe.
"""

from __future__ import annotations

import logging
import uuid
from collections import OrderedDict

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.io.xlsx_writer import escribir_xlsx_bytes
from app.models import Resultado
from app.processing import procesar_archivos

logging.basicConfig(
    level=logging.INFO,
    format='{"level":"%(levelname)s","logger":"%(name)s","msg":"%(message)s"}',
)
logger = logging.getLogger("ordenes")

app = FastAPI(title="Procesador de Órdenes Outokumpu", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,  # "*" en dev; ORDENES_CORS_ORIGINS en prod.
    allow_methods=["*"],
    allow_headers=["*"],
)

# Cache en memoria de los .xlsx generados (job -> bytes), acotado.
_MAX_JOBS = 64
_jobs: OrderedDict[str, bytes] = OrderedDict()


def _store_job(data: bytes) -> str:
    job = uuid.uuid4().hex
    _jobs[job] = data
    while len(_jobs) > _MAX_JOBS:
        _jobs.popitem(last=False)  # descarta el más antiguo (limpieza efímera).
    return job


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/procesar")
async def procesar(archivos: list[UploadFile] = File(...)) -> JSONResponse:  # noqa: B008
    if not archivos:
        raise HTTPException(status_code=400, detail="No se recibieron archivos.")

    leidos: list[tuple[str, bytes]] = []
    for f in archivos:
        data = await f.read()
        if len(data) > settings.max_upload_bytes:
            raise HTTPException(
                status_code=413,
                detail=f"{f.filename}: excede el tamaño máximo "
                f"({settings.max_upload_bytes // (1024 * 1024)} MB).",
            )
        nombre = (f.filename or "").lower()
        if not (nombre.endswith(".xml") or nombre.endswith(".pdf")):
            # Igual intentamos por contenido, pero avisamos.
            logger.info("Archivo con extensión inesperada: %s", f.filename)
        leidos.append((f.filename or "archivo", data))

    resultado: Resultado = procesar_archivos(leidos)

    xlsx = escribir_xlsx_bytes(resultado.ordenes)
    job = _store_job(xlsx)
    resultado.job = job

    return JSONResponse(content=resultado.model_dump())


@app.get("/api/descargar/{job}")
def descargar(job: str) -> FileResponse:
    data = _jobs.get(job)
    if data is None:
        raise HTTPException(status_code=404, detail="Job no encontrado o expirado.")
    settings.output_dir.mkdir(parents=True, exist_ok=True)
    path = settings.output_dir / f"ordenes_{job}.xlsx"
    path.write_bytes(data)
    return FileResponse(
        path,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename="ordenes_outokumpu.xlsx",
    )


# --- Frontend estático (si existe el build) -----------------------------------
if settings.frontend_dist.exists():
    app.mount("/", StaticFiles(directory=str(settings.frontend_dist), html=True), name="frontend")
else:  # pragma: no cover - solo en dev sin build
    @app.get("/")
    def root() -> dict[str, str]:
        return {
            "status": "ok",
            "msg": "Frontend no compilado. Use la API en /api/* o compile frontend/.",
        }

"""Configuración del servicio (pydantic-settings)."""

from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# Raíz del repo (este archivo vive en app/).
BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Ajustes leídos de variables de entorno (prefijo ORDENES_)."""

    model_config = SettingsConfigDict(env_prefix="ORDENES_", env_file=".env", extra="ignore")

    # Ruta al archivo único de verdad para conversiones de medida.
    conversion_tables_path: Path = BASE_DIR / "conversion_tables.yaml"

    # RFC del emisor que identifica a Outokumpu Mexinox.
    outokumpu_rfc: str = "TME860930HN9"

    # Límite de tamaño por archivo subido (bytes). ~15 MB por defecto.
    max_upload_bytes: int = 15 * 1024 * 1024

    # Directorio donde se sirve el build del frontend (frontend/dist).
    frontend_dist: Path = BASE_DIR / "frontend" / "dist"

    # Directorio temporal para los .xlsx generados.
    output_dir: Path = BASE_DIR / ".tmp_outputs"

    # COSTO en el xlsx: True => fórmula =F/D ; False => valor redondeado a 2 decimales.
    costo_as_formula: bool = False

    # Orígenes CORS permitidos, separados por coma. "*" en desarrollo local;
    # en producción se fija ORDENES_CORS_ORIGINS=https://interprete.appsherinox.com
    cors_origins: str = "*"

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()

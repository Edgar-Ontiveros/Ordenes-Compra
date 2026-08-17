# Procesador de Órdenes Outokumpu → formato de captura SAP

Servicio interno que recibe la **factura (XML CFDI)** y la **remisión/proforma (PDF)** de una
compra a OUTOKUMPU MEXINOX, extrae y clasifica el material, convierte medidas, agrupa en partidas,
calcula el costo por pieza y genera un **Excel (una hoja por factura)** más un **JSON** para mostrar
la tabla en pantalla. La captura a SAP es **manual**; no hay integración con SAP.

La especificación de dominio completa está en [`CLAUDE.md`](CLAUDE.md). Las reglas de conversión de
medida (única tabla fija, sin catálogo de aceros) están en
[`conversion_tables.yaml`](conversion_tables.yaml).

## Arquitectura

```
app/
  main.py            FastAPI: POST /api/procesar, GET /api/descargar/{job}, sirve frontend/dist
  config.py          settings (pydantic-settings)
  models.py          contratos pydantic (Concepto, LineaProforma, Partida, Orden, Resultado…)
  processing.py      orquestación: detecta tipo de archivo, agrupa por folio, arma Resultado
  domain/
    conversions.py   funciones PURAS: espesor→calibre/fracción, mm→pies, rollo (carga el YAML)
    grouping.py      agrupa conceptos en partidas; une piezas/tarimas; costo = total/piezas
    validation.py    banderas needs_review y cuadre Σimporte == SubTotal
  parsers/
    base.py          Protocol SupplierParser
    outokumpu.py     XML Addenda (lxml) + proforma (pdfplumber); dedup de copias por # de hoja
    registry.py      selección de parser por RFC emisor; detección XML/PDF/proforma
  io/xlsx_writer.py  escribe el .xlsx replicando samples/Formato_Ordenes.xlsx
frontend/            React 18 + Vite + TypeScript + TailwindCSS
tests/               pytest: conversiones, agrupación, proforma, casos dorados, xlsx + API
```

**Versatilidad sin catálogo de aceros:** acero/acabado/recubrimiento se leen del XML y la agrupación
es genérica por `(acero, acabado, medida)`. Lo único tabulado son las conversiones de medida
(`conversion_tables.yaml`); un valor no reconocido se marca `needs_review`, nunca se descarta.

## Desarrollo — backend (Python 3.12, uv)

```powershell
uv sync                      # crea .venv e instala deps (incluye dev)
uv run pytest                # 97 tests, incluidos los casos dorados 343185 / 343186
uv run ruff check .          # lint
uv run mypy app              # tipos (estricto en domain/)
uv run uvicorn app.main:app --reload   # API en http://localhost:8000
```

La API queda en `http://localhost:8000/api/*`. Si no hay build del frontend, `/` responde un
mensaje informativo.

## Desarrollo — frontend (Node 18+)

```bash
cd frontend
npm install
npm run dev      # http://localhost:5173 (proxya /api → http://localhost:8000)
npm run build    # genera frontend/dist (servido por FastAPI en producción)
```

Flujo en la UI: arrastrar XML + PDF → **Procesar** → tabla por orden con badges de revisión,
panel de avisos y botón **Descargar Excel**. No usa localStorage/sessionStorage.

## Docker (build del frontend + backend en una imagen)

```bash
docker compose up --build      # http://localhost:8000
```

El `Dockerfile` es multi-stage: (1) `node` compila `frontend/` → `dist`; (2) runtime Python slim
instala el backend con `uv`, copia `dist` y lo sirve como estático con FastAPI. Corre como usuario
no-root y no incluye credenciales.

## Despliegue en AWS

Recomendado para volumen bajo interno: **AWS App Runner** (imagen → URL pública, mínima
configuración). Alternativa con más control: **ECS Fargate** detrás de un ALB.

```bash
# Ejemplo App Runner vía ECR
aws ecr create-repository --repository-name ordenes-outokumpu
docker build -t ordenes-outokumpu .
docker tag ordenes-outokumpu:latest <acct>.dkr.ecr.<region>.amazonaws.com/ordenes-outokumpu:latest
docker push <acct>.dkr.ecr.<region>.amazonaws.com/ordenes-outokumpu:latest
# Crear servicio App Runner apuntando a esa imagen, puerto 8000.
```

## Configuración (variables de entorno, prefijo `ORDENES_`)

| Variable                       | Default                  | Descripción                                   |
|--------------------------------|--------------------------|-----------------------------------------------|
| `ORDENES_CONVERSION_TABLES_PATH` | `./conversion_tables.yaml` | Ruta a la tabla de conversiones             |
| `ORDENES_MAX_UPLOAD_BYTES`     | `15728640` (15 MB)       | Tamaño máximo por archivo                     |
| `ORDENES_COSTO_AS_FORMULA`     | `false`                  | `true` → COSTO como `=F/D`; `false` → valor 2 dec. |
| `ORDENES_OUTOKUMPU_RFC`        | `TME860930HN9`           | RFC emisor que identifica al proveedor        |

## Notas

- **El importe SIEMPRE sale de la factura/XML**; la proforma solo aporta PIEZAS y conteo de tarimas.
- **Rollo** siempre usa calibre, nunca fracción. `0.610 mm → CAL. 24` (regla fija).
- El **orden de filas** de la salida es canónico y determinista (acero → calibre → medida). El orden
  histórico de las hojas reales se tecleó a mano y no es reproducible por regla; el contenido
  (partidas, piezas, tarimas, totales, costos) sí coincide exactamente con los casos dorados.
- Sin base de datos, sin auth, sin estado en el MVP. Los `.xlsx` se cachean en memoria por `job`.

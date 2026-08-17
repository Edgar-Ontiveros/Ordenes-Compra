import { useState } from "react";
import { procesarArchivos } from "./api/client";
import DownloadButton from "./components/DownloadButton";
import FileDropzone from "./components/FileDropzone";
import OrdenTable from "./components/OrdenTable";
import type { Resultado } from "./types";

type Estado =
  | { tipo: "vacio" }
  | { tipo: "cargando" }
  | { tipo: "error"; mensaje: string }
  | { tipo: "listo"; resultado: Resultado };

export default function App() {
  const [estado, setEstado] = useState<Estado>({ tipo: "vacio" });
  const [seleccion, setSeleccion] = useState<File[]>([]);

  const agregar = (files: File[]) => {
    setSeleccion((prev) => {
      const mapa = new Map(prev.map((f) => [f.name + f.size, f]));
      for (const f of files) mapa.set(f.name + f.size, f);
      return Array.from(mapa.values());
    });
  };

  const quitar = (idx: number) =>
    setSeleccion((prev) => prev.filter((_, i) => i !== idx));

  const procesar = async () => {
    if (!seleccion.length) return;
    setEstado({ tipo: "cargando" });
    try {
      const resultado = await procesarArchivos(seleccion);
      setEstado({ tipo: "listo", resultado });
    } catch (e) {
      setEstado({
        tipo: "error",
        mensaje: e instanceof Error ? e.message : "Error desconocido",
      });
    }
  };

  const limpiar = () => {
    setSeleccion([]);
    setEstado({ tipo: "vacio" });
  };

  const cargando = estado.tipo === "cargando";

  return (
    <div className="min-h-full bg-slate-100">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto max-w-5xl px-4 py-5">
          <h1 className="text-xl font-bold text-slate-800">
            Órdenes Outokumpu → formato de captura SAP
          </h1>
          <p className="text-sm text-slate-500">
            Sube la factura (XML) y la proforma (PDF). El sistema agrupa partidas,
            calcula costos y genera el Excel para capturar a mano.
          </p>
        </div>
      </header>

      <main className="mx-auto max-w-5xl space-y-6 px-4 py-6">
        <FileDropzone onFiles={agregar} disabled={cargando} />

        {seleccion.length > 0 && (
          <div className="rounded-xl border border-slate-200 bg-white p-4">
            <div className="mb-3 flex items-center justify-between">
              <h2 className="text-sm font-semibold text-slate-700">
                Archivos seleccionados ({seleccion.length})
              </h2>
              <button
                onClick={limpiar}
                disabled={cargando}
                className="text-sm text-slate-500 hover:text-red-600 disabled:opacity-50"
              >
                Limpiar todo
              </button>
            </div>
            <ul className="space-y-1 text-sm">
              {seleccion.map((f, i) => (
                <li
                  key={f.name + f.size}
                  className="flex items-center justify-between rounded bg-slate-50 px-3 py-1.5"
                >
                  <span className="truncate text-slate-700">
                    {f.name}{" "}
                    <span className="text-slate-400">
                      ({(f.size / 1024).toFixed(0)} KB)
                    </span>
                  </span>
                  <button
                    onClick={() => quitar(i)}
                    disabled={cargando}
                    className="ml-3 text-slate-400 hover:text-red-600 disabled:opacity-50"
                    aria-label={`Quitar ${f.name}`}
                  >
                    ✕
                  </button>
                </li>
              ))}
            </ul>
            <div className="mt-4 flex items-center gap-3">
              <button
                onClick={procesar}
                disabled={cargando}
                className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white shadow-sm transition hover:bg-blue-700 disabled:opacity-50"
              >
                {cargando ? "Procesando…" : "Procesar"}
              </button>
              {cargando && (
                <span className="text-sm text-slate-500">Leyendo documentos…</span>
              )}
            </div>
          </div>
        )}

        {estado.tipo === "error" && (
          <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
            <strong>Error:</strong> {estado.mensaje}
          </div>
        )}

        {estado.tipo === "vacio" && seleccion.length === 0 && (
          <div className="rounded-xl border border-dashed border-slate-300 bg-white px-4 py-10 text-center text-sm text-slate-400">
            Aún no hay resultados. Sube tus documentos para empezar.
          </div>
        )}

        {estado.tipo === "listo" && (
          <div className="space-y-6">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-semibold text-slate-800">
                {estado.resultado.ordenes.length} orden
                {estado.resultado.ordenes.length === 1 ? "" : "es"}
              </h2>
              <DownloadButton job={estado.resultado.job} />
            </div>

            {estado.resultado.avisos.length > 0 && (
              <div className="rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-800">
                <p className="mb-1 font-semibold">Avisos del lote</p>
                <ul className="list-inside list-disc space-y-0.5">
                  {estado.resultado.avisos.map((a, i) => (
                    <li key={i}>{a}</li>
                  ))}
                </ul>
              </div>
            )}

            {estado.resultado.ordenes.length === 0 ? (
              <div className="rounded-xl border border-slate-200 bg-white px-4 py-10 text-center text-sm text-slate-500">
                No se generaron órdenes. Revisa los avisos arriba.
              </div>
            ) : (
              estado.resultado.ordenes.map((o) => (
                <OrdenTable key={o.factura} orden={o} />
              ))
            )}
          </div>
        )}
      </main>

      <footer className="mx-auto max-w-5xl px-4 py-6 text-center text-xs text-slate-400">
        Herramienta interna · La carga a SAP es manual.
      </footer>
    </div>
  );
}

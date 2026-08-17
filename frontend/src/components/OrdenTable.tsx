import type { Orden } from "../types";
import ReviewBadge from "./ReviewBadge";

const money = (n: number | null) =>
  n === null
    ? ""
    : n.toLocaleString("es-MX", {
        style: "currency",
        currency: "MXN",
        minimumFractionDigits: 2,
        maximumFractionDigits: 2,
      });

interface Props {
  orden: Orden;
}

/** Tabla de una factura/orden con encabezado, renglones, fila TOTAL y badges. */
export default function OrdenTable({ orden }: Props) {
  return (
    <section className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
      <header className="flex flex-wrap items-center gap-x-8 gap-y-1 border-b border-slate-200 bg-slate-50 px-4 py-3 text-sm">
        <span>
          <span className="font-semibold text-slate-500">O.C. ANT:</span>{" "}
          {orden.oc_ant ?? "—"}
        </span>
        <span>
          <span className="font-semibold text-slate-500">REMISIÓN:</span>{" "}
          {orden.remision ?? "—"}
        </span>
        <span>
          <span className="font-semibold text-slate-500">FACTURA #:</span>{" "}
          {orden.factura}
        </span>
        {orden.needs_review && <ReviewBadge title="La orden tiene partidas por revisar" />}
      </header>

      <div className="overflow-x-auto">
        <table className="min-w-full text-sm">
          <thead>
            <tr className="bg-slate-100 text-left text-xs uppercase tracking-wide text-slate-600">
              <th className="px-3 py-2">Calibre</th>
              <th className="px-3 py-2">Seriación</th>
              <th className="px-3 py-2">Medida</th>
              <th className="px-3 py-2 text-right">Piezas</th>
              <th className="px-3 py-2 text-right"># Tarimas</th>
              <th className="px-3 py-2 text-right">Total</th>
              <th className="px-3 py-2 text-right">Costo</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {orden.partidas.map((p, i) => (
              <tr
                key={i}
                className={p.needs_review ? "bg-amber-50" : "hover:bg-slate-50"}
                title={p.needs_review ? p.motivos.join(" · ") : undefined}
              >
                <td className="px-3 py-2 font-medium">
                  {p.calibre}
                  {p.needs_review && <ReviewBadge title={p.motivos.join(" · ")} />}
                </td>
                <td className="px-3 py-2">{p.seriacion}</td>
                <td className="px-3 py-2">{p.medida}</td>
                <td className="px-3 py-2 text-right tabular-nums">{p.piezas}</td>
                <td className="px-3 py-2 text-right tabular-nums">{p.tarimas}</td>
                <td className="px-3 py-2 text-right tabular-nums">{money(p.total)}</td>
                <td className="px-3 py-2 text-right tabular-nums">{money(p.costo)}</td>
              </tr>
            ))}
          </tbody>
          <tfoot>
            <tr className="border-t-2 border-slate-300 bg-slate-50 font-semibold">
              <td className="px-3 py-2" colSpan={3}>
                TOTAL
              </td>
              <td className="px-3 py-2 text-right tabular-nums">{orden.total_piezas}</td>
              <td className="px-3 py-2 text-right tabular-nums">{orden.total_tarimas}</td>
              <td className="px-3 py-2 text-right tabular-nums">
                {money(orden.total_importe)}
              </td>
              <td className="px-3 py-2"></td>
            </tr>
          </tfoot>
        </table>
      </div>

      {orden.avisos.length > 0 && (
        <div className="border-t border-amber-200 bg-amber-50 px-4 py-2 text-xs text-amber-800">
          <p className="mb-1 font-semibold">Avisos de revisión</p>
          <ul className="list-inside list-disc space-y-0.5">
            {orden.avisos.map((a, i) => (
              <li key={i}>{a}</li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}

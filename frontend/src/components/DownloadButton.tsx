import { urlDescarga } from "../api/client";

interface Props {
  job: string | null;
}

/** Botón de descarga del .xlsx generado. */
export default function DownloadButton({ job }: Props) {
  if (!job) return null;
  return (
    <a
      href={urlDescarga(job)}
      className="inline-flex items-center gap-2 rounded-lg bg-emerald-600 px-4 py-2 text-sm font-medium text-white shadow-sm transition hover:bg-emerald-700"
      download
    >
      ⬇ Descargar Excel
    </a>
  );
}

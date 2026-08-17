import type { Resultado } from "../types";

const API_BASE = "/api";

export async function procesarArchivos(files: File[]): Promise<Resultado> {
  const form = new FormData();
  for (const f of files) {
    form.append("archivos", f);
  }
  const resp = await fetch(`${API_BASE}/procesar`, {
    method: "POST",
    body: form,
  });
  if (!resp.ok) {
    let detalle = `Error ${resp.status}`;
    try {
      const data = await resp.json();
      if (data?.detail) detalle = data.detail;
    } catch {
      // respuesta no-JSON
    }
    throw new Error(detalle);
  }
  return (await resp.json()) as Resultado;
}

export function urlDescarga(job: string): string {
  return `${API_BASE}/descargar/${job}`;
}

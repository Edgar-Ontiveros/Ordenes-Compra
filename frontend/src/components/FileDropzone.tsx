import { useCallback, useRef, useState } from "react";

const MAX_BYTES = 15 * 1024 * 1024; // ~15 MB, en línea con el backend.
const ACEPTADOS = [".xml", ".pdf"];

interface Props {
  onFiles: (files: File[]) => void;
  disabled?: boolean;
}

function esValido(file: File): boolean {
  const nombre = file.name.toLowerCase();
  return ACEPTADOS.some((ext) => nombre.endsWith(ext));
}

/** Drag-and-drop con validación de tipo y tamaño. */
export default function FileDropzone({ onFiles, disabled }: Props) {
  const [hover, setHover] = useState(false);
  const [errores, setErrores] = useState<string[]>([]);
  const inputRef = useRef<HTMLInputElement>(null);

  const procesar = useCallback(
    (lista: FileList | null) => {
      if (!lista) return;
      const validos: File[] = [];
      const errs: string[] = [];
      for (const f of Array.from(lista)) {
        if (!esValido(f)) {
          errs.push(`${f.name}: tipo no permitido (solo XML o PDF).`);
        } else if (f.size > MAX_BYTES) {
          errs.push(`${f.name}: excede 15 MB.`);
        } else {
          validos.push(f);
        }
      }
      setErrores(errs);
      if (validos.length) onFiles(validos);
    },
    [onFiles]
  );

  return (
    <div>
      <div
        onDragOver={(e) => {
          e.preventDefault();
          if (!disabled) setHover(true);
        }}
        onDragLeave={() => setHover(false)}
        onDrop={(e) => {
          e.preventDefault();
          setHover(false);
          if (!disabled) procesar(e.dataTransfer.files);
        }}
        onClick={() => !disabled && inputRef.current?.click()}
        role="button"
        tabIndex={0}
        aria-disabled={disabled}
        className={[
          "flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed p-10 text-center transition",
          hover ? "border-blue-500 bg-blue-50" : "border-slate-300 bg-white",
          disabled ? "cursor-not-allowed opacity-60" : "hover:border-blue-400",
        ].join(" ")}
      >
        <p className="text-lg font-medium text-slate-700">
          Arrastra aquí la factura (XML) y la proforma (PDF)
        </p>
        <p className="mt-1 text-sm text-slate-500">
          o haz clic para seleccionar. Puedes subir varias facturas a la vez.
        </p>
        <p className="mt-2 text-xs text-slate-400">XML / PDF · máx. 15 MB c/u</p>
        <input
          ref={inputRef}
          type="file"
          multiple
          accept=".xml,.pdf,application/pdf,text/xml"
          className="hidden"
          onChange={(e) => procesar(e.target.files)}
        />
      </div>
      {errores.length > 0 && (
        <ul className="mt-2 space-y-1 text-sm text-red-600">
          {errores.map((e, i) => (
            <li key={i}>• {e}</li>
          ))}
        </ul>
      )}
    </div>
  );
}

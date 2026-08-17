interface Props {
  title?: string;
}

/** Insignia que marca celdas/filas con needs_review. */
export default function ReviewBadge({ title }: Props) {
  return (
    <span
      title={title ?? "Requiere revisión manual"}
      className="ml-1 inline-flex items-center rounded-full bg-amber-100 px-2 py-0.5 text-xs font-medium text-amber-800 ring-1 ring-inset ring-amber-300"
    >
      ⚠ revisar
    </span>
  );
}

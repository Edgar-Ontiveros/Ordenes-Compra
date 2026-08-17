// Contratos espejo de app/models.py (Resultado/Orden/Partida).

export interface Partida {
  calibre: string;
  seriacion: string;
  medida: string;
  piezas: number;
  tarimas: number;
  total: number;
  costo: number | null;
  needs_review: boolean;
  motivos: string[];
  empaques: string[];
}

export interface Orden {
  oc_ant: string | null;
  remision: string | null;
  factura: string;
  serie: string | null;
  subtotal_cfdi: number | null;
  partidas: Partida[];
  total_piezas: number;
  total_tarimas: number;
  total_importe: number;
  needs_review: boolean;
  avisos: string[];
}

export interface Resultado {
  ordenes: Orden[];
  avisos: string[];
  job: string | null;
}

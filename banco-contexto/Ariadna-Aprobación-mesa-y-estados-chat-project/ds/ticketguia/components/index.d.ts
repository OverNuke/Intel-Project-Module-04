/** TicketGuía AI v1.2 — helpers on window.TicketGuia. Every helper returns an HTML string built only from tokens. */
export type Tone = 'error' | 'warning' | 'info' | 'success' | 'neutral' | 'muted';
export type Estado = 'Nuevo' | 'Asignado' | 'En curso' | 'Pendiente' | 'Resuelto' | 'Cerrado';
export type Prioridad = 'Crítica' | 'Alta' | 'Media' | 'Baja';
export interface ButtonProps { kind?: 'primary' | 'secondary' | 'ghost'; icon?: string; attrs?: string }
export interface StepperProps { labels: string[]; current: number; pend?: boolean; layout?: 'full' | 'compact' | 'vertical'; role?: 'usuario' | 'ti'; label?: string; slaText?: string | null; slaMin?: number | null; id?: string }
export interface StatusPillProps { text: string; tone: Tone; icon?: string }
export interface TicketGuia {
  ic(name: string, size?: 16 | 20 | 24, cls?: string): string;
  btn(label: string, props?: ButtonProps): string;
  iconBtn(icon: string, label: string, attrs?: string, tip?: 'right' | 'end' | 'start' | ''): string;
  pill(text: string, tone: Tone, icon?: string): string;
  estadoPill(estado: Estado, role: 'usuario' | 'ti'): string;
  prioPill(p: Prioridad, prefix?: string): string;
  slaPill(text: string, minutes: number | null): string;
  stepper(props: StepperProps): string;
  tile(t: [label: string, value: number, icon: string]): string;
  recordCard(ticket: { id: string; t: string; estado: Estado; when: string }, role?: 'usuario' | 'ti'): string;
  folderCard(item: [name: string, icon: string]): string;
  fieldTag(by: 'assistant' | 'todo' | ''): string;
  uploadZone(id: string, state?: '' | 'over' | 'file'): string;
  barChart(metric: { label: string; weeks: number[] }): string;
  sparkline(values: number[], label: string): string;
  miniCard(metric: object, extra?: string): string;
  incidentRows(rows: object[]): string;
  islandContent(key: 'open' | 'catalog' | 'closed' | 'equipo' | 'incidents' | 'tracker' | 'tiles'): string;
}

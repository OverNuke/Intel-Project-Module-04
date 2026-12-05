# TicketGuía AI — DESIGN.md (v1.5.2)

Help-desk companion over BMC Remedy (ITIL); one shell, three roles (Usuario, TI, Supervisor). The product built on it is called **Ariadna** (wordmark only, descriptor «Tu guía para solicitudes de TI»); this system keeps the name TicketGuía AI. Follow literally. Use token names only. Source of truth: `tokens.css` / `tokens.json`; live reference: `design-system.html` (v1.3) and the Ariadna prototype canvas (v1.5).

## 1. Fixed decisions

1. **Shell (REF-1, v1.5):** rail, top bar, greeting with one primary action ("Nuevo ticket"), four summary tiles, sections with "Ver todos (n)" and hairline dividers. Content adapts to the structure.
   - **Rail (v1.5):** wider than `bp-medium` it shows icon + title (`calc(size-rail * 3)` wide, no tooltip); at `bp-medium` and below, icons only (`size-rail`) with a `data-tip="right"` tooltip; at `bp-compact` a row. The rail never clips its tooltips. A group inside the rail (e.g. «Tus propios tickets») shows its label wider than `bp-medium`; at `bp-medium` and below the label is visually hidden (kept for screen readers) and a hairline separates the group; at `bp-compact` the separator is vertical. Unavailable items keep `aria-disabled` plus a described reason (v1.5.2).
   - **Views (v1.5):** each rail item opens its own view in the same shell; the active item carries `aria-current="page"`. Usuario: Inicio · Mis tickets · ¿Qué necesitas? · Mi equipo. Opening a view moves focus to its title.
2. **Chat entry:** only three triggers, marked `data-chat-trigger`: `new` ("Nuevo ticket"), `ticket` (help icon on a card, row or record), `catalog` (a catalog item). No other entry point.
3. **Chat state:** the chat fills the workspace; every visible shell section, rail included, collapses into an island, in order. The form is part of the chat, never an island. "Volver" is always visible.
4. **Islands:** expand on hover (after `duration-intent`), focus or click; collapse on Esc, leave, blur or a second click. Each is a `button` with `aria-expanded` and `aria-controls`; its read-only panel is a labeled `role="region"`. The panel's top aligns to its island's top. Islands show no tooltip: the panel header is the label.
5. **Sending:** the assistant fills fields and never sends. Only the user sends, with "Enviar solicitud".
6. **Density:** 1920×1080, comfortable. Body `text-body`, rows `size-row`, targets at least `size-control`; no horizontal scroll at 1920, 1440 or 1366 (see §9 for zoom).
7. **Icons:** Lucide outline, exact inlined geometry, `currentColor`; `size-icon-sm` inline, `size-icon-md` controls, `size-icon-lg` empty states only, each with its `icon-stroke-*`. Every icon has a purpose and a label.
8. **Themes and imagery (v1.5):** light only, `data-theme="grayscale | azul | verde"` on `<html>`. No photos or illustrations in the shell, the chat or the access screens. The public Landing may hold labeled image placeholders (dashed `color-border-control` frame on `color-surface`, `image` icon, a label saying what goes there and «pendiente») and a logo slot beside the wordmark until real assets exist.
9. **Emphasis:** at most one `color-inverted` card per view. Show selection with a border, never with inversion.
10. **Status:** always icon plus text, never color alone.
11. **Sections by role (v1.5):** every role raises its own tickets with the Usuario views. TI manages other people's tickets: «Seguimiento de tickets», the record and «Cierre con Ariadna». Supervisor is the only role that sees «Seguimiento del agente» and never manages other people's tickets. A section the role lacks shows «Sin acceso».
12. **Access (v1.5):** sign-in first; corporate SSO is `btn-primary`, email + password `btn-secondary`. SSO opens the account chooser (`acct` rows with a role pill). Sign-out from any role goes to «Sesión cerrada», whose «Volver a entrar» returns to sign-in.
13. **TI roles and actions (v1.5.1):** each TI department has a Líder (represents the area), a Supervisor (approves «pases de salida», sees the agent metrics), an Administrador (users and catalog, out of the prototype), Consultores TI (see and assign tickets, contact the user, reassign, close) and Operadores (see tickets, do the installation or manual work, add notes, mark as resolved; never assign or close). On the record TI can **Tomar** (→ En curso), **Contactar al usuario** when data is wrong or missing (→ Pendiente; the Usuario sees «Necesitamos un dato de tu parte»), **Reasignar** to a person or group, **Agregar nota**, and **Marcar como resuelto** (opens the closing). Reducing «Contactar al usuario» is what the assistant is for.
14. **Closing (v1.5):** TI closes; the assistant double-checks first. It reviews that the data is complete and consistent, that the people involved and the related IDs are in the report, that the archive is ready and that the entry for the organization's internal log is ready (the log's content is private: shown as a step without detail). Anything missing or wrong is named with where to fix it, and TI fixes it without starting over. Only TI's «Cerrar ticket» closes; the assistant never closes.
15. **Notification email (v1.5):** sent by the system when a ticket is created. To: the assigned TI group; Cc: the head of the requester's Subgerencia, plus the head of their Gerencia when Impacto is «Afecta a toda mi área» (v1.5.1). Content: ticket created, Resumen, a short Descripción, requester data (nombre, área, ubicación, contacto), Impacto, Urgencia, activo, attachments, link to the record. Only people involved receive it.
16. **Agent metrics (v1.5):** measured results (Adopción, Calidad del proceso and the proposed process counts) sit apart from **Estimaciones** (tiempo, satisfacción, ahorro), a block labeled «Estimaciones, no son resultados medidos». The view's one inverted card belongs to the estimates block. Never claim savings outside it.

## 2. Never (REF-6: the rejected v0.4 / v0.5 list)

Never: panels competing for width or height; icons above `size-icon-lg` or without purpose; the stock icon + title + description card; a main frame not from a reference; an always-present chat; a decision with no reference or rule; a hover state that matches the page background.

## 3. Tokens

- **Surfaces:** `color-canvas` page, `color-surface` cards, `color-container` gray group, `color-field` input fill, `color-accent-tint` selection and assistant label, `color-inverted` the single inverted card and tooltips.
- **Text:** `color-ink`; `color-muted` for meta, upcoming steps, muted SLA; `color-accent-text` for links; `color-on-*` on their fills.
- **Lines:** `color-hairline` decorates only; `color-border-control` bounds every control; widths `border-hairline`, `border-selected`, `border-focus` (ring and offset in `color-accent`).
- **Status:** `status-{error,warning,info,success,neutral}-{text,tint}`, for state only.
- **Charts:** `color-accent` for the current period, `color-chart-muted` for the past.
- **Scrim:** `color-scrim` behind an expanded island. Never darken further.
- **Type:** `font-ui` (Figtree), `font-display` (LT Remark, OFL), `font-mono` (IBM Plex Mono). Styles via `--text-<style>-*`: `greeting`, `title`, `metric`, `section`, `body`, `body-strong`, `label`, `meta`, `id`.
  - `font-display` sets only `greeting`, `title` and the Ariadna wordmark: LT Remark has old-style figures only.
  - `metric` is `font-ui` Bold with `text-numeric`; use `text-numeric` wherever numbers compare (tiles, tracker, SLA, deltas). `bundle.css` v1.2 still maps `--text-metric-family` to display: override it with `font-ui` until the bundle is regenerated.
  - `id` (mono) is for ticket and asset IDs only. Nothing smaller than `text-meta-size`.
- **Space:** `space-1`…`space-4` inside components, `space-5` for card padding and gaps, `space-6` between sections; gutter `space-7` up to `bp-standard`, `space-8` above, `space-4` at `bp-compact`.
- **Radius:** `radius-sm` chips and tooltip; `radius-md` tiles, cards, inputs, service cards; `radius-lg` containers, mini cards, island panel; `radius-xl` inverted card, chat panels, image placeholders; `radius-full` pills and the island container.
- **Elevation:** flat everywhere. `shadow-e1` only on overlays (island panel, tooltip, menu).
- **Breakpoints:** media queries can't read custom properties. Write `bp-compact`, `bp-medium` and `bp-standard` as literals inside `@media` only.

## 4. Components

- **Buttons:** `btn-primary` once per view (shell "Nuevo ticket", chat "Enviar solicitud", sent state "Ver mis tickets", record «Tomar» or «Marcar como resuelto», closing «Cerrar ticket»), `btn-secondary` pill, `btn-ghost` for back. Disable with `aria-disabled="true"` plus a visible reason. `icon-btn` is `size-control` with a label and tooltip.
- **Tooltip:** `data-tooltip`, placed with `data-tip="right | end | start"`. Use `end` near a right edge. Esc hides it. Never on islands.
- **Status pill:**
  - Estado: Nuevo info `inbox` · Asignado neutral `user-check` · En curso info `wrench` · Pendiente warning `circle-alert` · Resuelto success `circle-check` · Cerrado neutral `archive`.
  - Prioridad: Crítica error `octagon-alert` · Alta warning `chevrons-up` · Media info `chevron-up` · Baja neutral `chevron-down`.
  - SLA: always `clock`. Error tone under 1 h or overdue, warning under 4 h, otherwise muted.
- **Summary tile:** label, counting `metric`, icon; not interactive.
- **Record card (no colored edge):** mono ID, help trigger, "…" menu («Ver detalle»), title button to the detail view, compact stepper, Estado pill.
- **Service card (v1.5, replaces the folder-tab card):** `svc` card on `color-surface` with a `color-border-control` boundary; `svc-icon` square on `color-accent-tint`, name (`body-strong`), one meta line, `svc-cue` «Empezar con Ariadna →». Hover: `color-accent-tint` fill, `color-accent` border, the icon square turns `color-surface`, the arrow moves `space-1` (no movement under reduced motion). A catalog card is a `catalog` trigger; «Mi equipo» uses `svc--static` (hairline border, no hover, status pill).
- **Folder-tab card:** superseded by the service card in v1.5 (its hover matched `color-canvas`); kept for reference only.
- **Table (TI, ref-x-table):** `color-field` header band, `size-row` rows; columns ID, Resumen, Solicitante, Prioridad, Estado, Asignado a, SLA, actions; Prioridad and SLA sort (`aria-sort`); filter tabs; sideways scroll only inside its container.
- **Segmented:** `radiogroup` for settings, `tablist` for views.
- **Search select (v1.5.2):** a choice with more than six options (Reasignar, people, departments) is a search field (`role="combobox"`, `aria-activedescendant`) over a `listbox` capped at `size-control` × 5.5 that scrolls inside itself; each option has an icon, a name and a meta line; the active option shows an inset `border-focus` ring; selected = `color-accent-tint` + `check`; arrows move, Enter picks, Esc clears; a status line confirms the pick. Six options or fewer keep chips or option tiles.
- **Option tile (Impacto, Urgencia):** `radio` in a `radiogroup`; icon, label; selected = `border-selected` in `color-accent` plus `check`.
- **Check chip (Activo relacionado):** `checkbox`; check circle; pill; selected = `border-selected`.
- **Upload zone (Adjuntos):** dashed `color-border-control`, `upload` icon, hint "PNG o JPG · hasta 5 MB"; a real file `input` behind a `label`.
- **Summary rail:** `dl` rows (icon, label, value); "Sin datos de ejemplo" when DATA is silent.
- **Island:** `size-island` button in a `radius-full` rail (`size-island-rail`); panel `size-island-panel`, `radius-lg`, `shadow-e1`, capped at `size-viewport-w`. Hidden tooltips and panels take no space.
- **Tracker (Supervisor only, v1.5):** «Medido» `container` (Adopción bars with current week in accent, "actual", "Ver como tabla"; Calidad del proceso mini card, improves downward; proposed counts) and a separate «Estimaciones» `container` (tiempo, satisfacción, and the inverted Ahorro estimado card). Label "Datos de ejemplo"; never a ticket list.
- **Close check (v1.5):** `CloseCheck`, the closing's checklist: one `check-row` per check (icon + text; `circle-check` success, `triangle-alert` warning with what is missing and a link to fix it, `circle-dashed` muted for a step that runs on close). «Cerrar ticket» (`btn-primary`) stays `aria-disabled` with the reason until every check passes.
- **Notification email (v1.5):** `NotificationEmail`, a read-only preview of the email: header rows (De, Para, Cc, Asunto) in a `rail-rows` list, then the body on `color-surface`. Prototype only; the real email comes from the mail system.
- **Image placeholder (v1.5, Landing only):** see decision 8.
- **Empty state:** `size-icon-lg` icon plus one line.
- **Access and tracker (v1.4):** Alert, Filter chip, Ticket tracker table, Sign-in layout, Access state card, Session dialog, Profile menu; rules in `screens-and-access.md`.

## 5. Stepper

One component, three layouts: `full` (in a `band`), `compact` (cards), `vertical` (Línea de tiempo, Bitácora, `full` at `bp-compact`).

- **Done:** `circle-check`, "Completado", solid connector. **Current:** `circle-dot`, bold, "Paso actual", `aria-current="step"`, dotted connector in. **Upcoming:** `circle`, muted, "Por venir". **Skipped (Adjuntos only):** `circle-dashed`, "Omitido (opcional)".
- **Pendiente:** `triangle-alert` badge on the current node plus "Necesitamos un dato de tu parte" (Usuario) or "Pendiente" (TI). Never its own step.

Labels: use A Qué pasa · Detalles · Adjuntos · Revisión · Enviado. Use B Usuario: Recibido · Ya lo tiene un especialista · En revisión por TI · Resuelto · Cerrado. Use B TI: Nuevo · Asignado · En curso · Resuelto · Cerrado.

Use A: step 1 current until turn 2, then step 2. Step 2 is done once Impacto and Urgencia are set; step 3 when a file is added or skipped (optional); step 4 Revisión is current once Resumen, Descripción, Impacto and Urgencia are filled; step 5 Enviado only after the user presses "Enviar solicitud".

The time slot appears only in TI use B, for the SLA.

**One timeline per view (v1.5.2):** on a record or detail view the full stepper in its `band` shows above `bp-compact`, and there is no «Línea de tiempo» tab. At `bp-compact` and below the band hides and «Línea de tiempo» (the vertical layout) becomes a tab next to «Resumen». Never both at once.

## 6. Chat and form (alternative A)

- **Layout:** islands, then the conversation (`size-chat-max`, `aria-live="polite"`), then the "Tu solicitud" panel (`size-form-panel`) on the right.
- **Panel grid (ref-f-icg):** two columns with `space-5` gap; Resumen, Descripción, Activo relacionado and Adjuntos span both; Impacto and Urgencia sit side by side (their tiles stack inside each column); one bottom row: "Atrás" (ghost) and "Enviar solicitud" (primary). At `bp-medium` the panel stacks under the conversation and its grid becomes one column.
- **Script:** the opening depends on the trigger; turn 1 "¿desde cuándo?", turn 2 "¿mensaje en pantalla?", both with option pills (typed text follows the same path). Turn 3 card: "Lo enviaríamos a", "Te falta", "Todavía no se ha enviado nada", "Seguir después" (closes the chat) and "Revisar y enviar" (moves focus to the first missing field, else the send row; sends nothing). It does not repeat field values. Additions: a permission note, "Pasar con TI" / "Hablar con TI" handoff, and "Lo que revisé".
- **Fields:** Solicitante (read-only), Resumen, Descripción, Impacto and Urgencia (option tiles ("Solo me afecta a mí" / "Afecta a varias personas" / "Afecta a toda mi área"; "Puede esperar" / "Puedo trabajar con dificultad" / "No puedo trabajar"), Activo relacionado (check chips), Adjuntos (upload zone), Grupo asignado (suggested at turn 3).
- **Labels:** a chat-filled field shows "Lo llenó el asistente" (`sparkles`) and stays editable. An unfilled field shows "Por completar".
- **Send:** "Enviar solicitud" stays `aria-disabled` with the reason "Completa Resumen, Descripción, Impacto y Urgencia" until they are filled. On press: step 5 is done, the panel turns read-only and shows "Enviamos tu solicitud. Te avisaremos cuando la tome un especialista.", a simulation notice, the new ticket ID and the «Constancia de Ariadna» (solicitud atendida, validaciones, dónde participó una persona). "Ver mis tickets" (primary) opens Mis tickets with the new row first and focused (v1.5).
- **Prioridad** comes from Impacto × Urgencia (ITIL). Show it only as "Prioridad estimada", in review and in TI views.

## 7. Motion

Every transition names the state it communicates:

- Trigger into chat: Transformation, `easing-out`, `duration-chat`.
- Sections into islands: Offset & Delay + Parenting, `duration-micro` with `duration-stagger` (total ≤ 5 × stagger).
- Volver: Transformation reversed, `easing-in`, `duration-chat-out`.
- Island panel from its edge: Masking + Overlay + Obscuration, `duration-island-in` / `duration-island-out`.
- Tooltip: Easing after `duration-intent`, `duration-fast`.
- Numbers, bars, connectors: Value Change, `duration-value`.
- Check draw, filled field, sent state, a passed close check: Transformation (fade), `duration-micro`.
- Service card cue arrow: Offset, `duration-fast`; none under reduced motion.

No Parallax, Dolly & Zoom, Cloning or decorative Dimensionality. Under `prefers-reduced-motion` or `data-motion="reduce"`: `duration-reduced`, stagger and intent 0, fades only.

## 8. Content

es-MX everywhere. Plain words for Usuario; Remedy/ITIL terms for TI and Supervisor. Reuse DATA verbatim; extra sample data is allowed only when labeled «Datos de ejemplo» (v1.5). Never copy real people's names or contact data from any source; the organization structure may inspire areas and roles, never personal data or another organization's branding. Sample organization (v1.5.1, fictional): «Centro Administrativo Regional Sur», areas named Departamento › Subgerencia › Gerencia. Tickets may also come from other areas on someone's behalf (e.g. «Reasignación de equipo» when a PC passes to a new person). Keep the label "propuesta libre" on: Bitácora (vertical stepper, "Ahora" marker, type chips, entries from Estado and Asignado a), SLA (clock pill, "Vence en" in the record header, stepper time slot, no progress bar), and the copy proposals (upload hint, send confirmation, TI actions, close checks, email text).

## 9. Accessibility and responsiveness (acceptance criteria)

- **Zoom and reflow (1.4.4, 1.4.10):** at 200 % and 400 % nothing is lost and the page never scrolls sideways; only tables scroll, inside their container.
- **Page scroll:** the page scrolls as a whole; no fixed-height panes with hidden overflow. The conversation keeps `size-chat-min`. Opening the chat returns to the top.
- **Reflow:** at `bp-medium` the form stacks under the conversation, 4-up grids go 2-up and the rail drops its titles. At `bp-compact` the rail becomes a row, grids one column, the stepper vertical; islands hide and the chat takes the full width.
- **Focus and text:** visible focus on every step of the keyboard path; nothing sticky covers it (2.4.11); no fixed heights on text (1.4.12).

## 10. Change protocol

1. Edit `tokens_src.py`, never generated files; regenerate and re-run the contrast check (every pair, every theme).
2. Add a token only when none fits, with a usage line, and log it.
3. A fixed decision changes only with the product owner's written approval; flag conflicts, never resolve them silently.
4. Build new components from existing tokens and a named reference.
5. Re-run the self-check (all pass) and bump: patch fixes, minor tokens or components, major fixed decisions.

## 11. Changelog

- **v1.5.2 (2026-10-05):** one timeline per view (§5), Search select for long choices (§4), rail groups in icon and compact modes (decision 1). Patch: layout rules, no tokens.
- **v1.5.1 (2026-10-05):** TI roles per department (Líder, Supervisor, Administrador, Consultor TI, Operador) in decision 13; email Cc rule settled in decision 15; fictional sample organization and «Reasignación de equipo» in §8; «Pase de salida» proposed (approved by the Supervisor, logged in the Bitácora). Patch: wording only, no components or tokens.
- **v1.5 (2026-10-05):** Ariadna prototype iteration. Decisions 1, 8, 11 and 12 amended; 13–16 added (TI actions, closing with the assistant's double check, notification email, measured vs estimated metrics). Service card replaces the folder-tab card; labeled rail; rail views; sent state with ID and new row; Close check, Notification email and image placeholder documented; `bundle.css` v1.5 block. No new tokens. Decisions changed would be major by §10; the product owner chose v1.5. Approved by the product owner in the Ariadna session of 2026-10-04/05.
- **v1.4 (2026-10-03):** mockup iteration 1: decisions 11–12, seven access and tracker components, `screens-and-access.md`; no new tokens. Decision 11 would be major by §10; the product owner chose v1.4.
- **v1.3 (2026-10-03):** Stage A rev. 3.1. `metric` on `font-ui` with new `text-numeric`; island panels top-aligned, no island tooltips; the user sends ("Enviar solicitud", send state, use A driven by edits, "Revisar y enviar"); panel grid from ref-f-icg; REF-6 = failure list. ref-f-hubble pending (summary rail, segmented tabs, button pair inherited).
- **v1.2.1 (2026-10-03):** LT Remark as `font-display`; zoom and reflow fixes and tokens; §9 recorded.
- **v1.2 (2026-10-03):** First approved system (Stage A rev. 2).

## Files in this system

- `handoff/design-system.html`: self-contained reference and live prototype (v1.3).
- `handoff/ticketguia-tokens.css` · `.json`: developer tokens.
- `handoff/self-check.md`: the v1.3 self-check (16 rows) and every contrast pair.
- `stage-a-brief.md`: the approved brief (rev. 3.1), reference names and aliases, wireframes.
- `screens-and-access.md`: screen map, sign-in, session, role access, TI work and closing (v1.5).
- `components/bundle.js` (`window.TicketGuia`) · `bundle.css`: preview helpers and styles (v1.4 and v1.5 blocks at the end).


---

## Consuming this system (generated — do not edit)

Every path named below is under `project/` in this design system: read `project/api/tokens.md`, not `api/tokens.md`.

`components/bundle.js` defines `window.TicketGuia` (29 components); `components/bundle.css` is its stylesheet; `tokens.css` is every token as a CSS variable plus `@font-face` for the fonts. `components/bundle.css` reads its variables from `tokens.css`. Build any UI by mounting these components; never hand-build a control or draw an icon the system provides.

- **Standalone page:** inline `tokens.css` and `components/bundle.css` in a `<style>`, then `components/bundle.js` as a classic script (a file containing `</style`, `</script` or `<!--` breaks an inline element: write the sequence `<\/style`, `<\/script` or `\x3C!--` in your copy, or load that file by URL).
- **Design canvas:** bring `tokens.css`, `components/bundle.css`, `components/bundle.js` and `components/index.d.ts` (for the editor’s props panel) onto the canvas in full, as the canvas type’s design-system components reference says (a server-side copy first where it offers one); in each artboard that uses this system, right after the `support.js` line, load `tokens.css` first, then the stylesheet, then the script; mount with `<x-import component-from-global-scope="TicketGuia.<Comp>" …>`.
- **Slides deck, or any surface that cannot run the bundle:** tokens and fonts — the values are on `api/tokens.md`; the deck takes `tokens.json` by file path for its colour pickers, and fonts as “Fonts” below says.

Fonts: `tokens.css` loads each font from its file, by path.

- **Design canvas:** copy `fonts/Figtree-400.woff2`, `fonts/Figtree-500.woff2`, `fonts/Figtree-600.woff2`, `fonts/Figtree-700.woff2`, `fonts/IBMPlexMono-400.woff2`, `fonts/IBMPlexMono-500.woff2`, `fonts/LTRemark-400.woff2` and `fonts/LTRemark-700.woff2` to the same paths under the canvas’s `project/ds/<folder>/` (`<folder>` is the folder you install this system under; `fonts/Figtree-400.woff2` lands on `project/ds/<folder>/fonts/Figtree-400.woff2`), in the same call that installs this system; the copy of `tokens.css` that each artboard links loads them from there. If the install’s reply leaves a font out, bring that font in as for any other page.
- **Slides deck:** for each family you use in the deck (`faces` holds at most the number of typefaces Slides’ `deck-files.md` gives), install its file with the system and name the path it lands on as that family’s `src` in `project/deck.json` `faces`, under the key in the Slides column. A deck takes a font as a file only under the rule in Slides’ `fonts.md` (no space or leading underscore in its path, for two): any other font, or one kept by id, is uploaded as `fonts.md` says.
- **Any other page:** one file per family is enough (below: the upright face nearest regular weight; bold and italic synthesize). Fetch it as the fetch column says (Artifact tool `read`, that id or path as `path`), upload it as an asset (`publish`, `file_path`, `asset:true`) and declare it with an `@font-face { font-family: "<family>"; src: url(<uploaded>) }` rule.

| family | file | fetch | CSS | Slides `faces` key |
| --- | --- | --- | --- | --- |
| Figtree | `fonts/Figtree-400.woff2` (weight 400) | `read` the file with `project/` in front | `var(--font-ui)` | `figtree` |
| IBM Plex Mono | `fonts/IBMPlexMono-400.woff2` (weight 400) | `read` the file with `project/` in front | `var(--font-mono)` | `ibm-plex-mono` |
| LT Remark | `fonts/LTRemark-400.woff2` (weight 400) | `read` the file with `project/` in front | `var(--font-display)` | `lt-remark` |

**Read, per thing:** a component’s props, parts and examples: `api/components/<Comp>.md`; token values: `api/tokens.md`. After this README, fetch the cards and fonts you need in ONE message as parallel calls — none depends on another.

**Two rules.** Before you use a thing — a component, a token group, an icon, an asset — read its card from the index below; a value you did not read from a card is a guess. `tokens.json`, `manifest.json`, `components/index.d.ts` and `design-system.json` are sources for tools: hand them over. `components/<Comp>/README.md` is the long-form second read a card links to; `SKILL.md` and `artifact-type/` beside them are authoring guidance, not needed to consume the system.

## Index (generated — do not edit)

**Tokens**

- `api/tokens.md` — Every token: palette, type, spacing, radius, shadow, size, border, icon-stroke, duration, easing, z-index, breakpoint. (16.4k)

**Components** (`api/components/<Comp>.md`, 29)

- **Actions**: `Button` — Buttons carry actions; use exactly one btn-primary per view: «Nuevo ticket» in the shell, «Enviar solicitud» in the chat · `Tooltip` — Tooltips label icons and explain disabled controls; set data-tooltip on the trigger
- **Status**: `StatusPill` — Status pills show state with icon plus text, never color alone · `Chip` — Chips label a thing without acting on it; tags say who filled a field
- **Data display**: `SummaryTile` — Summary tiles show one count each in the row of four under the greeting · `RecordCard` — A record card summarizes one ticket for the Usuario shell · `FolderCard` — Superseded in v1.5 by ServiceCard; kept for reference · `SummaryRail` — The summary rail lists a record's facts as icon, label and value rows · `TrackerCards` — Tracker cards show the agent's five metrics to the Supervisor only · `IncidentTable` — The incident table is the TI list of tickets · `Bitacora` — Bitácora (propuesta libre) is the TI work log, newest first · `NotificationEmail` — A read-only preview of the email the system sends when a ticket is created (v1.5, decision 15); TI opens it from the record with «Ver correo de aviso» · `ServiceCard` — Service cards show what someone can ask for (the catalog) and the equipment they have (Mi equipo); they replace the folder-tab card in v1.5
- **Navigation**: `Stepper` — One stepper, three layouts (full, compact, vertical), two uses (form steps, ticket lifecycle) · `SegmentedControl` — Segmented controls switch between two or three views or settings; dotted tabs filter lists · `ProfileMenu` — The profile menu in the top bar shows who is signed in and holds «Cerrar sesión» (v1.4)
- **Forms**: `FormField` — Form fields: label above, soft filled input with a leading icon, origin tag on the right · `OptionTile` — Icon option tiles make a single choice (Impacto, Urgencia) inside a radiogroup · `CheckChip` — Check chips make multiple choices; options come only from Mi equipo · `UploadZone` — The upload zone collects an optional screenshot for Adjuntos
- **Overlays**: `Island` — Islands are the shell's sections collapsed beside the open chat, in their original order · `SessionDialog` — The session dialog warns before an inactivity timeout and lets the user stay (v1.4)
- **Chat**: `ChatMessage` — Chat messages carry the scripted conversation inside an aria-live="polite" thread
- **Access**: `AccessState` — Access state cards explain why the user left their section and give one way back: Sesión expirada, Sin acceso, Sesión cerrada (v1.4) · `SignIn` — The sign-in screen: corporate SSO first, email + password second, in the ref-f-gallery layout (v1.4)
- **Feedback**: `Alert` — Alerts carry one message about the whole form or screen: an error, a lockout or a confirmation (v1.4) · `CloseCheck` — The Close check is the assistant's double check before TI closes a ticket (v1.5, decision 14); TI presses «Cerrar ticket», never the assistant
- **Inputs**: `FilterChip` — Filter chips narrow the TI ticket list by Prioridad and SLA; several can be on at once (v1.4)
- **Data**: `TicketTracker` — «Seguimiento de tickets» is TI's core section: the incident list and, from an ID, the record (v1.4, decision 11)

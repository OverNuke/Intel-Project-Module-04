# Ariadna — Bloque 4 (código)

Asistente que recibe solicitudes de TI en lenguaje natural, las completa, clasifica y prepara el ticket para que una persona lo apruebe.

**Estado (2026-11-30): arquitectura, stack, consola y P-1 a P-6 aprobados; P-7, P-8 y la especificación de la etapa 1 aprobadas; los prompts para Claude Code están en `prompts/`. La etapa 1 (reglas de dominio en `backend/`) está implementada y probada; todavía no hay agente, grafo ni modelos.**

1. Reglas y requisitos: `requisitos/SRS-logica-negocio.md`
2. Diseño: `diseno/sistema.md`, `diseno/agente.md`, `diseno/gobernanza.md`, `diseno/diagramas/`, `diseno/adr/`
3. Evidencia reproducible: `diseno/evidencia/README.md`
4. Trabajo con Claude Code: `CLAUDE.md` y `.claude/`

## Pruebas de la etapa 1
Requiere `uv`. Usa Python 3.13.
```
cd backend
uv sync
uv run pytest
```
Última salida guardada: `diseno/evidencia/etapa-1-pytest.txt`.

## Comprobar el hook
```
python .claude/hooks/cargar_contexto.py --texto
```
Después abre Claude Code en esta carpeta y revisa con `/hooks` que aparezca `SessionStart`.
Si `python` no existe en tu PC, cambia `command` en `.claude/settings.json`.

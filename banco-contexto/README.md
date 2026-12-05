# Banco de contexto

Copias locales de lo que el agente de código necesita leer. El hook no puede abrir enlaces de claude.ai con sesión iniciada, por eso aquí viven copias.

- `fuentes/` documentos · `artefactos/` exports de artefactos · `curso/` lo que pide el curso · `diseno-ui/` copias del sistema de diseño y del prototipo (índice y huellas en su README)
- `manifest.json` registra origen, fecha de copia, estado y huella de cada archivo.

Para agregar o actualizar: copia el archivo, edita su entrada y ejecuta
`python .claude/hooks/cargar_contexto.py --registrar`.

Si la copia y el original difieren, manda el original. No guardes aquí llaves, correos reales ni datos reales.

## Referencias sin copia (diseño visual)
- Prototipo 4-oct: https://claude.ai/artifact/FPQhayKTuZpX2ybnD4EMMt
- Prototipo 6-oct: https://claude.ai/artifact/SA9hCv1E51WPDJHJxJ72cQ
- Sistema de diseño TicketGuía AI: repo `OverNuke/Intel-GenAI`, rama `Design-system-M02-project`

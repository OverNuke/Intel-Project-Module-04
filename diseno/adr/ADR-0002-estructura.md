# ADR-0002: separar interfaz y lógica en un solo repositorio

**Estado:** aceptada por Keff · **Fecha:** 2026-11-30

## Contexto
Keff no quiere mezclar interfaz y lógica. El primer canal es la consola; después puede haber web o Telegram. El curso pide un repositorio con README.

## Decisión propuesta
Un repositorio con `backend/` ahora y `frontend/` cuando exista una interfaz web. La documentación se queda en la raíz.

```
Intel-Project-Module-04/
├─ CLAUDE.md  README.md  .gitignore  .claude/
├─ requisitos/  diseno/  banco-contexto/  odd/  sdd/
├─ backend/
│  ├─ pyproject.toml  .env.example
│  ├─ src/ariadna/
│  │  ├─ dominio/          reglas puras: matriz, SLA, completitud, Guardian, escalamiento
│  │  ├─ agentes/          prompts y esquemas de salida de los cuatro agentes
│  │  ├─ grafo/            estado, nodos y aristas
│  │  ├─ aplicacion/       casos de uso: enviar_mensaje, decidir_aprobacion, ver_estado
│  │  ├─ infraestructura/  SQLite, correo, festivos, cliente MCP
│  │  └─ entradas/         consola.py (después api.py, telegram.py)
│  ├─ mcp_mesa/            servidor MCP propio
│  ├─ tests/
│  └─ datos/               semillas sintéticas
└─ frontend/               no se crea todavía
```

## La regla que importa
Las carpetas solo ayudan; lo que separa es la dirección de las dependencias.

1. `entradas/` solo llama a `aplicacion/`. No decide nada de negocio.
2. `aplicacion/` ejecuta el Guardian y después el grafo. Así ningún canal puede saltarse P-2.
3. `dominio/` no importa LangChain, LangGraph, SQLite ni código de las demás carpetas. Una prueba automática lo verifica.
4. `frontend/` habla con el backend solo por HTTP. No importa Python ni abre la base de datos.
5. Las llaves viven solo en el backend.

Consola y Telegram son **entradas del backend**, no frontend: no tienen interfaz propia que construir.

## Alternativas
- **`src/` en la raíz:** un nivel menos; suficiente si nunca hay web. Moverlo después obliga a cambiar rutas e instalación.
- **Dos repositorios:** dos README, versiones que sincronizar y más trabajo para quien evalúa.
- **Crear `frontend/` vacío:** git no guarda carpetas vacías y promete algo que no existe.

## Costos
Los comandos se ejecutan desde `backend/`. `.env.example` pasa a `backend/`. Si la web no llega, queda un nivel de carpeta de más.

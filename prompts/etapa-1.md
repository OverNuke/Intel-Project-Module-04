# Prompts para Claude Code · Etapa 1 (reglas de dominio)

Úsalos en orden, desde la raíz del repositorio. Cada uno termina con Claude Code detenido: revisa antes de seguir.
Usa `/clear` entre el plan, la implementación y la revisión; el hook vuelve a cargar el índice.

## Antes de empezar (una vez, a mano)
1. Decide si `banco-contexto/` entra a git. Si lo dudas, agrega la línea `banco-contexto/` a `.gitignore` **antes del primer commit**: sacarlo después del historial es mucho más difícil. Los archivos siguen en tu PC.
2. `git init`, `git add .`, revisa con `git status` que no aparezca `.env`, y `git commit -m "Bases y diseño de Ariadna"`.

## 1. Plan (sin código)
```
Vamos con la etapa 1. La especificación sdd/cambios/002-etapa-1-dominio/spec.md está aprobada.
Este cambio sigue el SDD manual de sdd/README.md; no abras otro flujo (ni ODD ni herramientas de SDD).

Primero comprueba el entorno y dime lo que ves: si el hook SessionStart te dio el índice del proyecto,
y las versiones de py, uv y git. Si falta algo, dime cómo instalarlo; no lo instales sin preguntar.

Lee antes de planear:
- la spec 002 y los criterios de precedencia de sdd/cambios/001-avisos-y-escalamiento/spec.md
- requisitos/SRS-logica-negocio.md (reglas, política 4.2, requisitos, hallazgos y sección 10)
- diseno/agente.md y diseno/adr/ADR-0002-estructura.md
- en banco-contexto/codigo-modulo-03/: nodo_guardian.js, nombres_sinteticos.json, evaluar_escalamiento.js,
  nodo_prioridad_sla.js, nodo_completitud.js y sus pruebas (pruebas_guardian*.js, pruebas_escalamiento.js,
  pruebas_nodo_emergencia.js, pruebas_sla.js y la parte de completitud de pruebas_tramo_b.js)
- banco-contexto/datos-modulo-03/ (CSV y README-semilla.md)

Escribe SOLO sdd/cambios/002-etapa-1-dominio/plan.md, con:
1. Árbol de archivos de backend/ para esta etapa.
2. Funciones públicas de cada módulo, con firmas y tipos, y de dónde salen sus datos.
3. Orden de construcción: esqueleto, guardian, riesgo, prioridad, sla, completitud.
4. Tabla de paridad: cada prueba de U3 que aplica, su equivalente en pytest y las que no aplican con el motivo.
5. Riesgos y cómo se detectan. Revisa al menos: diferencias de \b y \w con acentos entre JavaScript y Python;
   zonas horarias en Windows (tzdata); "activo" es "si" en el CSV y true en el JSON; H-2 (VPN pide 4 campos
   y el tope es 3 preguntas); la precedencia emergencia > escalamiento > bloqueado > vacío (D-07 define vacío).
6. Cómo se verifica la etapa.

P-7 y P-8 (correos) no son de esta etapa.
No escribas código ni crees backend/. Si la spec, el SRS y el código de U3 se contradicen, pregúntame.
Explica las decisiones de Python en lenguaje sencillo: vengo de Java. Al terminar, detente.
```

## 2. Tareas (cuando apruebes el plan)
```
Apruebo plan.md con estos cambios: <escribe los cambios, o "ninguno">.
Actualiza el plan si hace falta y escribe sdd/cambios/002-etapa-1-dominio/tareas.md.
Cada tarea debe ser pequeña y tener: archivos que toca, prueba que se escribe primero, criterio de terminado
y el comando para verificarla. Agrupa por módulo, en el orden del plan.
La primera tarea es el esqueleto: backend/pyproject.toml (uv, Python 3.13, pytest, ruff, tzdata) y la prueba
que falla si dominio/ importa LangChain, LangGraph, sqlite3 u otra capa.
No escribas código todavía. Al terminar, detente.
```

## 3. Implementación (una vez por módulo)
```
Apruebo tareas.md. Implementa SOLO las tareas del módulo: <esqueleto | guardian | riesgo | prioridad | sla | completitud>.

Forma de trabajo:
1. Escribe las pruebas, ejecútalas y muéstrame que fallan por la razón correcta.
2. Implementa lo mínimo para que pasen, con código claro antes que ingenioso.
3. Ejecuta pytest y ruff y pega la salida real.
4. Marca las tareas hechas en tareas.md.

Reglas:
- No cambies ni borres una prueba para que pase. Si un resultado difiere de U3, detente y dime cuál es y por qué.
- Datos sintéticos con dominios .example (algunas pruebas de U3 usan otros dominios: cámbialos).
- Sin dependencias nuevas fuera del plan.
- No hagas commit.

Al final explícame, con analogías de Java, las 3 a 5 cosas de Python más importantes de lo que escribiste,
y dime qué quedó sin cubrir. Detente.
```

## 4. Cierre y evidencia
```
Cierra la etapa 1.
1. Ejecuta todas las pruebas y ruff desde cero.
2. Guarda la salida completa en diseno/evidencia/etapa-1-pytest.txt, con fecha, comando y versiones.
3. Entrégame una tabla: criterio de aceptación de las specs 001 (solo precedencia) y 002, prueba que lo
   demuestra y resultado. Si un criterio no tiene prueba, dilo.
4. Lista las diferencias con U3 y los límites conocidos.
5. Actualiza el estado en README.md. Cambia el SRS solo si cambió un requisito, y pregúntame antes.
No marques nada como "probado" sin un archivo que lo respalde. No hagas commit. Detente.
```

## 5. Revisión independiente (en una sesión nueva, con /clear)
```
Eres revisor de la etapa 1 de Ariadna. No modifiques ningún archivo del repositorio.
Compara backend/ contra sdd/cambios/002-etapa-1-dominio/spec.md, la precedencia de la spec 001 y el SRS.
Ejecuta las pruebas tú mismo. Después intenta romper el Guardian y la precedencia con casos nuevos y sintéticos:
paráfrasis de inyección, datos personales con formatos raros, emergencia mezclada con texto de manipulación,
hechos negados o ya resueltos. Incluye casos de trabajo normal para medir falsos positivos.
Revisa que las pruebas puedan fallar (que no repitan la implementación) y que dominio/ no importe otras capas.
Reporta los hallazgos por gravedad, con archivo y línea, entrada usada, resultado obtenido y esperado.
Separa lo comprobado de lo que solo supones.
```

## Después de la revisión
Trae el reporte al chat de diseño. Ahí se decide qué se corrige y qué queda como límite declarado, y se preparan los prompts de la etapa 2.

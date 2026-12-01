# Diagramas (Ariadna — SRS v0.8) — solo texto

El export a Markdown no incluye los 3 diagramas (son widgets). Para verlos: https://claude.ai/artifact/MP51gBT1kEd6x8cqEtKqta , pestaña Diagramas.

1. Recorrido de una solicitud de TI (Capa 1): las reglas fijas se ejecutan antes y después de los modelos; el único paso que espera a una persona es la aprobación. Toda salida, incluidas las transferencias, deja una fila de medición.
2. Seis resultados y quién decide: emergencia y escalamiento se evalúan antes que el Orquestador; la prioridad crítica se transfiere antes de pedir aprobación.
3. Aprobación: el registro solo ocurre si el agente de TI elige Aprobar; rechazo o 24 h sin respuesta no generan folio y avisan al usuario.

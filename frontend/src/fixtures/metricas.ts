// Cifras de prueba de «Seguimiento del agente» para la API simulada: cuadran entre sí y mezclan cifras con y sin
// porcentaje (menos de 10 casos).
import type { Metricas } from "../domain/index.ts";

export const METRICAS_DE_PRUEBA: Metricas = {
  desde: "2026-12-01T10:00:00-06:00",
  terminadas: 14,
  transferidas: { casos: 4, porcentaje: 29 },
  motivos: [
    { motivo: "emergencia", casos: 2, porcentaje: null },
    { motivo: "falla_modelo", casos: 2, porcentaje: null },
  ],
  aprobacion: {
    casos: 10,
    resultados: [
      { resultado: "registradas", casos: 8, porcentaje: 80 },
      { resultado: "rechazadas", casos: 1, porcentaje: 10 },
      { resultado: "vencidas", casos: 1, porcentaje: 10 },
    ],
  },
  preguntas: { casos: 14, promedio: 1.5 },
  escalamientos: [
    { fuente: "lista", casos: 2 },
    { fuente: "enrutador", casos: 1 },
  ],
  tiempoHastaRegistro: { casos: 8, medianaSegundos: null },
};

export const SIN_METRICAS: Metricas = {
  desde: null,
  terminadas: 0,
  transferidas: { casos: 0, porcentaje: null },
  motivos: [],
  aprobacion: {
    casos: 0,
    resultados: [
      { resultado: "registradas", casos: 0, porcentaje: null },
      { resultado: "rechazadas", casos: 0, porcentaje: null },
      { resultado: "vencidas", casos: 0, porcentaje: null },
    ],
  },
  preguntas: { casos: 0, promedio: null },
  escalamientos: [
    { fuente: "lista", casos: 0 },
    { fuente: "enrutador", casos: 0 },
  ],
  tiempoHastaRegistro: { casos: 0, medianaSegundos: null },
};

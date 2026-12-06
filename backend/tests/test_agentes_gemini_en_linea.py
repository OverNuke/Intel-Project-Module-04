"""UNA llamada real al Enrutador con un texto sintetico (ODD agentes-gemini). Excluida por defecto (`en_linea`).

Gasta 1 de las 20 llamadas diarias del nivel gratuito del modelo PRINCIPAL. Necesita `GOOGLE_API_KEY` y
`ARIADNA_MODELO_PRINCIPAL` en el entorno; sin ellas se omite. No imprime ni guarda ninguna llave.

    cd backend && uv run pytest -m en_linea tests/test_agentes_gemini_en_linea.py -q
"""

import os

import pytest
from ayudas_modelos import CatalogoFalso

from ariadna.agentes.contratos import Area, EntradaEnrutador, SalidaEnrutador
from ariadna.infraestructura.agentes_gemini import construir_agentes

pytestmark = [
    pytest.mark.en_linea,
    pytest.mark.skipif(
        not (os.environ.get("GOOGLE_API_KEY") and os.environ.get("ARIADNA_MODELO_PRINCIPAL")),
        reason="faltan GOOGLE_API_KEY o ARIADNA_MODELO_PRINCIPAL",
    ),
]

AREAS = [
    Area(codigo="TI", nombre="Tecnologia", palabras_clave=["vpn", "correo", "impresora", "contrasena"]),
    Area(codigo="RH", nombre="Recursos Humanos", palabras_clave=["vacaciones", "nomina", "incapacidad"]),
]


def test_el_enrutador_real_devuelve_una_salida_valida_para_un_texto_sintetico():
    modelo = os.environ["ARIADNA_MODELO_PRINCIPAL"]
    conjunto = construir_agentes(
        modelo_principal=modelo, modelo_redactor=modelo, modelo_respaldo=modelo, catalogo=CatalogoFalso(),
    )
    # Sin `traducir_errores` de por medio habria un error crudo; aqui un 429 o un 4xx saldria como ErrorDeModelo
    # o ServicioNoDisponible, que es justo lo que se quiere ver.
    salida = conjunto.principal.enrutador(EntradaEnrutador(texto="No puedo conectarme a la VPN desde casa", areas=AREAS))
    assert isinstance(salida, SalidaEnrutador)
    assert salida.ruta in {"incidente", "solicitud", "falta_informacion", "fuera_de_alcance"}
    assert salida.area in {"TI", "RH", None}

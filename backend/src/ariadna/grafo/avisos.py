"""Avisos por correo: destinatario siempre de la configuracion y un envio por hilo y tipo (P-8, P-1)."""

from ariadna.dominio.recorte import recortar
from ariadna.dominio.riesgo import TipoRiesgo
from ariadna.grafo.herramientas import ASUNTO_MAXIMO, CUERPO_MAXIMO, EntradaAvisarPorCorreo
from ariadna.grafo.puertos import Configuracion, Correo, ErrorDeEnvio, Notificador, Registro

_A_TI = {"emergencia", "transferencia", "aprobacion"}
_POR_TIPO = {TipoRiesgo.PERDIDA, TipoRiesgo.LABORAL, TipoRiesgo.LEGAL}


def _destinatario(config: Configuracion, tipo: str) -> str:
    """El correo se arma con un ROL (el tipo de aviso), nunca con texto libre (P-1)."""
    if tipo in _A_TI:
        return config.contacto_ti
    try:
        riesgo = TipoRiesgo(tipo)
    except ValueError:
        riesgo = None
    if riesgo in _POR_TIPO:
        return config.contactos_por_tipo.get(riesgo) or config.contacto_ti
    raise ValueError(f"tipo de aviso desconocido: {tipo!r}")


def armar_correo(
    *, config: Configuracion, tipo: str, id_hilo: str, asunto: str, cuerpo: str
) -> Correo:
    destinatario = _destinatario(config, tipo)  # primero: un tipo desconocido da el mismo ValueError de siempre
    # N-3: un correo obligatorio (emergencia, escalamiento) no puede fallar por un texto enorme. Se recorta con
    # una marca visible y despues se valida; el esquema no admite `destinatario` ni `empresa_id` (P-1, BR-16).
    entrada = EntradaAvisarPorCorreo(
        tipo=tipo, id_hilo=id_hilo,
        asunto=recortar(asunto, ASUNTO_MAXIMO), cuerpo=recortar(cuerpo, CUERPO_MAXIMO),
    )
    return Correo(
        entrada.tipo, config.empresa_id, entrada.id_hilo, destinatario, entrada.asunto, entrada.cuerpo
    )


def enviar_aviso_unico(*, registro: Registro, notificador: Notificador, correo: Correo) -> bool:
    """Un correo por hilo y tipo (P-8). Devuelve True si el aviso ya quedo enviado (registrado).

    Solo un envio exitoso lo marca. Si falla devuelve False y la siguiente activacion
    lo reintenta. El usuario recibe su respuesta en ambos casos (D-17).

    «Enviado» no es «entregado» (spec 012): junto con la marca se guarda si el notificador lo mando a una persona
    (`aviso_entregado`). El texto que lee el usuario depende de eso, no de que no haya habido una excepcion.
    """
    if registro.aviso_enviado(correo.empresa_id, correo.id_hilo, correo.tipo):
        return True
    try:
        notificador.enviar(correo)
    except ErrorDeEnvio:
        return False
    registro.marcar_aviso(
        correo.empresa_id, correo.id_hilo, correo.tipo, entregado=notificador.entrega_a_personas(correo)
    )
    return True

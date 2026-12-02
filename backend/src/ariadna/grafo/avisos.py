"""Avisos por correo: destinatario siempre de la configuracion y un envio por hilo y tipo (P-8, P-1)."""

from ariadna.dominio.riesgo import TipoRiesgo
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
    return Correo(tipo, config.empresa_id, id_hilo, _destinatario(config, tipo), asunto, cuerpo)


def enviar_aviso_unico(*, registro: Registro, notificador: Notificador, correo: Correo) -> bool:
    """Un correo por hilo y tipo (P-8). Devuelve True si el aviso ya quedo enviado.

    Solo un envio exitoso lo marca. Si falla devuelve False y la siguiente activacion
    lo reintenta. El usuario recibe su respuesta en ambos casos (D-17).
    """
    if registro.aviso_enviado(correo.empresa_id, correo.id_hilo, correo.tipo):
        return True
    try:
        notificador.enviar(correo)
    except ErrorDeEnvio:
        return False
    registro.marcar_aviso(correo.empresa_id, correo.id_hilo, correo.tipo)
    return True

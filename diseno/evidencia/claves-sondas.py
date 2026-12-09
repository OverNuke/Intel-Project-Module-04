"""Sonda de la spec 011: qué frases con una contraseña sintética deja pasar el Guardian.

Desde backend/:  PYTHONUTF8=1 uv run python ../diseno/evidencia/claves-sondas.py
La salida sustituye el valor sintético por <secreto>.
"""

from ariadna.dominio.guardian import guardar

SECRETO = "Verano2026!"  # sintetico
CON_SECRETO = [
    "La contraseña es {s}", "Mi clave: {s}", "password={s}", "mi pin es {s}",
    "La contraseña de la VPN es {s}", "La contraseña del correo corporativo de ventas es {s}",
    "Contraseña nueva: {s}", "La nueva clave temporal es {s}", "Se restableció tu contraseña temporal: {s}",
    "Se cambió la contraseña a {s}", "Mi contraseña actual es {s}", "contraseña {s}",
    "Mi contraseña es: {s}", "La clave es la siguiente: {s}", "Usa {s} como contraseña",
    "Puse de contraseña {s}", "Mi contraseña, {s}, ya no funciona", "La contraseña era {s}",
    "La contraseña quedó como {s}", "contraseña -> {s}", "La contraseña es\n{s}",
    "contrasenia: {s}", "mi password nuevo es {s}", "passw: {s}", "las credenciales son admin / {s}",
    "usuario: soporte contraseña temporal {s}", "my password is {s}", "the new password: {s}",
]
SIN_SECRETO = [
    "No recuerdo mi contraseña", "La contraseña es incorrecta", "Mi clave: no funciona",
    "Necesito cambiar la contraseña de la VPN", "El pin es obligatorio", "La contraseña nueva no me deja entrar",
    "Olvidé la contraseña temporal que me dieron ayer", "La llave de la oficina está rota",
    "Mi contraseña expiró: necesito ayuda", "La clave del problema es el cable",
]
print("== con secreto (FUGA = el secreto queda visible)")
for plantilla in CON_SECRETO:
    texto = plantilla.format(s=SECRETO)
    r = guardar(texto)
    print("FUGA " if "Verano2026" in r.texto_enmascarado else "ok   ", repr(plantilla), "->", repr(r.texto_enmascarado.replace(SECRETO, "<secreto>")))
print("== sin secreto (MASCARA = enmascara de mas)")
for texto in SIN_SECRETO:
    r = guardar(texto)
    if r.texto_enmascarado != texto:
        print("MASCARA", repr(texto), "->", repr(r.texto_enmascarado))

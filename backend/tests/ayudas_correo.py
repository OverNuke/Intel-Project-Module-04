"""Transporte SMTP falso (spec 010): ninguna prueba abre la red. Todas las direcciones son sinteticas."""

REMITENTE = "envios@demo.example"
BUZON = "buzon@demo.example"
CLAVE = "clavesintetica12"


class TransporteFalso:
    """Imita lo que se usa de `smtplib.SMTP_SSL`: abrir, entrar, `login`, `send_message` y salir.

    `falla_al_abrir`, `falla_al_entrar`, `falla_al_enviar` y `falla_al_salir` son excepciones que se lanzan en
    ese paso mientras sigan puestas.
    """

    def __init__(self, *, falla_al_abrir=None, falla_al_entrar=None, falla_al_enviar=None, falla_al_salir=None):
        self.falla_al_abrir = falla_al_abrir
        self.falla_al_entrar = falla_al_entrar
        self.falla_al_enviar = falla_al_enviar
        self.falla_al_salir = falla_al_salir
        self.aperturas = []  # (servidor, puerto, timeout, context)
        self.logins = []  # (usuario, clave)
        self.enviados = []  # EmailMessage

    def __call__(self, servidor, puerto, *, timeout, context):
        self.aperturas.append((servidor, puerto, timeout, context))
        if self.falla_al_abrir:
            raise self.falla_al_abrir
        return self

    def __enter__(self):
        return self

    def __exit__(self, *_):
        if self.falla_al_salir:
            raise self.falla_al_salir
        return False

    def login(self, usuario, clave):
        if self.falla_al_entrar:
            raise self.falla_al_entrar
        self.logins.append((usuario, clave))

    def send_message(self, mensaje):
        if self.falla_al_enviar:
            raise self.falla_al_enviar
        self.enviados.append(mensaje)
        return {}

"""Los canales: sitios desde los que se puede hablar con Violeta que no son
la ventana de la aplicación.

POR QUÉ UNA INTERFAZ CON UNA SOLA IMPLEMENTACIÓN

Alfa pidió Telegram el 15 de septiembre de 2026, y en la misma frase pidió
«dejar la opción abierta para más adelante si algún usuario prefiere
conectarla a WhatsApp». WhatsApp hoy no se puede: necesita la Cloud API de
Meta, con cuenta de empresa, verificación de número y dinero pasado un tramo.

Así que lo que se hace por WhatsApp hoy es esto: escribir Telegram como **una**
implementación de un contrato de cuatro métodos, para que el segundo canal sea
un archivo nuevo y no reabrir el chat entero. Si Telegram se hubiera escrito
como un caso suelto, el segundo habría obligado a extraer la interfaz a
posteriori, que es cuando ya hay cosas que dependen de la forma vieja.

LAS TRES DECISIONES DE SEGURIDAD, y ninguna es opcional
------------------------------------------------------

1. **Un canal habla con el CHAT, nunca con el modo agente.** Detrás del agente
   hay `python_run` y `shell_run`: un mensaje desde un móvil que pueda ejecutar
   código en el PC de Alfa es una puerta trasera con forma de comodidad. Si
   algún día se quiere, será una decisión aparte y con su propio interruptor.

2. **Lista blanca de quién puede hablar.** No «los que sepan el nombre del
   bot»: los ids que Alfa haya autorizado, y nadie más. Un bot de Telegram es
   público por diseño — cualquiera que dé con él le escribe.

3. **A un desconocido no se le contesta nada.** Ni «no estás autorizado». Esa
   respuesta confirma que el bot existe, que está vivo y que hay algo detrás
   que decide. Se ignora y se apunta su id en local, para que Alfa pueda
   autorizarlo si resulta que era él desde otro teléfono.
"""
from __future__ import annotations


class Canal:
    """Un sitio desde el que llegan mensajes y al que se responde.

    Cuatro métodos y ninguno más. El contrato es pequeño a propósito: lo que
    cambia entre Telegram y WhatsApp es cómo se pide y cómo se manda, no qué
    significa una conversación.
    """

    nombre: str = ""

    def configurado(self) -> bool:
        """Si tiene lo que necesita para funcionar (credenciales, permisos)."""
        raise NotImplementedError

    def arrancar(self, al_llegar) -> dict:
        """Empieza a escuchar. `al_llegar(quien, texto) -> str` es quien
        contesta; el canal no sabe qué dice Violeta ni le corresponde."""
        raise NotImplementedError

    def parar(self) -> dict:
        raise NotImplementedError

    def estado(self) -> dict:
        """Qué está pasando, para enseñárselo a Alfa sin que tenga que
        adivinar si funciona."""
        raise NotImplementedError


_CANALES: dict[str, Canal] = {}


def registrar(canal: Canal) -> None:
    _CANALES[canal.nombre] = canal


def buscar(nombre: str) -> Canal | None:
    return _CANALES.get(nombre)


def todos() -> list[Canal]:
    return list(_CANALES.values())


from . import telegram  # noqa: E402,F401  (registra al importar)

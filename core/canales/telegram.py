"""Hablarle a Violeta desde el móvil, por Telegram.

POR QUÉ TELEGRAM Y NO OTRO — 15 de septiembre de 2026, pedido por Alfa.

La API de bots es **HTTPS y nada más**: `requests` ya es dependencia, así que
esto **no añade ninguna**. El token lo da @BotFather gratis en dos minutos y no
hace falta registrar nada, ni verificar un número, ni una cuenta de empresa.
WhatsApp pide las tres cosas y además se paga pasado un tramo; por eso hoy es
Telegram y por eso el contrato vive en `core/canales/__init__.py`.

CÓMO ESCUCHA: `getUpdates` con espera larga
-------------------------------------------
Telegram ofrece dos formas. Los *webhooks* son más elegantes y necesitan que el
PC de Alfa sea alcanzable desde internet —IP pública, o un túnel, o abrir el
router—. Nada de eso cabe en un producto local-first que tiene que funcionar el
primer día sin configurar la red de nadie.

El *long polling* es al revés: Violeta llama a Telegram y Telegram no contesta
hasta que hay algo o pasan 30 segundos. Una conexión saliente, ningún puerto
abierto, y el consumo es el de una petición cada medio minuto.

LO QUE NO HACE, Y ES DELIBERADO
-------------------------------
**Un mensaje de Telegram va al CHAT, nunca al modo agente.** Detrás del agente
hay `python_run` y `shell_run`. Un mensaje desde un móvil que pueda ejecutar
código en el PC de Alfa no es una comodidad: es una puerta trasera. Si algún
día se quiere, será una decisión aparte con su propio interruptor y su propia
conversación.
"""
from __future__ import annotations

import json
import os
import threading
import time
from contextlib import contextmanager
from pathlib import Path

import requests

from . import Canal, registrar

API = "https://api.telegram.org"
_POR_DEFECTO = Path(__file__).parent.parent.parent / "data" / "telegram.json"

# Cuánto espera Telegram antes de contestar «no hay nada». Medio minuto es lo
# que recomienda su documentación: más corto son llamadas de más para nada, y
# más largo empieza a chocar con timeouts de red por el camino.
ESPERA_LARGA = 30

# Telegram corta los mensajes en 4096 caracteres. Se parte aquí, en trozos algo
# menores, porque una respuesta larga de Violeta los pasa sin esfuerzo y la
# alternativa es que Telegram devuelva un error y Alfa no reciba NADA.
TOPE_MENSAJE = 3900

# Cada cuanto se repite el «escribiendo...». Telegram lo apaga a los cinco
# segundos; cuatro deja margen para que no parpadee entre uno y el siguiente.
AVISO_ESCRIBIENDO = 4


def _ruta() -> Path:
    base = os.environ.get("VIOLETA_DATA_DIR")
    return Path(base) / "telegram.json" if base else _POR_DEFECTO


def ajustes() -> dict:
    """El token y quién puede hablar. Vive en `data/`, que no se versiona.

    `permitidos` son ids numéricos de chat, no nombres de usuario: el nombre se
    puede cambiar en Telegram en cualquier momento y el id no.
    """
    d = {"token": "", "permitidos": [], "activo": False, "desconocidos": []}
    try:
        d.update(json.loads(_ruta().read_text(encoding="utf-8")))
    except Exception:
        pass
    return d


def guardar(nuevos: dict) -> dict:
    d = ajustes()
    for k in ("token", "permitidos", "activo", "desconocidos"):
        if k in nuevos:
            d[k] = nuevos[k]
    # AUTORIZAR A ALGUIEN LO SACA DE PENDIENTES.
    #
    # `desconocidos` es un buzón, no un historial: lo que hay ahí es lo que
    # está sin decidir. El 16 de octubre de 2026, al autorizar a Alfa por
    # primera vez, su id se quedó en las dos listas y la interfaz le enseñaba
    # un aviso de alguien a quien él mismo acababa de dar permiso.
    #
    # Por valor y no por tipo: Telegram los manda como número y la interfaz
    # los devuelve como texto.
    si = {str(x) for x in (d.get("permitidos") or [])}
    d["desconocidos"] = [x for x in (d.get("desconocidos") or [])
                         if str(x) not in si]
    p = _ruta()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
    return d


def _partir(texto: str, tope: int = TOPE_MENSAJE) -> list[str]:
    """Trozos que Telegram acepte, cortando por líneas y no a machete.

    Cortar a mitad de una palabra —o peor, a mitad de un bloque de código— hace
    que una respuesta buena llegue ilegible. Se busca el último salto de línea
    que quepa; si no hay ninguno en todo el trozo, entonces sí se corta seco,
    porque un párrafo de 4.000 caracteres sin un salto no da más opciones.
    """
    texto = texto or ""
    if len(texto) <= tope:
        return [texto] if texto else []
    trozos = []
    while texto:
        if len(texto) <= tope:
            trozos.append(texto)
            break
        corte = texto.rfind("\n", 0, tope)
        if corte < tope // 2:
            corte = tope
        trozos.append(texto[:corte])
        texto = texto[corte:].lstrip("\n")
    return trozos


class Telegram(Canal):
    nombre = "telegram"

    def __init__(self):
        self._hilo: threading.Thread | None = None
        self._parar = threading.Event()
        self._ultimo = 0
        self._vivo = False
        self._error = ""
        self._recibidos = 0

    # ------------------------------------------------------------- estado

    def configurado(self) -> bool:
        a = ajustes()
        return bool(a.get("token")) and bool(a.get("permitidos"))

    def estado(self) -> dict:
        a = ajustes()
        return {
            "nombre": self.nombre,
            "hay_token": bool(a.get("token")),
            "permitidos": len(a.get("permitidos") or []),
            "desconocidos": a.get("desconocidos") or [],
            "escuchando": self._vivo,
            "recibidos": self._recibidos,
            "error": self._error,
        }

    # --------------------------------------------------------- la escucha

    def arrancar(self, al_llegar) -> dict:
        if self._vivo:
            return {"success": True, "ya": True}
        a = ajustes()
        if not a.get("token"):
            return {"success": False,
                    "error": "Falta el token del bot. Te lo da @BotFather en "
                             "Telegram, gratis, y se pega en Configuración."}
        # SIN AUTORIZADOS SE ESCUCHA IGUAL, para aprender quién es Alfa.
        #
        # Aquí había un callejón sin salida, encontrado el 16 de octubre de
        # 2026 al encender Telegram por primera vez: esto se negaba diciendo
        # «escríbele al bot una vez y su id aparecerá aquí», y el id sólo
        # aparece si está escuchando, porque lo apunta `_atender`. Para
        # autorizar hacía falta un id, y para tener un id hacía falta estar
        # autorizado. El mensaje prometía lo que el código impedía.
        #
        # Abrirlo es seguro porque el canal YA no le contesta a los
        # desconocidos --ni siquiera «no estás autorizado», que confirmaría
        # que hay algo detrás--: escuchar con cero autorizados es apuntar ids
        # y no hablar con nadie.
        aprendiendo = not a.get("permitidos")
        self._parar.clear()
        self._error = ""
        self._hilo = threading.Thread(target=self._escuchar, args=(al_llegar,),
                                      daemon=True, name="telegram")
        self._hilo.start()
        return {"success": True, "aprendiendo": aprendiendo}

    def parar(self) -> dict:
        self._parar.set()
        self._vivo = False
        return {"success": True}

    def _escuchar(self, al_llegar) -> None:
        self._vivo = True
        try:
            while not self._parar.is_set():
                try:
                    for quien, texto in self._pedir():
                        if self._parar.is_set():
                            break
                        self._atender(quien, texto, al_llegar)
                except Exception as e:
                    # Nunca se sale del bucle por un fallo de red. El móvil de
                    # Alfa se queda sin cobertura, el wifi se corta, Telegram
                    # devuelve un 502: eso no puede apagar el canal para
                    # siempre y obligarle a volver a la aplicación a
                    # reactivarlo.
                    self._error = f"{type(e).__name__}: {e}"[:160]
                    self._parar.wait(5)
        finally:
            self._vivo = False

    def _pedir(self):
        """Los mensajes nuevos. Bloquea hasta 30 s si no hay ninguno."""
        a = ajustes()
        r = requests.get(
            f"{API}/bot{a['token']}/getUpdates",
            params={"offset": self._ultimo + 1, "timeout": ESPERA_LARGA,
                    "allowed_updates": json.dumps(["message"])},
            timeout=ESPERA_LARGA + 10)
        r.raise_for_status()
        self._error = ""
        for u in (r.json().get("result") or []):
            self._ultimo = max(self._ultimo, u.get("update_id", 0))
            msg = u.get("message") or {}
            texto = (msg.get("text") or "").strip()
            quien = (msg.get("chat") or {}).get("id")
            if texto and quien is not None:
                yield quien, texto

    def _atender(self, quien, texto, al_llegar) -> None:
        a = ajustes()
        permitidos = [str(x) for x in (a.get("permitidos") or [])]
        if str(quien) not in permitidos:
            # NO se contesta. Contestar —aunque sea «no estás autorizado»—
            # confirma que el bot está vivo y que hay algo detrás decidiendo.
            # Se apunta el id en local para que Alfa pueda autorizarlo si
            # resulta que era él desde otro teléfono.
            desconocidos = a.get("desconocidos") or []
            if str(quien) not in [str(x) for x in desconocidos]:
                guardar({"desconocidos": (desconocidos + [quien])[-10:]})
            return
        self._recibidos += 1
        with self._escribiendo(quien):
            try:
                respuesta = al_llegar(quien, texto)
            except Exception as e:
                # EL MOTIVO NO SE TIRA. Esto decía «(TypeError)» y nada más:
                # ni mensaje, ni línea, ni en qué parte del camino. Alfa lo
                # recibió dos veces el 16 de octubre de 2026 y nos costó media
                # tarde, porque el error que teníamos delante no decía nada y
                # acabamos mirando otro defecto que sí existía pero no era
                # éste.
                #
                # Al móvil, el tipo Y EL MENSAJE, que es lo que identifica el
                # fallo. El rastro entero no: veinte líneas de Python en un
                # teléfono no ayudan a nadie. Ese se guarda aquí, que
                # `/api/canales` ya publica, para leerlo con calma.
                import traceback
                self._error = traceback.format_exc()[-1600:]
                try:
                    from core.bitacora import anotar
                    anotar(f"fallo contestando por telegram: "
                           f"{type(e).__name__}: {e}", donde="telegram")
                except Exception:
                    pass
                respuesta = ("Me he encontrado un problema contestando eso.\n\n"
                             f"{type(e).__name__}: {e}")
        self.responder(quien, respuesta)

    @contextmanager
    def _escribiendo(self, quien):
        """«Escribiendo...» mientras piensa, hasta que conteste.

        ALFA, 16 de octubre de 2026: «no la veo que esté trabajando». Y tenía
        razón en lo que veía: su primer mensaje largo la tuvo seis minutos
        pensando --medido contra el motor: 5.684 tokens de prompt, 295
        segundos sólo para leerlo-- sin una sola señal.

        Desde el móvil, Violeta pensando y Violeta rota se ven EXACTAMENTE
        IGUAL: nada. Y un 35B local tarda lo que tarda; lo que no puede ser es
        que no se note que está ahí.

        Telegram apaga el aviso a los cinco segundos, así que hay que
        repetirlo. Un hilo aparte porque el de la escucha está bloqueado
        esperando al modelo, que es justo el rato que hay que cubrir.
        """
        fin = threading.Event()

        def _avisar():
            a = ajustes()
            while not fin.is_set():
                try:
                    requests.post(f"{API}/bot{a['token']}/sendChatAction",
                                  json={"chat_id": quien, "action": "typing"},
                                  timeout=10)
                except Exception:
                    return      # sin red no hay aviso, pero la respuesta sigue
                if fin.wait(AVISO_ESCRIBIENDO):
                    return

        hilo = threading.Thread(target=_avisar, daemon=True,
                                name="telegram-escribiendo")
        hilo.start()
        try:
            yield
        finally:
            fin.set()

    # --------------------------------------------------------- la respuesta

    def responder(self, quien, texto: str) -> dict:
        a = ajustes()
        if not a.get("token") or not texto:
            return {"success": False}
        # CON FORMATO, QUE SE LEA EN EL MOVIL.
        #
        # Esto iba sin `parse_mode`, asi que a Alfa le llegaba el markdown en
        # crudo: «**INDICE.md**» con los asteriscos a la vista, los enlaces
        # arrastrando los corchetes y las tablas desarmadas en lineas sueltas.
        # El 16 de octubre de 2026 lo leyo como «creo que lo corta»: no
        # faltaba texto, es que era ilegible.
        #
        # HTML y no el Markdown de Telegram: ese se rompe con un solo `_`
        # suelto --y el modelo escribe `LEEME_PRIMERO.md` y `agent_mode.py`
        # todo el rato--, y al romperse Telegram devuelve 400 y el mensaje NO
        # LLEGA. Ver core/canales/formato.py.
        from .formato import para_telegram, partir, sin_formato
        enviados = 0
        for trozo in partir(para_telegram(texto)):
            try:
                r = requests.post(f"{API}/bot{a['token']}/sendMessage",
                                  json={"chat_id": quien, "text": trozo,
                                        "parse_mode": "HTML"},
                                  timeout=20)
                # SI LO RECHAZA, VA EN CRUDO. Un mensaje feo se lee; uno que no
                # llega, no. Puede pasar con algo que no habiamos previsto, y
                # el precio de equivocarse no puede ser el silencio.
                if getattr(r, "status_code", 200) >= 400:
                    self._error = f"telegram rechazo el formato ({r.status_code})"
                    requests.post(f"{API}/bot{a['token']}/sendMessage",
                                  json={"chat_id": quien,
                                        "text": sin_formato(trozo)},
                                  timeout=20)
                enviados += 1
            except Exception as e:
                self._error = f"al responder: {e}"[:160]
                break
        return {"success": enviados > 0, "trozos": enviados}


registrar(Telegram())

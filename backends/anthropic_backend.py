"""Hablar con la API de Anthropic, sin añadir ni una dependencia.

PEDIDO POR ALFA — 13 de octubre de 2026: poder usar Violeta con sus modelos
locales como hasta ahora, o con los de nube gratuitos, o con Sonnet 5.5 y
Opus 5.5 cuando le haga falta potencia. Tres carriles, el mismo selector.

POR QUÉ `requests` Y NO EL SDK OFICIAL
--------------------------------------
El paquete `anthropic` arrastra sus propias dependencias. Violeta tiene SEIS, y
esa cifra no es una curiosidad del README: es una de las cuatro ventajas reales
del producto --una superficie que una persona sola puede auditar entera-- en
una categoría cuyo líder lleva más de 255 avisos de seguridad publicados.
`/v1/messages` es un POST con JSON y el streaming es SSE, el mismo que ya
leemos de Ollama y de llama.cpp. El SDK aquí no compra nada que no tengamos.

LAS DOS TRAMPAS, que son invisibles leyendo el código
-----------------------------------------------------
En los modelos actuales de Anthropic (Opus 5.5, Opus 5, Sonnet 5.5, Sonnet 5,
Fable 5...) hay dos parámetros que parecen normales y **devuelven 400**:

  `temperature`     retirado. Y Violeta pasa `temperature=0.7` por TODAS
                    partes, porque es lo que esperan Ollama y llama.cpp. Si se
                    reenviara tal cual, no funcionaría ni un solo mensaje.
  `budget_tokens`   retirado. Violeta tiene un presupuesto de razonar en sus
                    ajustes; traducirlo literalmente rompería todo. Lo que
                    manda aquí es `output_config.effort`.

Por eso este backend **ignora a propósito** la temperatura que le pasen, y por
eso hay una prueba que lo vigila: `tests/test_anthropic_backend.py`.

LO QUE NO HACE, Y ES DELIBERADO
--------------------------------
No entra en el arranque por defecto ni en el orden de respaldo del chat. Alfa
lo pidió expreso --«el predeterminado al iniciar Violeta deja que siga siendo
tal cual lo estamos usando»-- y además es lo prudente: un fallo de llama.cpp
que saltara solo a un modelo de pago le cobraría sin avisar.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import requests

from core.reposo import RespetaReposo

API = "https://api.anthropic.com"

# La version del formato de la API. Va en cada peticion y no es opcional.
VERSION = "2023-06-01"

# El que se usa si nadie elige otro. UNO, y es el unico nombre de modelo
# escrito en este archivo: la lista de verdad se le pregunta a /v1/models.
# Escribir aqui un catalogo seria repetir el fallo de ui/js/app.js, donde doce
# modelos de nube a mano envejecieron hasta que siete daban 410.
POR_DEFECTO = "claude-opus-5-5"

# Cuanto puede contestar como maximo. Obligatorio en esta API --sin el, 400--
# y conviene que no sea tacaño: cortar a mitad obliga a repetir la peticion, y
# aqui cada peticion se paga.
TOPE_SALIDA = 8000

_POR_DEFECTO_RUTA = Path(__file__).parent.parent / "data" / "anthropic.json"


def _ruta() -> Path:
    base = os.environ.get("VIOLETA_DATA_DIR")
    return Path(base) / "anthropic.json" if base else _POR_DEFECTO_RUTA


def ajustes() -> dict:
    """La llave. Vive en `data/`, que no se versiona.

    Igual que el token de Telegram y por el mismo motivo: lo que entra en
    `data/` se queda en `data/`. Tambien se acepta por variable de entorno,
    que es como la tienen los demas harness de Alfa.
    """
    d = {"llave": "", "modelo": ""}
    try:
        d.update(json.loads(_ruta().read_text(encoding="utf-8")))
    except Exception:
        pass
    if not d.get("llave"):
        d["llave"] = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    return d


def guardar(nuevos: dict) -> dict:
    d = ajustes()
    for k in ("llave", "modelo"):
        if k in nuevos:
            d[k] = nuevos[k]
    p = _ruta()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
    return d


SIN_LLAVE = ("No tengo con qué entrar en Anthropic. Hay dos formas: pon una "
             "llave de API en `data/anthropic.json` como "
             "{\"llave\": \"sk-ant-...\"}, o entra con tu cuenta ejecutando "
             "`ant auth login` en una terminal. Cualquiera de las dos vale.")

# La cabecera beta que exige `/v1/messages` cuando se entra con sesion en vez
# de con llave. NO es opcional: hay endpoints que funcionan sin ella y este no.
BETA_OAUTH = "oauth-2025-04-20"

# Cuanto se guarda el token antes de volver a pedirlo. Es corto a proposito:
# el que da el CLI caduca, y `print-credentials` lo refresca si hace falta. Un
# minuto evita lanzar un proceso por cada paso de una tanda sin llegar a
# guardar nada que vaya a caducar.
_VIGENCIA_TOKEN = 60
_TOKEN: tuple[float, str] | None = None


def token_de_sesion() -> str:
    """El token de la sesion de Alfa, preguntandoselo al CLI de Anthropic.

    Alfa entra con `ant auth login` --su cuenta, sin llave que gestionar-- y el
    CLI guarda el perfil. Aqui se le pide el token con
    `ant auth print-credentials --access-token`, que ademas lo REFRESCA si esta
    a punto de caducar.

    DOS TRAMPAS, las dos escritas en la documentacion del CLI:

      * `print-credentials` SIN `--access-token` escupe el JSON entero de las
        credenciales. Meter eso en una cabecera da respuesta vacia o un error
        de protocolo.
      * El token NO se guarda en disco. Caduca, asi que guardarlo seria
        guardar algo que mañana no vale, y ademas es una credencial en un
        fichero que no hace falta que exista.

    Si no hay CLI o no hay sesion, se devuelve cadena vacia y Violeta lo dice:
    no se reintenta ni se explota.
    """
    global _TOKEN
    import time
    if _TOKEN and time.monotonic() - _TOKEN[0] < _VIGENCIA_TOKEN:
        return _TOKEN[1]
    try:
        import subprocess
        r = subprocess.run(
            ["ant", "auth", "print-credentials", "--access-token"],
            capture_output=True, text=True, timeout=20,
            # Sin consola: esto corre en cada peticion y le robaria el foco a
            # Alfa mientras escribe. Ver tests/test_sin_ventanitas_negras.py.
            creationflags=(subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0))
        tok = (r.stdout or "").strip()
        if r.returncode == 0 and tok and not tok.startswith("{"):
            _TOKEN = (time.monotonic(), tok)
            return tok
    except Exception:
        pass
    _TOKEN = None
    return ""


def olvidar_token() -> None:
    """Para las pruebas y para cuando Alfa cambie de cuenta."""
    global _TOKEN
    _TOKEN = None


def explicar_fallo(e: Exception) -> str:
    """El fallo en castellano y con la salida dentro.

    Misma regla que aplicamos a los errores de Ollama el 12 de octubre: un
    volcado en ingles con una URL dentro no le dice a Alfa que hacer.
    """
    t = str(e)
    if "401" in t:
        return ("La llave de Anthropic no vale: la API dice que no esta "
                "autorizada. Revisala en `data/anthropic.json`.")
    if "400" in t:
        return (f"Anthropic ha rechazado la peticion. Suele ser un parametro "
                f"que ese modelo ya no acepta. Detalle: {t[:200]}")
    if "404" in t:
        return ("Ese modelo no existe en tu cuenta de Anthropic. Elige otro en "
                "el selector.")
    if "429" in t:
        return ("Has llegado al limite de peticiones por minuto de Anthropic. "
                "Espera unos segundos y vuelve a intentarlo.")
    if "529" in t or "overloaded" in t.lower():
        return "Anthropic esta saturado ahora mismo. Reintentalo en un momento."
    if "Timeout" in type(e).__name__ or "timed out" in t.lower():
        return ("Me he quedado sin tiempo esperando a Anthropic. Si el modelo "
                "estaba escribiendo algo largo, vuelve a pedirselo.")
    if "Connection" in type(e).__name__:
        return "No he podido llegar a api.anthropic.com. ¿Hay internet?"
    return f"Anthropic fallo: {e}"


class AnthropicBackend(RespetaReposo):
    """Un carril mas, con el mismo contrato que Ollama y llama.cpp."""

    def __init__(self, model: str = "", timeout: int = 600):
        self.model = model or ajustes().get("modelo") or POR_DEFECTO
        self.timeout = timeout
        self.base_url = API

    # --- lo que hereda del trabajo de la nube de Ollama -------------------

    def _gasta_memoria_local(self) -> bool:
        """Nunca. Corre en los servidores de Anthropic.

        Con esto hereda gratis todo lo que se monto entre el 26 de septiembre y
        el 12 de octubre: que el reposo no lo bloquee, que el panel lo pinte
        como NUBE en vez de DORMIDA, y que no se mude a llama.cpp por falta de
        RAM. No hace falta tocar nada de eso.
        """
        return False

    @property
    def llave(self) -> str:
        return (ajustes().get("llave") or "").strip()

    def _cabeceras(self) -> dict:
        """Las de la llave o las de la sesion. NO son las mismas.

        LA LLAVE MANDA, igual que en el CLI y en los SDK de Anthropic: el
        perfil solo se consulta si no hay llave. Es la trampa numero uno de su
        documentacion --una `ANTHROPIC_API_KEY` vieja gana en silencio-- y aqui
        se respeta ese orden a proposito, para que Violeta haga lo mismo que
        todo lo demas de la maquina de Alfa y no una cosa distinta. Ademas
        ahorra lanzar un proceso en cada peticion cuando ya hay llave.
        """
        base = {"anthropic-version": VERSION, "content-type": "application/json"}
        if self.llave:
            return {**base, "x-api-key": self.llave}
        tok = token_de_sesion()
        if tok:
            # Bearer Y la cabecera beta. Pasar de llave a sesion es un cambio
            # de CABECERAS, no de credencial: sin la beta, `/v1/messages`
            # rechaza la peticion.
            return {**base, "Authorization": f"Bearer {tok}",
                    "anthropic-beta": BETA_OAUTH}
        return base

    # --- estado -----------------------------------------------------------

    @property
    def hay_credencial(self) -> bool:
        """Si hay con que entrar, por cualquiera de las dos puertas."""
        return bool(self.llave) or bool(token_de_sesion())

    def health_check(self) -> bool:
        """Sin credencial esta muerto, y se dice sin preguntarselo a nadie.

        Misma regla que teniamos para la nube de Ollama: preguntarle a una API
        que va a contestar 401 cuesta un viaje por internet cada vez que se
        abre la aplicacion, y la respuesta ya se sabe.
        """
        return self.hay_credencial

    def list_models(self) -> list:
        """Los modelos de SU cuenta, preguntandoselos a la API.

        NO una lista escrita aqui. En `ui/js/app.js` habia doce modelos de nube
        a mano y para octubre siete ya no existian: elegir uno era elegir un
        410. Un catalogo en el codigo es una foto de un dia que envejece sin
        que nadie se entere.
        """
        if not self.hay_credencial:
            return []
        try:
            r = requests.get(f"{API}/v1/models", headers=self._cabeceras(),
                             params={"limit": 100}, timeout=10)
            r.raise_for_status()
            return [m["id"] for m in (r.json().get("data") or []) if m.get("id")]
        except Exception:
            return []

    # --- hablar -----------------------------------------------------------

    def _cuerpo(self, prompt: str, system: str, stream: bool) -> dict:
        """Lo que se envia. Mira bien lo que NO lleva.

        Sin `temperature`, sin `top_p`, sin `top_k` y sin `budget_tokens`: los
        modelos actuales los devuelven con un 400. Violeta pasa temperatura en
        todas sus llamadas porque es lo que esperan los otros dos motores, asi
        que aqui se recibe y se tira a proposito. La profundidad de razonar se
        controla con `output_config.effort`, que es el parametro que la
        sustituye.
        """
        cuerpo = {
            "model": self.model,
            "max_tokens": TOPE_SALIDA,
            "messages": [{"role": "user", "content": prompt}],
            "output_config": {"effort": "medium"},
        }
        if system:
            # APARTE, no como un mensaje mas. En Ollama el system es un mensaje
            # con su rol; aqui es un campo de primer nivel, y meterlo dentro de
            # `messages` lo deja sin efecto en silencio.
            cuerpo["system"] = system
        if stream:
            cuerpo["stream"] = True
        return cuerpo

    @staticmethod
    def _texto_de(data: dict) -> str:
        """`content` es una LISTA DE BLOQUES, no una cadena.

        Y puede traer bloques de pensamiento delante del texto, que no son
        parte de la respuesta. Se cogen solo los de tipo `text`.
        """
        return "".join(b.get("text", "") for b in (data.get("content") or [])
                       if b.get("type") == "text")

    def generate(self, prompt: str, system: str = "", temperature: float = 0.7,
                 grammar: str = None) -> dict:
        # `temperature` y `grammar` se reciben porque el contrato de los otros
        # motores los lleva, y se ignoran porque esta API no los acepta.
        if self._en_reposo():
            return self._aviso_reposo()
        if not self.hay_credencial:
            return {"success": False, "error": SIN_LLAVE, "content": SIN_LLAVE,
                    "backend_used": "anthropic"}
        try:
            r = requests.post(f"{API}/v1/messages", headers=self._cabeceras(),
                              json=self._cuerpo(prompt, system, stream=False),
                              timeout=self.timeout)
            r.raise_for_status()
            data = r.json()
            return {"success": True,
                    "content": self._texto_de(data),
                    "model_used": data.get("model") or self.model,
                    "backend_used": "anthropic",
                    "total_duration_ms": 0}
        except Exception as e:
            return {"success": False, "error": explicar_fallo(e),
                    "backend_used": "anthropic"}

    def generate_stream(self, prompt: str, system: str = "",
                        temperature: float = 0.7, parar=None, cuentas=None,
                        razonando=None):
        """Lo mismo, soltando el texto segun llega.

        El SSE de Anthropic no es el de OpenAI: cada linea trae un objeto con
        su `type`, y el texto viaja en `content_block_delta` -> `delta.text`.
        Lo demas --`message_start`, `ping`, los bloques de pensamiento-- se
        ignora. Un fragmento roto se salta en vez de tumbar el stream, igual
        que en los otros dos motores.
        """
        if self._en_reposo():
            yield self._aviso_reposo()["content"]
            return
        if not self.hay_credencial:
            yield SIN_LLAVE
            return
        try:
            with requests.post(f"{API}/v1/messages", headers=self._cabeceras(),
                               json=self._cuerpo(prompt, system, stream=True),
                               stream=True, timeout=self.timeout) as r:
                r.raise_for_status()
                for linea in r.iter_lines():
                    if parar is not None and parar():
                        break
                    if not linea or not linea.startswith(b"data: "):
                        continue
                    try:
                        ev = json.loads(linea[6:].decode("utf-8", "replace"))
                    except Exception:
                        continue
                    if ev.get("type") == "content_block_delta":
                        trozo = (ev.get("delta") or {}).get("text") or ""
                        if trozo:
                            yield trozo
        except Exception as e:
            yield explicar_fallo(e)

    def __repr__(self):
        return f"AnthropicBackend(model={self.model})"

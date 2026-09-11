"""Ollama backend for Violeta - supports local and cloud."""

import json
import os

import requests
from typing import Optional


def delta_ollama(linea: bytes):
    """Texto de un fragmento de Ollama (NDJSON, un JSON por línea).

    Devuelve None si la línea no aporta nada (vacía o ilegible). Un fragmento
    roto se ignora en vez de tumbar el stream: perder una sílaba es mejor que
    perder la respuesta entera.
    """
    if not linea:
        return None
    try:
        return json.loads(linea).get("response", "")
    except Exception:
        return None


# Techo de tokens por respuesta. NO es un ajuste de calidad: es un freno.
# Medido el 2026-09-01 contra el modelo real: sin techo, una vuelta se comio
# 1500 tokens y devolvio CERO caracteres —todo se fue en un bloque de
# razonamiento que nunca cerraba— y la interfaz se quedo colgada escribiendo.
# Una respuesta normal de Violeta gasta unos 500 tokens: esto deja 3x de aire.
# Truncar una respuesta larguisima es malo; colgarse para siempre es peor.
# ACTUALIZADO el 2026-09-03: 1536 se puso cuando el chat era omnicoder-9b,
# que NO razona. Con qwen3.5:9b por defecto el techo incluye el razonamiento:
# medido, gasto 619 tokens pensando solo para decir "hola", y con un prompt de
# verdad --personalidad, memoria, habilidades-- se comia el presupuesto entero
# y devolvia la respuesta VACIA. Alfa veia el chat en blanco tras 31 segundos.
# ACTUALIZADO el 2026-09-11, y es la TERCERA vez que este numero se queda
# corto por el mismo motivo. Vale la pena escribir el patron, porque va a
# volver: el techo incluye el razonamiento, el razonamiento crece con el
# prompt, y el prompt crece cada vez que Violeta aprende a hacer algo. Hoy son
# 9.814 caracteres.
#
# Alfa lo dijo antes que los numeros: «estas demorada en respuesta hoy». Tres
# tiradas del mismo mensaje con cada techo:
#
#     4096    v1  25s  resp  551 car   eval  323  stop
#             v2 389s  resp    0 car   eval 4096  length
#             v3 399s  resp    0 car   eval 4096  length
#             -> 2 de 3 VACIAS, media 271 s
#
#     8192    v1  49s  resp 1179 car   eval  602  stop
#             v2 192s  resp 1136 car   eval 2131  stop
#             v3  56s  resp  943 car   eval  678  stop
#             -> 0 de 3 vacias, media 99 s
#
# Lo que ensena la v2 de 8192: el modelo a veces necesita 2.131 tokens antes
# de empezar a contestar. No es un bucle infinito —cerro bien y respondio— es
# que 4096 para PENSAR Y CONTESTAR se queda justo, y cuando no llega no
# devuelve media respuesta: devuelve NINGUNA.
#
# Descartado por el camino: quitar `think` no arregla nada. Medido, 395 s y
# 15.856 caracteres de razonamiento igual, solo que guardados en otro sitio.
#
# 8192 es ademas exactamente `ctx // 2` con la ventana de 16.384 que sirve hoy,
# que es el tope que `opciones()` aplica de todas formas unas lineas mas abajo.
#
# LO QUE CUESTA, dicho claro: el peor caso se dobla. Si algun dia hay un bucle
# de verdad, tardara el doble en morirse. Se acepta porque ahora ese caso es
# VISIBLE y cortable —la barra de indicadores dice en que fase esta y el boton
# de parar funciona desde el primer token— y porque 2 de cada 3 respuestas
# vacias no es un caso peor: es la aplicacion sin funcionar.
TECHO_TOKENS = 8192

# El historial se le inyecta al modelo como transcripcion literal
# "Usuario: ... / Violeta: ...". Si sigue la transcripcion en vez de parar,
# se corta ahi: ese texto nunca es suyo. Anclado a principio de linea para no
# cortar una respuesta que mencione "Violeta:" de pasada.
CORTES = ["\nUsuario:", "\nVioleta:"]


# EL AGENTE NECESITA MUCHO MAS AIRE QUE EL CHAT.
#
# El techo de 1536 lo puse para el CHAT, contra un razonamiento que no cerraba.
# Aplicaba tambien al agente, y ahi es letal: cuando el modelo escribe un
# archivo, el contenido entero viaja dentro de `args.content` del JSON. Un
# juego de serpiente son 300 lineas, unos 5.000 tokens. El JSON se cortaba a
# los 1536, el parser fallaba, y el bucle moria sin decir por que.
#
# El 2026-09-02 Alfa le pidio ese juego y la carpeta quedo vacia. No es que el
# modelo no supiera: es que no le cabia la respuesta.
#
# ACTUALIZADO el 2026-09-11 al subir el del chat. Lo pillo una prueba que ya
# existia —`test_el_agente_tiene_mas_aire_que_el_chat`— y tenia razon: los dos
# quedaron en 8192, y el agente necesita mas por definicion, porque el
# contenido entero del archivo viaja DENTRO de `args.content` del JSON.
#
# La cuenta, con lo medido ese dia: el razonamiento puede gastar 2.131 tokens
# antes de escribir nada, y un archivo mediano son 5.000. Eso son 7.131 de los
# 8.192, y encima el JSON que lo envuelve. Se queda sin margen justo cuando
# escribe algo largo, que es cuando mas duele: no da media respuesta, no da
# NINGUNA, y la carpeta queda vacia otra vez.
#
# 16.384 es ademas `ctx // 2` con los 32.768 que sirve el agente hoy.
#
# HONESTO SOBRE DE DONDE SALE ESTE NUMERO: el del chat esta medido con seis
# tiradas. Este no. Sale de la restriccion (tiene que ser mayor que el del
# chat), de la cuenta de arriba y de la ventana. Si algun dia el agente se
# queda corto escribiendo, empezar por medir aqui.
TECHO_AGENTE = 16384

# CUANTO SE ESPERA SALE DEL TECHO, NO DE UN NUMERO SUELTO.
#
# La llamada del agente esperaba 120 segundos, puestos cuando el techo eran
# 1536 tokens. Con 8192, un modelo lento tarda mucho mas que eso solo en
# generar, y la peticion moria justo cuando estaba escribiendo lo importante.
# A 15 tokens/s --lo que da un modelo modesto en una maquina normal-- 8192
# tokens son 546 segundos. 900 deja margen sin dejar a Alfa esperando para
# siempre si algo se cuelga de verdad.
# Y SE CALCULA, no se escribe a mano. El comentario de arriba ya decia «cuanto
# se espera sale del techo», y aun asi eran dos numeros sueltos que habia que
# acordarse de mover: al subir el techo del chat a 8192 el 11 de septiembre,
# ESPERA_CHAT seguia en 120 segundos. O sea que la peticion habria muerto por
# timeout a los 120 justo en los casos que el techo nuevo venia a salvar
# —medido ese dia: respuestas buenas de 192 y 389 segundos—. El arreglo habria
# cambiado un fallo por otro.
TOK_S_LENTO = 15      # lo que da un modelo modesto en una maquina normal
MARGEN = 1.6          # para la carga del modelo y la lectura del prompt

def _espera(techo: int) -> int:
    return int(techo / TOK_S_LENTO * MARGEN)

ESPERA_AGENTE = _espera(TECHO_AGENTE)   # 873
ESPERA_CHAT = _espera(TECHO_TOKENS)     # 873, ahora que el techo es el mismo


def opciones(temperature: float, agente: bool = False,
             modelo: str = "") -> dict:
    """Las opciones de generacion, con freno, en un solo sitio.

    LA VENTANA SE PIDE. NO SE DA POR SUPUESTA.
    Sin `num_ctx`, Ollama sirve 4.096 tokens aunque el modelo declare 262.144,
    y lo que sobra lo tira POR EL PRINCIPIO —o sea, el system— sin decir nada.
    Medido el 2026-09-05: de un prompt de 9.921 tokens evaluo 2.050. Ver
    core/ficha.py, que es quien sabe cuanto cabe en esta maquina.
    """
    from core.ficha import ventana
    ctx = ventana(modelo, agente=agente) if modelo else None
    o = {"temperature": temperature,
         "num_predict": TECHO_AGENTE if agente else TECHO_TOKENS,
         "stop": CORTES}
    if ctx:
        o["num_ctx"] = ctx
        # Pedir mas tokens de salida de los que caben en la ventana no es
        # ambicioso, es imposible: el techo lo marca la ventana menos el
        # prompt. Se recorta aqui para que el numero que se manda sea real.
        o["num_predict"] = min(o["num_predict"], max(512, ctx // 2))
    return o


# Dejar que Ollama SEPARE el razonamiento en su propio campo.
#
# Esto se decidio dos veces el 2026-09-01, y la primera fue mal. Apagarlo daba
# mejores numeros sueltos (7/7 y 1.9s frente a 6/7 y 25s), asi que se apago.
# Pero apagarlo no le quita al modelo la costumbre de razonar: solo le quita
# las etiquetas. El razonamiento sale entonces como texto normal, en ingles
# —"Thinking Process:", "The user is asking..."— en mitad del chat de Alfa.
#
# Y lo peor no era verlo: era que se GUARDABA en la sesion, y la sesion se le
# reinyecta al modelo como ejemplo de como habla. Cada fuga enseñaba a filtrar
# mas. Con el prompt corregido y todo, el modelo leia la regla "no reasoning"
# y razonaba igual, porque el historial pesaba mas que la regla.
#
# Encendido, el modelo usa sus etiquetas, Ollama se queda el razonamiento
# aparte y a `response` solo llega la respuesta. La fuga pasa de improbable a
# imposible, que es la unica diferencia que cuenta.
#
# Lo que hacia peligroso pensar —quedarse dando vueltas para siempre— ya no
# depende de esto: hay techo de tokens, guardia de bucle y reintento si vuelve
# vacia. Esas tres cosas no existian por la mañana.
PENSAR = True

# Modelos que han rechazado "think". Los no razonantes (qwen3-coder, por
# ejemplo) devuelven 400, y ahi no hay nada que separar: no razonan. Se apunta
# el primero que falla y no se les vuelve a preguntar.
_SIN_PENSAR = set()


# Cuanto se queda el modelo cargado sin usarse. Ollama descarga a los 5 minutos
# por defecto, y volver a cargar 18 GB con reparto a CPU cuesta 27 segundos:
# medido el 2026-09-01, frente a 1,2s con el modelo ya caliente. Veinte minutos
# cubren una sesion de trabajo sin que Alfa pague esa espera cada rato.
# Si hace falta memoria para otra cosa, Ollama lo descarga igual.
MANTENER_CARGADO = "20m"


def _cuerpo(modelo: str, prompt: str, system: str, temperature: float,
            stream: bool, agente: bool = False) -> dict:
    cuerpo = {"model": modelo, "prompt": prompt, "system": system,
              "stream": stream, "keep_alive": MANTENER_CARGADO,
              "options": opciones(temperature, agente, modelo)}
    if PENSAR and modelo not in _SIN_PENSAR:
        cuerpo["think"] = True
    return cuerpo


def _rechaza_pensar(resp) -> bool:
    try:
        return resp.status_code == 400 and "think" in (resp.text or "").lower()
    except Exception:
        return False


def explicar_fallo(e: Exception, modelo: str) -> str:
    """Traducir el fallo a algo que le sirva a Alfa.

    El 2026-09-02 le salió en mitad de una conversación:

        [error de conexión con Ollama: HTTPConnectionPool(host='localhost',
        port=11434): Read timed out. (read timeout=300)]

    Y no era un error de conexión: era que había otra petición ocupando el
    modelo —una prueba del agente, en aquel caso— y la suya esperó cinco
    minutos su turno. Con 8 GB de VRAM y un modelo de 30B, las peticiones
    van de una en una: la segunda espera a que acabe la primera.

    Un volcado de la librería HTTP no le dice ninguna de las dos cosas.
    """
    nombre = type(e).__name__
    if "Timeout" in nombre or "timed out" in str(e).lower():
        return (f"Me quedé sin tiempo esperando a {modelo}. Suele ser una de "
                f"dos: hay otra petición ocupando el modelo y esta esperaba "
                f"turno —van de una en una—, o el modelo se estaba cargando "
                f"en memoria por primera vez. Vuelve a intentarlo.")
    if "Connection" in nombre:
        return ("No encuentro a Ollama en localhost:11434. Comprueba que está "
                "arrancado: `ollama serve`.")
    if "404" in str(e):
        return (f"Ollama no tiene el modelo '{modelo}'. Mira cuáles hay con "
                f"`ollama list`.")
    return f"Ollama falló: {e}"


from core.reposo import RespetaReposo


class OllamaBackend(RespetaReposo):
    def __init__(
        self,
        model: str = "qwen3.5:latest",
        base_url: str = "http://127.0.0.1:11434",
        cloud: bool = False,
    ):
        self.model = model
        self.cloud = cloud
        # La nube de Ollama necesita llave. Si no la hay, este backend no
        # existe: se dice y no se pregunta. Ver health_check.
        self.api_key = os.environ.get("OLLAMA_API_KEY", "").strip()
        if cloud:
            self.base_url = "https://api.ollama.com"
        else:
            self.base_url = base_url.rstrip("/")

    def generate_stream(self, prompt: str, system: str = "", temperature: float = 0.7,
                        parar=None, cuentas=None):
        """Va soltando el texto según el modelo lo genera.

        Es un generador: quien lo consume decide a qué ritmo lo enseña. El
        modelo escupe a tirones; que se vea como alguien escribiendo es cosa
        de la UI, no de aquí.

        `parar` es una función sin argumentos que devuelve True cuando Alfa ha
        pulsado el botón de parada.

        `cuentas` es una función que se llama UNA vez, al final, con los
        tokens que dice el motor: los de verdad, no los estimados a cuatro
        caracteres. Viene en la línea que trae `done: true`, la misma que hoy
        se tiraba porque su campo `response` está vacío. Un callback y no un
        atributo del backend a propósito: el chat y el agente pueden estar
        generando a la vez sobre la misma instancia, y un atributo compartido
        le daría a uno las cuentas del otro.

        POR QUÉ HACE FALTA UN VIGILANTE Y NO BASTA CON MIRAR LA BANDERA.
        Mirarla entre trozo y trozo parece suficiente y no lo es: con
        omnicoder-9b el primer token tarda unos cincuenta segundos, y durante
        esa espera este hilo está bloqueado dentro de `iter_lines()` sin mirar
        nada. O sea que el stop no funcionaba justo en el momento para el que
        Alfa lo pidió: recién enviado, cuando se da cuenta de que se le olvidó
        algo. Probado, y tardaba más de 25 segundos en no pasar nada.

        Cerrar la respuesta desde otro hilo desbloquea la lectura al momento.
        Es la única forma sin cambiar `requests` por otra librería, y cambiar
        de librería costaría una dependencia nueva.
        """
        if self._en_reposo():
            from core.reposo import AVISO
            yield AVISO
            return
        url = f"{self.base_url}/api/generate"
        resp = None
        vigilante = None
        try:
            cuerpo = _cuerpo(self.model, prompt, system, temperature, stream=True)
            resp = requests.post(url, json=cuerpo, timeout=300, stream=True)
            # Un parametro que este modelo no entiende no puede dejar mudo el
            # chat: se apunta y se repite la peticion sin el.
            if _rechaza_pensar(resp):
                _SIN_PENSAR.add(self.model)
                cuerpo.pop("think", None)
                resp = requests.post(url, json=cuerpo, timeout=300, stream=True)
            resp.raise_for_status()

            if parar is not None:
                import threading as _th

                fin = _th.Event()

                def _vigilar():
                    # Cada 200 ms: rápido de notar, y despreciable al lado de
                    # los segundos que tarda un token.
                    while not fin.wait(0.2):
                        try:
                            if parar():
                                # `resp.close()` NO despierta a un hilo
                                # bloqueado en `recv()`: medido, la lectura
                                # seguia viva a los 90 segundos. Hay que
                                # cortarle el socket. Ver core/cortar.py.
                                from core.cortar import cortar as _cortar
                                _cortar(resp)
                                return
                        except Exception:
                            return

                vigilante = (_th.Thread(target=_vigilar, daemon=True), fin)
                vigilante[0].start()

            for linea in resp.iter_lines():
                if parar is not None and parar():
                    break
                trozo = delta_ollama(linea)
                if trozo:
                    yield trozo
                # La ultima linea trae `done: true` y con ella los contadores.
                # Nunca puede tumbar la generacion: el texto ya esta entregado
                # y unas cuentas que fallan no valen una respuesta perdida.
                if cuentas is not None and linea:
                    try:
                        d = json.loads(linea)
                        if d.get("done"):
                            from core.cuentas import de_ollama
                            cuentas(de_ollama(d))
                    except Exception:
                        pass
        except Exception as e:
            # Si el vigilante cerró la respuesta, la excepción es ESPERADA y no
            # se le enseña a Alfa como un fallo: él acaba de pedir que pare.
            if parar is not None:
                try:
                    if parar():
                        return
                except Exception:
                    pass
            yield chr(10) + chr(10) + explicar_fallo(e, self.model)
        finally:
            if vigilante is not None:
                vigilante[1].set()
            if resp is not None:
                try:
                    resp.close()
                except Exception:
                    pass

    def generate(
        self, prompt: str, system: str = "", temperature: float = 0.7,
        grammar: str = None,
    ) -> dict:
        if self._en_reposo():
            return self._aviso_reposo()
        url = f"{self.base_url}/api/generate"
        # El agente pide temperatura baja (0.4) y pasa por aqui con `grammar`
        # declarado; el chat va a 0.7 sin gramatica. Es la señal que ya existe
        # para distinguirlos sin cambiar el contrato de todos los backends.
        es_agente = temperature <= 0.5
        payload = _cuerpo(self.model, prompt, system, temperature,
                          stream=False, agente=es_agente)
        espera = ESPERA_AGENTE if es_agente else ESPERA_CHAT

        try:
            resp = requests.post(url, json=payload, timeout=espera)
            if _rechaza_pensar(resp):
                _SIN_PENSAR.add(self.model)
                payload.pop("think", None)
                resp = requests.post(url, json=payload, timeout=espera)
            resp.raise_for_status()
            data = resp.json()
            content = data.get("response", "")

            # VACIA: reintentar SIN las secuencias de parada.
            #
            # El 2026-09-03 el chat devolvia respuestas en blanco tras 31
            # segundos, y era un bucle que se alimentaba solo. El historial se
            # le inyecta al modelo como transcripcion "Usuario: ... /
            # Violeta: ...". Una respuesta vacia se guardaba en la sesion, asi
            # que el modelo leia "Violeta: \nUsuario: ..." y aprendia que
            # despues de su nombre no va nada. Entonces emitia `\nVioleta:` de
            # entrada --que es una parada-- y devolvia vacio. Otra vacia mas al
            # historial, y a la siguiente peor.
            #
            # Las paradas protegen de que el modelo siga la transcripcion
            # inventandose el turno de Alfa, asi que no se quitan: se quitan
            # SOLO en el reintento, cuando ya sabemos que con ellas no dijo
            # nada. Medido: sin paradas, la misma peticion contesta bien.
            if not (content or "").strip():
                sin_paradas = dict(payload)
                sin_paradas["options"] = {**payload.get("options", {}), "stop": []}
                try:
                    r2 = requests.post(url, json=sin_paradas, timeout=espera)
                    r2.raise_for_status()
                    content = r2.json().get("response", "") or content
                except Exception:
                    pass

            if isinstance(content, str):
                content = content.encode('utf-8', errors='ignore').decode('utf-8')
            return {
                "success": True,
                "content": content,
                "model_used": self.model,
                "backend_used": f"ollama_cloud" if self.cloud else "ollama_local",
                "total_duration_ms": data.get("total_duration", 0) // 1_000_000,
            }
        except requests.exceptions.ConnectionError:
            return {
                "success": False,
                "error": f"No se pudo conectar a Ollama en {self.base_url}",
                "backend_used": f"ollama_cloud" if self.cloud else "ollama_local",
            }
        except requests.exceptions.Timeout:
            return {
                "success": False,
                "error": "Timeout: Ollama tardó más de 120 segundos",
                "backend_used": f"ollama_cloud" if self.cloud else "ollama_local",
            }
        except Exception as e:
            return {
                "success": False,
                "error": explicar_fallo(e, self.model),
                "backend_used": f"ollama_cloud" if self.cloud else "ollama_local",
            }

    def _cabeceras(self) -> dict:
        return {"Authorization": f"Bearer {self.api_key}"} if self.api_key else {}

    def health_check(self) -> bool:
        """Mira el PUERTO antes de hablar HTTP.

        Preguntarle a un servidor apagado con requests cuesta segundos, y esto
        se pregunta al abrir la aplicacion para cada backend. Ver core/red.py.
        """
        from core.red import de_url
        if self.cloud and not self.api_key:
            # Sin llave, api.ollama.com contesta 401. La respuesta es la misma
            # —no esta disponible— y preguntarselo cuesta un viaje por internet
            # cada vez que se abre la aplicacion.
            return False
        if not de_url(self.base_url):
            return False
        try:
            return requests.get(f"{self.base_url}/api/tags",
                                headers=self._cabeceras(), timeout=3).status_code == 200
        except Exception:
            return False

    def list_models(self) -> list:
        from core.red import de_url
        if self.cloud and not self.api_key:
            return []
        if not de_url(self.base_url):
            return []
        try:
            resp = requests.get(f"{self.base_url}/api/tags",
                                headers=self._cabeceras(), timeout=3)
            if resp.status_code == 200:
                data = resp.json()
                return [m["name"] for m in data.get("models", [])]
        except Exception:
            pass
        return []

    def __repr__(self):
        mode = "cloud" if self.cloud else "local"
        return f"OllamaBackend(model={self.model}, mode={mode})"

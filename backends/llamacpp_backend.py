import json

import requests


def delta_openai(linea: bytes):
    """Texto de un fragmento SSE al estilo OpenAI ('data: {...}').

    Devuelve None cuando la línea no es un fragmento de contenido: keep-alives,
    líneas vacías, el [DONE] final, o JSON ilegible. Un fragmento roto se
    ignora en vez de tumbar el stream.
    """
    if not linea:
        return None
    texto = linea.decode("utf-8", "replace").strip() if isinstance(linea, bytes) else linea.strip()
    if not texto.startswith("data: "):
        return None
    cuerpo = texto[6:].strip()
    if cuerpo == "[DONE]":
        return None
    try:
        import json as _json
        opciones = _json.loads(cuerpo).get("choices") or [{}]
        return opciones[0].get("delta", {}).get("content", "") or ""
    except Exception:
        return None


def delta_razonamiento_openai(linea: bytes):
    """Lo que el modelo está PENSANDO, que viaja en `reasoning_content`.

    Mismo agujero que tenía Ollama y arreglado el mismo día, 15 de septiembre
    de 2026: `delta_openai` sólo mira `delta.content`, así que **todo el
    razonamiento se tiraba sin contarlo**. Durante los minutos que el modelo
    pasa pensando, el stream no soltaba nada.

    Y aquí duele más, porque el modelo que Alfa acaba de poner de defecto
    —Qwen3.6-35B-A3B— razona muchísimo. Medido en su máquina:

        «Di solo: hola»                 1.141 caracteres de razonamiento
                                        para una respuesta de CUATRO
        «cuatro líneas sobre el mar»    2.921 de razonamiento y la respuesta
                                        VACÍA: 800 tokens no llegaron

    Sin esto, la primera impresión de un modelo bueno es «va lento y a veces no
    dice nada», y no es culpa del modelo.
    """
    if not linea:
        return None
    texto = (linea.decode("utf-8", "replace").strip()
             if isinstance(linea, bytes) else linea.strip())
    if not texto.startswith("data: "):
        return None
    cuerpo = texto[6:].strip()
    if cuerpo == "[DONE]":
        return None
    try:
        import json as _json
        d = (_json.loads(cuerpo).get("choices") or [{}])[0].get("delta", {})
        # `reasoning_content` es el nombre que usa llama.cpp con --jinja;
        # algunos builds lo llaman `reasoning`. Se miran los dos.
        return d.get("reasoning_content") or d.get("reasoning") or ""
    except Exception:
        return None


def generate_openai_tools(agent_tools: list) -> list:
    """Genera tools en formato OpenAI a partir de AGENT_TOOLS.

    Convierte la definicion interna de Violeta al formato OpenAI function calling.
    """
    openai_tools = []
    for tool in agent_tools:
        openai_tool = {
            "type": "function",
            "function": {
                "name": tool["name"],
                "description": tool["description"],
                "parameters": {
                    "type": "object",
                    "properties": {},
                    "required": [],
                },
            },
        }
        # Convertir args a propiedades OpenAI
        for arg_name, arg_desc in tool.get("args", {}).items():
            openai_tool["function"]["parameters"]["properties"][arg_name] = {
                "type": "string",
                "description": str(arg_desc),
            }
            # Marcar como requerido si no dice "opcional"
            if "opcional" not in str(arg_desc).lower():
                openai_tool["function"]["parameters"]["required"].append(arg_name)

        openai_tools.append(openai_tool)
    return openai_tools


from core.reposo import RespetaReposo


# EL TIEMPO DE ESPERA SALE DEL TECHO DE TOKENS, NO AL REVES.
#
# Estaba en 180s, un numero puesto cuando el techo eran 2048 tokens. Al subir
# el techo a 8192 --para que quepa un archivo de verdad-- la cuenta cambio:
# 8192 tokens a los 26 tok/s que da Qwen3.6 en esta maquina son 315 segundos
# solo de generacion, mas el prompt. Con 180s la peticion moria SIEMPRE justo
# cuando el modelo estaba escribiendo lo importante.
#
# El 2026-09-02, con el techo ya subido, el juego de serpiente de Alfa fallo
# por esto: "Timeout: llama.cpp no respondio en 180s". 900 deja margen para
# el techo entero a la mitad de esa velocidad.
ESPERA_LARGA = 900

# CUÁNTO SE LE DEJA PENSAR ANTES DE PEDIRLE QUE CONTESTE YA.
#
# El mismo techo que en `backends/ollama_backend.py`, y aquí hacía más falta
# todavía. Medido el 15 de septiembre de 2026, nada más poner Qwen3.6-35B-A3B
# de defecto por llama.cpp:
#
#     «Di solo: hola»              1.141 caracteres de razonamiento para una
#                                  respuesta de CUATRO
#     «cuatro líneas sobre el mar» 2.921 de razonamiento y la respuesta VACÍA:
#                                  los 800 tokens no llegaron a la respuesta
#
# Un modelo bueno dando esa primera impresión —«va lento y a veces no dice
# nada»— no es culpa del modelo: es que el presupuesto es UNO solo para pensar
# y para responder, y aquí nadie lo separaba.
#
# NO corta una respuesta a medias: si ya empezó a responder, esto no se aplica.
TECHO_RAZONAR = 1500


def explicar_fallo_llamacpp(e: Exception) -> str:
    """El fallo de llama.cpp en castellano, con los numeros que trae dentro.

    EL CASO — 14 de octubre de 2026. Alfa bajo el contexto a «medio» y el chat
    Y el modo agente dejaron de funcionar los dos, con esto en pantalla:

        Error en llama.cpp: HTTPError: 400 Client Error: Bad Request for url:
        http://127.0.0.1:8080/v1/chat/completions

    Ni una palabra de lo que pasaba, y estuvimos buscando el fallo en el codigo
    de ese dia. Lo que llama.cpp devolvia EN EL CUERPO del 400, y que nadie
    leia, era exactamente esto:

        request (12545 tokens) exceeds the available context size (8192
        tokens), try increasing it

    Los dos numeros que hacen falta para arreglarlo, tirados a la basura.

    Misma regla que los errores de Ollama del 12 de octubre: un volcado en
    ingles con una URL dentro no dice que hacer. Y lo que no se entienda se
    sigue enseñando entero: tragarselo seria peor.
    """
    texto = str(e)
    cuerpo = ""
    try:
        cuerpo = getattr(e, "response").text or ""
    except Exception:
        pass

    if "exceed_context_size" in cuerpo or "exceeds the available context" in cuerpo:
        import re as _re
        hacen = _re.search(r"request \((\d+) tokens\)", cuerpo)
        hay = _re.search(r"context size \((\d+) tokens\)", cuerpo)
        if hacen and hay:
            # Con puntos de millar: son numeros para mirar, no para parsear.
            n1 = f"{int(hacen.group(1)):,}".replace(",", ".")
            n2 = f"{int(hay.group(1)):,}".replace(",", ".")
            return (f"No cabe en el contexto: hacen falta {n1} tokens y la "
                    f"ventana esta en {n2}. Subela en el Laboratorio, en los "
                    f"niveles de contexto del modelo, y vuelve a intentarlo. "
                    f"El modo agente gasta mas que el chat porque lleva la "
                    f"lista de herramientas dentro.")
        return ("No cabe en el contexto. Sube la ventana del modelo en el "
                "Laboratorio y vuelve a intentarlo.")

    if cuerpo:
        # No se entiende, pero el cuerpo dice mas que la URL: se enseña ESO.
        import json as _json
        try:
            msg = (_json.loads(cuerpo).get("error") or {}).get("message")
            if msg:
                return f"llama.cpp lo rechazo: {msg}"
        except Exception:
            pass
    return f"Error en llama.cpp: {type(e).__name__}: {e}"


class LlamacppBackend(RespetaReposo):
    """Backend para llama.cpp server con /v1/chat/completions (OpenAI-compatible).

    Si el servidor no expone /v1/chat/completions, hace fallback a /completion.
    Soporta function calling nativo via el parametro tools de OpenAI.
    """

    # 127.0.0.1 Y NUNCA "localhost". Medido el 2026-09-06 en esta maquina:
    #
    #     GET http://localhost:8080/v1/models    2.014 ms
    #     GET http://127.0.0.1:8080/v1/models        2 ms
    #
    # Mil veces mas caro, en cada peticion. Windows resuelve "localhost" a ::1
    # primero, el servidor solo escucha en IPv4, y el intento fallido agota su
    # plazo antes de reintentar. Un turno de chat hacia cuatro peticiones a
    # servidores locales: ocho segundos regalados.
    #
    # Esto ya estaba aprendido y escrito en core/red.py y unas lineas mas abajo
    # en este mismo archivo, y aun asi las URLs decian localhost. Por eso hay una
    # prueba que lo vigila: tests/test_localhost.py
    def __init__(self, model_path: str = "", base_url: str = "http://127.0.0.1:8080",
                 timeout: int = 900):
        self.model_path = model_path
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._supports_chat = None  # se detecta en el primer generate

    # `model` y `model_path` son LO MISMO, y tienen que serlo.
    #
    # `ModelRouter.select()` hace `backend.model = modelo` si el backend tiene
    # ese atributo. Este no lo tenia: guardaba `model_path`. O sea que elegir
    # un modelo de llama.cpp NO HACIA NADA y todas las peticiones salian con
    # "model": "local".
    #
    # Con el servidor clasico daba igual —solo servia un modelo y el nombre le
    # sobraba— pero en modo router el nombre es lo unico que le dice cual
    # cargar. Sin esto, elegir Ornith en el selector cargaba lo que le
    # apeteciera al servidor.

    @property
    def model(self) -> str:
        return self.model_path

    @model.setter
    def model(self, valor: str) -> None:
        self.model_path = valor or ""

    def _supports_chat_endpoint(self) -> bool:
        if self._supports_chat is not None:
            return self._supports_chat
        try:
            resp = requests.get(f"{self.base_url}/v1/models", timeout=5)
            if resp.status_code == 200:
                self._supports_chat = True
        except Exception:
            # NO se cachea el fallo. Un motor apagado no es un motor que no
            # sepa hablar OpenAI: si se guardara aquí un `False`, arrancarlo
            # después no serviría de nada y Violeta seguiría creyendo que este
            # llama.cpp no tiene `/v1/chat/completions` hasta reiniciarla.
            pass
        return bool(self._supports_chat)

    def _asegurar_motor(self) -> dict:
        """Que llama-server esté encendido antes de hablarle.

        Va AQUÍ, en el backend, y no en cada endpoint, por la misma razón que
        el candado del reposo vive en un mixin: los guardias repartidos por
        endpoints se olvidan. Ya pasó dos veces con el reposo. Aquí lo heredan
        el chat, el modo agente, Telegram y lo que venga después.

        Si el motor no arranca, el error que sale es en castellano y dice qué
        hacer. Un `WinError 10061` no le dice a nadie que se le apagó un
        proceso.
        """
        try:
            from core.exclusivo import asegurar
            r = asegurar("llamacpp")
        except Exception as e:                       # pragma: no cover
            return {"success": False,
                    "error": f"\n[no pude comprobar si llama.cpp está en marcha: {e}]"}
        if r.get("success"):
            return r
        return {"success": False,
                "error": "\n[llama.cpp no está en marcha y no he podido arrancarlo. "
                         + str(r.get("error", "")).strip()
                         + " Puedes encenderlo desde el panel de Motores.]"}

    @staticmethod
    def _contar(linea, cuentas) -> None:
        """Si esta línea del stream trae `usage` o `timings`, entregarlos.

        llama.cpp los manda en un chunk final sin `choices`, y sólo si se
        pidió `stream_options.include_usage`. Nunca levanta: una línea rara
        no puede tumbar la respuesta que va saliendo.
        """
        try:
            t = linea.decode("utf-8", "replace") if isinstance(linea, bytes) else str(linea)
            if t.startswith("data: "):
                t = t[6:]
            t = t.strip()
            if not t or t == "[DONE]":
                return
            d = json.loads(t)
            if d.get("usage") or d.get("timings"):
                from core.cuentas import de_llamacpp
                cuentas(de_llamacpp(d))
        except Exception:
            pass

    def _contesta_ya(self, cuerpo: dict, parar, cuentas, gastados: int):
        """Se pasó pensando: se le vuelve a preguntar sin dejarle pensar.

        Esto es lo que convierte el corte en algo útil. Cortar y ya sería
        cambiar una espera larga por un silencio, que para Alfa es peor: al
        menos esperando pasaba algo.

        `enable_thinking: false` es como se le dice a un modelo Qwen por la API
        de llama.cpp con `--jinja`. Y se manda ADEMÁS `/no_think` en el
        mensaje, que es la vía que entienden los propios pesos de Qwen: si el
        build no soporta la primera, la segunda sigue funcionando. Costar dos
        líneas y cubrir dos caminos vale más que elegir bien uno.

        UNA vez y sin recursión: dos reintentos encadenados multiplican la
        espera que veníamos a quitar.
        """
        segundo = dict(cuerpo)
        segundo["stream"] = True
        segundo["max_tokens"] = 1024
        segundo["chat_template_kwargs"] = {"enable_thinking": False}
        mensajes = [dict(m) for m in segundo.get("messages", [])]
        if mensajes:
            mensajes[-1]["content"] = str(mensajes[-1].get("content", "")) + " /no_think"
        segundo["messages"] = mensajes
        # LAS CUENTAS TAMBIÉN AQUÍ. 16 de septiembre de 2026: este reintento
        # recibía `cuentas` y no lo llamaba nunca. Como por aquí pasa CADA
        # turno que toca el techo de razonamiento, el velocímetro se apagaba y
        # el ensayo de campo grababa ceros justo en las filas que importan:
        # 6 de 7 sin velocidad. El primer intento sí las pedía… del
        # razonamiento cortado, que nunca llega al `usage` final porque le
        # cerramos el socket nosotros.
        if cuentas is not None:
            segundo["stream_options"] = {"include_usage": True}

        resp = None
        try:
            # EL PLAZO ES EL DEL BACKEND, no uno escrito aqui. Por aqui pasa
            # cada turno que toca el techo de razonar: justo los mas largos.
            resp = requests.post(f"{self.base_url}/v1/chat/completions",
                                 json=segundo, timeout=self.timeout, stream=True)
            resp.raise_for_status()
            algo = False
            for linea in resp.iter_lines():
                if parar is not None and parar():
                    break
                trozo = delta_openai(linea)
                if trozo:
                    algo = True
                    yield trozo
                if cuentas is not None:
                    self._contar(linea, cuentas)
            if not algo:
                yield ("Me quedé dándole vueltas y no terminaba. Te lo digo en "
                       "corto: vuelve a preguntármelo, o pídemelo más concreto.")
        except Exception:
            yield ("Me quedé dándole vueltas y no terminaba. Vuelve a "
                   "preguntármelo, o pídemelo más concreto.")
        finally:
            if resp is not None:
                try:
                    resp.close()
                except Exception:
                    pass

    def generate_stream(self, prompt: str, system: str = "", temperature: float = 0.7,
                        parar=None, cuentas=None, razonando=None):
        """Va soltando el texto según el modelo lo genera (SSE estilo OpenAI).

        `parar` es el botón de STOP, igual que en el backend de Ollama. El
        vigilante hace falta por el mismo motivo: mirar la bandera entre trozo
        y trozo no sirve mientras el hilo está bloqueado esperando el primer
        token, y con un 35B esa espera es de varios segundos.

        Y hay una razón de más aquí: cuando el router de llama.cpp tiene que
        CAMBIAR de modelo, suelta el que tenía y carga el nuevo. Eso es un
        minuto largo en el que no llega ni un byte, y es justo cuando a Alfa
        le entran ganas de parar.
        """
        if self._en_reposo():
            from core.reposo import AVISO
            yield AVISO
            return
        listo = self._asegurar_motor()
        if not listo.get("success"):
            yield listo["error"]
            return
        mensajes = ([{"role": "system", "content": system}] if system else []) + \
                   [{"role": "user", "content": prompt}]
        resp = None
        vigilante = None
        # Lista y no bool: se escribe dentro del `try` y se lee en el `except`,
        # y cortar el socket a propósito puede levantar la excepción antes de
        # que el `break` llegue a ejecutarse. Si el `except` no sabe que el
        # corte fue nuestro, le enseña a Alfa un error de red que no existe.
        corte_nuestro = [False]
        try:
            cuerpo = {"model": self.model_path or "local", "messages": mensajes,
                      "temperature": temperature, "stream": True}
            # HAY QUE PEDIRLAS. llama.cpp no manda los contadores en un stream
            # salvo que se le diga, y sin esto el stream termina sin un solo
            # campo de conteo: parece que el motor no los tiene. Medido hoy
            # contra el router de esta maquina, con y sin la opcion.
            if cuentas is not None:
                cuerpo["stream_options"] = {"include_usage": True}
            # EL PLAZO CUENTA EL SILENCIO, NO LA RESPUESTA.
            #
            # `requests` lo mide como tiempo sin recibir UN SOLO BYTE, y
            # mientras llama.cpp lee el prompt no manda nada. Asi que esto no
            # limita lo que tarda Violeta en contestar: limita lo que tarda en
            # EMPEZAR.
            #
            # Aqui habia un 300 escrito a mano, con `self.timeout = 900` a
            # cuatro lineas de distancia. El 16 de octubre de 2026, el primer
            # mensaje largo que Alfa mando por Telegram: leer sus 5.684 tokens
            # de prompt tardo ~295 segundos. Por cinco. El modelo TERMINO la
            # respuesta --el contexto llego a 7.710 tokens, medido-- y se tiro
            # a la basura porque ya no habia nadie escuchando el socket.
            resp = requests.post(
                f"{self.base_url}/v1/chat/completions",
                json=cuerpo, timeout=self.timeout, stream=True,
            )
            resp.raise_for_status()

            if parar is not None:
                import threading as _th

                fin = _th.Event()

                def _vigilar():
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

            # `razonando` puede venir como True —usa el techo de siempre— o
            # como un numero, que ES el techo. Asi el chat pide uno corto y el
            # agente el largo sin añadir otro parametro a una firma que ya
            # tiene cinco.
            # Sin numero, el techo del AGENTE sale de core/ajustes.py, donde el
            # usuario lo cambia (17 de septiembre de 2026). TECHO_RAZONAR se
            # queda como el valor de emergencia si los ajustes no cargan.
            if isinstance(razonando, int) and not isinstance(razonando, bool):
                _techo = razonando
            else:
                try:
                    from core.ajustes import techo as _techo_ajustado
                    _techo = _techo_ajustado("techo_agente")
                except Exception:
                    _techo = TECHO_RAZONAR
            n_razon, respondio = 0, False
            for linea in resp.iter_lines():
                if parar is not None and parar():
                    break

                # Lo que piensa: no se enseña en el chat, pero se CUENTA y se
                # avisa. Es lo único que se ve durante los minutos que pasa
                # pensando; sin esto la barra se queda quieta y es
                # indistinguible de estar colgada. Ver TECHO_RAZONAR.
                piensa = delta_razonamiento_openai(linea)
                if piensa:
                    n_razon += 1
                    if razonando and n_razon % 20 == 0:
                        yield {"razonando": n_razon}
                    # EL TECHO DEPENDE DE PARA QUE SE PIDA, y eso es lo que
                    # cambia el 16 de septiembre. `razonando` ya no es solo
                    # «avisame»: si viene un numero, ES el techo.
                    #
                    # Medido el 15: el tiempo hasta la primera palabra sigue al
                    # numero de tokens razonados en las SEIS filas de la tabla.
                    # Mil quinientos para escribir cuatro lineas sobre el mar
                    # son 53 segundos. El chat es conversacion y no los
                    # necesita; el agente resolviendo una tarea, puede que si.
                    if n_razon > _techo and not respondio:
                        corte_nuestro[0] = True
                        from core.cortar import cortar as _cortar
                        _cortar(resp)
                        break

                trozo = delta_openai(linea)
                if trozo:
                    respondio = True
                    yield trozo
                # El trozo con `usage` llega al final y no trae texto, asi que
                # `delta_openai` lo descarta. Unas cuentas que fallan no valen
                # una respuesta perdida: por eso el try de al lado.
                if cuentas is not None and linea:
                    try:
                        t = linea.decode("utf-8", "replace") if isinstance(linea, bytes) else str(linea)
                        if t.startswith("data: "):
                            t = t[6:]
                        if t.strip() and t.strip() != "[DONE]":
                            d = json.loads(t)
                            if d.get("usage") or d.get("timings"):
                                from core.cuentas import de_llamacpp
                                cuentas(de_llamacpp(d))
                    except Exception:
                        pass
            if corte_nuestro[0]:
                yield from self._contesta_ya(cuerpo, parar, cuentas, n_razon)
        except Exception as e:
            if corte_nuestro[0]:
                # El socket lo cortamos nosotros para frenar el razonamiento:
                # la excepción es consecuencia de eso, no un fallo de red.
                yield from self._contesta_ya(cuerpo, parar, cuentas, 0)
                return
            # Si lo cerró el vigilante, no es un fallo: Alfa acaba de pedirlo.
            if parar is not None:
                try:
                    if parar():
                        return
                except Exception:
                    pass
            yield f"\n[error de conexión con llama.cpp: {e}]"
        finally:
            if vigilante is not None:
                vigilante[1].set()
            if resp is not None:
                try:
                    resp.close()
                except Exception:
                    pass

    def generate(self, prompt: str, system: str = "", temperature: float = 0.7,
                 grammar: str = None) -> dict:
        if self._en_reposo():
            return self._aviso_reposo()
        listo = self._asegurar_motor()
        if not listo.get("success"):
            return {"success": False, "error": listo["error"].strip(),
                    "content": listo["error"].strip()}
        if self._supports_chat_endpoint():
            return self._generate_chat(prompt, system, temperature, grammar)
        return self._generate_completion(prompt, system, temperature)

    def _generate_chat(self, prompt: str, system: str, temperature: float,
                       grammar: str = None) -> dict:
        url = f"{self.base_url}/v1/chat/completions"
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        payload = {
            "model": self.model_path or "local",
            "messages": messages,
            "temperature": temperature,
            "stream": False,
        }
        if grammar:
            payload["grammar"] = grammar

        last_error = None
        for attempt in range(2):  # 1 retry before giving up
            try:
                resp = requests.post(url, json=payload, timeout=self.timeout)
                resp.raise_for_status()
                data = resp.json()
                choices = data.get("choices", [])
                content = choices[0]["message"]["content"] if choices else ""
                return {
                    "success": True,
                    "content": content,
                    "model_used": self.model_path or "llamacpp",
                    "backend_used": "llamacpp",
                    "total_duration_ms": 0,
                }
            except requests.exceptions.ConnectionError:
                last_error = f"No se pudo conectar a llama.cpp en {self.base_url} (intento {attempt + 1}/2)"
                self._supports_chat = None  # reset detection
            except requests.exceptions.Timeout:
                last_error = f"Timeout: llama.cpp no respondió en {self.timeout}s (intento {attempt + 1}/2)"
            except Exception as e:
                last_error = explicar_fallo_llamacpp(e)

        return {
            "success": False,
            "error": last_error,
            "backend_used": "llamacpp",
        }

    def generate_with_tools(self, prompt: str, system: str = "",
                            tools: list = None, temperature: float = 0.4) -> dict:
        """Genera usando function calling nativo de OpenAI.

        Args:
            prompt: Mensaje del usuario
            system: System prompt
            tools: Lista de tools en formato OpenAI (generate_openai_tools())
            temperature: Temperatura

        Returns:
            dict con content (texto del modelo) y tool_calls (lista de llamadas a tools)
        """
        if self._en_reposo():
            return self._aviso_reposo()
        # Antes de decirle a Alfa que arranque el motor, intentarlo. Este era
        # el camino del modo agente, y el consejo de «arranca el motor» estaba
        # bien salvo por un detalle: Violeta sabe arrancarlo sola.
        self._asegurar_motor()
        if not self._supports_chat_endpoint():
            # Este mensaje decia "llama.cpp no soporta /v1/chat/completions", y
            # el 2026-09-01 mando a buscar un problema de compatibilidad cuando
            # lo que pasaba es que el servidor estaba APAGADO. Un error que
            # apunta al sitio equivocado cuesta mas que no tener error.
            return {
                "success": False,
                "error": (f"No hay un llama.cpp respondiendo en {self.base_url}. "
                          f"Arranca el motor desde la interfaz, o cambia el "
                          f"modelo de agente a uno de Ollama."),
                "backend_used": "llamacpp",
            }

        url = f"{self.base_url}/v1/chat/completions"
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": self.model_path or "local",
            "messages": messages,
            "temperature": temperature,
            "stream": False,
        }
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"

        last_error = None
        for attempt in range(2):
            try:
                resp = requests.post(url, json=payload, timeout=self.timeout)
                resp.raise_for_status()
                data = resp.json()
                choices = data.get("choices", [])
                if not choices:
                    return {
                        "success": False,
                        "error": "Sin respuesta del modelo",
                        "backend_used": "llamacpp",
                    }

                message = choices[0].get("message", {})
                content = message.get("content", "")
                tool_calls = message.get("tool_calls", [])

                return {
                    "success": True,
                    "content": content,
                    "tool_calls": tool_calls,
                    "model_used": self.model_path or "llamacpp",
                    "backend_used": "llamacpp",
                }
            except requests.exceptions.ConnectionError:
                last_error = f"No se pudo conectar a llama.cpp en {self.base_url} (intento {attempt + 1}/2)"
                self._supports_chat = None
            except requests.exceptions.Timeout:
                last_error = f"Timeout: llama.cpp no respondio en {self.timeout}s (intento {attempt + 1}/2)"
            except Exception as e:
                last_error = explicar_fallo_llamacpp(e)

        return {
            "success": False,
            "error": last_error,
            "backend_used": "llamacpp",
        }

    def _generate_completion(self, prompt: str, system: str, temperature: float) -> dict:
        url = f"{self.base_url}/completion"
        full_prompt = prompt
        if system:
            full_prompt = system + "\n\n" + prompt
        payload = {
            "prompt": full_prompt,
            "temperature": temperature,
            # 2048 no da para escribir un archivo de verdad: el contenido
            # entero viaja dentro de `args.content` del JSON. Ver la nota de
            # TECHO_AGENTE en ollama_backend.py.
            "n_predict": 8192,
            "stream": False,
        }

        last_error = None
        for attempt in range(2):
            try:
                resp = requests.post(url, json=payload, timeout=self.timeout)
                resp.raise_for_status()
                data = resp.json()
                return {
                    "success": True,
                    "content": data.get("content", ""),
                    "model_used": self.model_path or "llamacpp",
                    "backend_used": "llamacpp",
                    "total_duration_ms": data.get("timings", {}).get("total_n", 0),
                }
            except requests.exceptions.ConnectionError:
                last_error = f"No se pudo conectar a llama.cpp en {self.base_url} (intento {attempt + 1}/2)"
                self._supports_chat = None
            except requests.exceptions.Timeout:
                last_error = f"Timeout: llama.cpp no respondió en {self.timeout}s (intento {attempt + 1}/2)"
            except Exception as e:
                last_error = explicar_fallo_llamacpp(e)

        return {
            "success": False,
            "error": last_error,
            "backend_used": "llamacpp",
        }

    def health_check(self) -> bool:
        """Mira el PUERTO antes de hablar HTTP.

        Esta version probaba DOS endpoints con 5 segundos cada uno: con
        llama-server apagado eran hasta 10 segundos, en un endpoint que la
        interfaz llama al abrirse. Ver core/red.py.
        """
        from core.red import de_url
        if not de_url(self.base_url):
            return False
        try:
            return requests.get(f"{self.base_url}/health", timeout=3).status_code == 200
        except Exception:
            try:
                return requests.get(f"{self.base_url}/v1/models", timeout=3).status_code == 200
            except Exception:
                return False

    def list_models(self) -> list:
        from core.red import de_url
        if not de_url(self.base_url):
            return []
        try:
            resp = requests.get(f"{self.base_url}/v1/models", timeout=3)
            if resp.status_code == 200:
                data = resp.json()
                models = []
                for m in data.get("data", []):
                    model_id = m.get("id") or m.get("model", "")
                    if model_id:
                        models.append(model_id)
                return models
        except Exception:
            pass
        return []

    def estado_modelos(self) -> dict:
        """{nombre: "cargado" | "disponible"} segun lo que diga el servidor.

        El router publica `status.value` por modelo: "loaded" o "unloaded".
        Esa diferencia importa en el selector, porque "disponible" cuesta una
        carga de 20 GB —medido: 25 s con la cache caliente— y "cargado" no
        cuesta nada. Ofrecer los dos como si fueran lo mismo es mentir sobre
        cuanto va a tardar el siguiente mensaje.

        El servidor clasico no trae ese campo: alli lo que esta listado esta
        cargado, porque solo sirve uno.
        """
        from core.red import de_url
        if not de_url(self.base_url):
            return {}
        try:
            datos = requests.get(f"{self.base_url}/v1/models", timeout=3).json()
        except Exception:
            return {}
        estados = {}
        for m in datos.get("data", []):
            nombre = m.get("id") or m.get("model", "")
            if not nombre:
                continue
            valor = ((m.get("status") or {}).get("value") or "").lower()
            estados[nombre] = "disponible" if valor == "unloaded" else "cargado"
        return estados

    def __repr__(self):
        return f"LlamacppBackend(model={self.model_path}, url={self.base_url})"

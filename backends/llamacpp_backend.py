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
            self._supports_chat = resp.status_code == 200
        except Exception:
            self._supports_chat = False
        return self._supports_chat

    def generate_stream(self, prompt: str, system: str = "", temperature: float = 0.7,
                        parar=None, cuentas=None):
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
        mensajes = ([{"role": "system", "content": system}] if system else []) + \
                   [{"role": "user", "content": prompt}]
        resp = None
        vigilante = None
        try:
            cuerpo = {"model": self.model_path or "local", "messages": mensajes,
                      "temperature": temperature, "stream": True}
            # HAY QUE PEDIRLAS. llama.cpp no manda los contadores en un stream
            # salvo que se le diga, y sin esto el stream termina sin un solo
            # campo de conteo: parece que el motor no los tiene. Medido hoy
            # contra el router de esta maquina, con y sin la opcion.
            if cuentas is not None:
                cuerpo["stream_options"] = {"include_usage": True}
            resp = requests.post(
                f"{self.base_url}/v1/chat/completions",
                json=cuerpo, timeout=300, stream=True,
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

            for linea in resp.iter_lines():
                if parar is not None and parar():
                    break
                trozo = delta_openai(linea)
                if trozo:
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
        except Exception as e:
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
                last_error = f"Error en llama.cpp: {type(e).__name__}: {e}"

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
                last_error = f"Error en llama.cpp: {type(e).__name__}: {e}"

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
                last_error = f"Error en llama.cpp: {type(e).__name__}: {e}"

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

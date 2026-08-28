import requests


class LlamacppBackend:
    """Backend para llama.cpp server con /v1/chat/completions (OpenAI-compatible).

    Si el servidor no expone /v1/chat/completions, hace fallback a /completion.
    """

    def __init__(self, model_path: str = "", base_url: str = "http://localhost:8080",
                 timeout: int = 180):
        self.model_path = model_path
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._supports_chat = None  # se detecta en el primer generate

    def _supports_chat_endpoint(self) -> bool:
        if self._supports_chat is not None:
            return self._supports_chat
        try:
            resp = requests.get(f"{self.base_url}/v1/models", timeout=5)
            self._supports_chat = resp.status_code == 200
        except Exception:
            self._supports_chat = False
        return self._supports_chat

    def generate(self, prompt: str, system: str = "", temperature: float = 0.7,
                 grammar: str = None) -> dict:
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

    def _generate_completion(self, prompt: str, system: str, temperature: float) -> dict:
        url = f"{self.base_url}/completion"
        full_prompt = prompt
        if system:
            full_prompt = system + "\n\n" + prompt
        payload = {
            "prompt": full_prompt,
            "temperature": temperature,
            "n_predict": 2048,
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
        try:
            resp = requests.get(f"{self.base_url}/health", timeout=5)
            return resp.status_code == 200
        except Exception:
            try:
                resp = requests.get(f"{self.base_url}/v1/models", timeout=5)
                return resp.status_code == 200
            except Exception:
                return False

    def list_models(self) -> list:
        try:
            resp = requests.get(f"{self.base_url}/v1/models", timeout=10)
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

    def __repr__(self):
        return f"LlamacppBackend(model={self.model_path}, url={self.base_url})"

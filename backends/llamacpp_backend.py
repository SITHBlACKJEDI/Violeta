import requests


class LlamacppBackend:
    """Backend para llama.cpp server con /v1/chat/completions (OpenAI-compatible).

    Si el servidor no expone /v1/chat/completions, hace fallback a /completion.
    """

    def __init__(self, model_path: str = "", base_url: str = "http://localhost:8080"):
        self.model_path = model_path
        self.base_url = base_url.rstrip("/")
        self._supports_chat = None  # se detecta en el primer generate

    def _supports_chat_endpoint(self) -> bool:
        if self._supports_chat is not None:
            return self._supports_chat
        try:
            # Algunos servers exponen /v1/models en GET; si responde JSON -> chat OK
            resp = requests.get(f"{self.base_url}/v1/models", timeout=3)
            self._supports_chat = resp.status_code == 200
        except Exception:
            self._supports_chat = False
        return self._supports_chat

    def generate(self, prompt: str, system: str = "", temperature: float = 0.7) -> dict:
        if self._supports_chat_endpoint():
            return self._generate_chat(prompt, system, temperature)
        return self._generate_completion(prompt, system, temperature)

    def _generate_chat(self, prompt: str, system: str, temperature: float) -> dict:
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
        try:
            resp = requests.post(url, json=payload, timeout=120)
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
            return {
                "success": False,
                "error": f"No se pudo conectar a llama.cpp en {self.base_url}",
                "backend_used": "llamacpp",
            }
        except requests.exceptions.Timeout:
            return {
                "success": False,
                "error": "Timeout: llama.cpp tardo mas de 120 segundos",
                "backend_used": "llamacpp",
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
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
        try:
            resp = requests.post(url, json=payload, timeout=120)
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
            return {
                "success": False,
                "error": f"No se pudo conectar a llama.cpp en {self.base_url}",
                "backend_used": "llamacpp",
            }
        except requests.exceptions.Timeout:
            return {
                "success": False,
                "error": "Timeout: llama.cpp tardo mas de 120 segundos",
                "backend_used": "llamacpp",
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "backend_used": "llamacpp",
            }

    def health_check(self) -> bool:
        try:
            resp = requests.get(f"{self.base_url}/health", timeout=5)
            return resp.status_code == 200
        except Exception:
            # algunos servers solo exponen /v1/models
            try:
                resp = requests.get(f"{self.base_url}/v1/models", timeout=5)
                return resp.status_code == 200
            except Exception:
                return False

    def __repr__(self):
        return f"LlamacppBackend(model={self.model_path}, url={self.base_url})"

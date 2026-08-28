"""Ollama backend for Violeta - supports local and cloud."""

import requests
from typing import Optional


class OllamaBackend:
    def __init__(
        self,
        model: str = "qwen3.5:latest",
        base_url: str = "http://localhost:11434",
        cloud: bool = False,
    ):
        self.model = model
        self.cloud = cloud
        if cloud:
            self.base_url = "https://api.ollama.com"
        else:
            self.base_url = base_url.rstrip("/")

    def generate(
        self, prompt: str, system: str = "", temperature: float = 0.7,
        grammar: str = None,
    ) -> dict:
        url = f"{self.base_url}/api/generate"
        payload = {
            "model": self.model,
            "prompt": prompt,
            "system": system,
            "stream": False,
            "options": {"temperature": temperature},
        }

        try:
            resp = requests.post(url, json=payload, timeout=120)
            resp.raise_for_status()
            data = resp.json()
            content = data.get("response", "")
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
                "error": str(e),
                "backend_used": f"ollama_cloud" if self.cloud else "ollama_local",
            }

    def health_check(self) -> bool:
        try:
            resp = requests.get(f"{self.base_url}/api/tags", timeout=5)
            return resp.status_code == 200
        except Exception:
            return False

    def list_models(self) -> list:
        try:
            resp = requests.get(f"{self.base_url}/api/tags", timeout=10)
            if resp.status_code == 200:
                data = resp.json()
                return [m["name"] for m in data.get("models", [])]
        except Exception:
            pass
        return []

    def __repr__(self):
        mode = "cloud" if self.cloud else "local"
        return f"OllamaBackend(model={self.model}, mode={mode})"

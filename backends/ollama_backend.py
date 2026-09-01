"""Ollama backend for Violeta - supports local and cloud."""

import json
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
TECHO_TOKENS = 1536

# El historial se le inyecta al modelo como transcripcion literal
# "Usuario: ... / Violeta: ...". Si sigue la transcripcion en vez de parar,
# se corta ahi: ese texto nunca es suyo. Anclado a principio de linea para no
# cortar una respuesta que mencione "Violeta:" de pasada.
CORTES = ["\nUsuario:", "\nVioleta:"]


def opciones(temperature: float) -> dict:
    """Las opciones de generacion, con freno, en un solo sitio."""
    return {"temperature": temperature, "num_predict": TECHO_TOKENS, "stop": CORTES}


# Que el modelo de CHAT no razone en voz alta. Medido el 2026-09-01 con
# qwen3.5:9b contra el prompt real de Violeta, 7 pruebas de criterio:
#
#   pensando    5/7 aciertos, 32.0s de media
#   sin pensar  7/7 aciertos,  3.5s a la primera letra
#
# Pensar no le hacia mas listo: le hacia mas lento, y era donde se atascaba
# —Ollama guarda el razonamiento en otro campo y devolvia la respuesta vacia—.
# El razonamiento de verdad lo hace el modelo del AGENTE, que es el grande.
PENSAR = False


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

    def generate_stream(self, prompt: str, system: str = "", temperature: float = 0.7):
        """Va soltando el texto según el modelo lo genera.

        Es un generador: quien lo consume decide a qué ritmo lo enseña. El
        modelo escupe a tirones; que se vea como alguien escribiendo es cosa
        de la UI, no de aquí.
        """
        try:
            resp = requests.post(
                f"{self.base_url}/api/generate",
                json={"model": self.model, "prompt": prompt, "system": system,
                      "stream": True, "think": PENSAR,
                      "options": opciones(temperature)},
                timeout=300, stream=True,
            )
            resp.raise_for_status()
            for linea in resp.iter_lines():
                trozo = delta_ollama(linea)
                if trozo:
                    yield trozo
        except Exception as e:
            yield f"\n[error de conexión con Ollama: {e}]"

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
            "think": PENSAR,
            "options": opciones(temperature),
        }

        try:
            resp = requests.post(url, json=payload, timeout=120)
            # Hay modelos que no entienden "think". Que uno de esos deje a
            # Violeta muda seria absurdo: se reintenta sin el parametro.
            if resp.status_code == 400 and "think" in resp.text.lower():
                payload.pop("think", None)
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

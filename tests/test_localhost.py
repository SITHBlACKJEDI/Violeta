"""Ninguna URL de un servidor local puede decir "localhost".

Medido el 2026-09-06 en la maquina de Alfa:

    GET http://localhost:8080/v1/models    2.014 ms
    GET http://127.0.0.1:8080/v1/models        2 ms

Mil veces mas caro, en cada peticion. Windows resuelve "localhost" a ::1
primero, el servidor solo escucha en IPv4, y el intento fallido agota su plazo
antes de reintentar por IPv4.

Un turno de chat hacia cuatro peticiones a servidores locales: OCHO SEGUNDOS
regalados por mensaje. Alfa lo notaba en cada frase que escribia.

Lo que hace que esta prueba exista y no solo el arreglo: la leccion ya estaba
aprendida y ESCRITA en core/red.py el 3 de septiembre, y tres dias despues las
URLs seguian diciendo localhost. Un comentario no impide que vuelva; una
prueba si.
"""
import re
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

# Solo el codigo que hace peticiones. La documentacion puede decir "localhost"
# —es como lo llama un humano— y los ejemplos para el usuario tambien.
FUENTES = ["server.py", "run.py"] + \
    [f"core/{p.name}" for p in (RAIZ / "core").glob("*.py")] + \
    [f"backends/{p.name}" for p in (RAIZ / "backends").glob("*.py")]

# `http://localhost` dentro de una cadena. No se mira en comentarios: un
# comentario que explique el problema TIENE que poder nombrarlo.
URL_LENTA = re.compile(r"""["']https?://localhost""")


def _sin_comentarios(texto: str) -> list:
    fuera = []
    for n, linea in enumerate(texto.splitlines(), 1):
        limpia = linea.split("#", 1)[0]
        if limpia.strip():
            fuera.append((n, limpia))
    return fuera


class TestNadaDeLocalhost(unittest.TestCase):

    def test_ninguna_url_de_codigo_usa_localhost(self):
        culpables = []
        for rel in FUENTES:
            ruta = RAIZ / rel
            if not ruta.is_file():
                continue
            for n, linea in _sin_comentarios(ruta.read_text(encoding="utf-8")):
                if URL_LENTA.search(linea):
                    culpables.append(f"{rel}:{n}  {linea.strip()[:70]}")
        self.assertEqual(
            culpables, [],
            "Estas URLs cuestan 2 segundos cada una en Windows. Usa 127.0.0.1:\n  "
            + "\n  ".join(culpables))

    def test_los_backends_arrancan_apuntando_a_la_ip(self):
        from backends.llamacpp_backend import LlamacppBackend
        from backends.ollama_backend import OllamaBackend
        self.assertIn("127.0.0.1", LlamacppBackend().base_url)
        self.assertIn("127.0.0.1", OllamaBackend().base_url)

    def test_el_router_registra_la_ip(self):
        import server
        b = server.agent.router.backends["llamacpp"]
        self.assertIn("127.0.0.1", b.base_url)
        self.assertNotIn("localhost", b.base_url)

    def test_cerebro_y_reposo_tambien(self):
        from core import cerebro, reposo
        for url in (cerebro.OLLAMA, cerebro.LLAMACPP, reposo.OLLAMA):
            self.assertNotIn("localhost", url, url)


if __name__ == "__main__":
    unittest.main(verbosity=2)

"""Escritura en vivo: que el texto aparezca escribiéndose, no de golpe.

Alfa no quiere esperar a que salga el mensaje entero y aparezca de repente.
Quiere ver a alguien escribiendo al otro lado — a velocidad humana rápida, no
a velocidad de máquina.

Eso son dos piezas distintas:
  1. El backend transmite fragmentos según el modelo los genera (esto).
  2. La UI los saca a ritmo constante, no a tirones (eso se ve en pantalla).

Aquí se prueba el parseo de fragmentos, que es lo único que puede romperse en
silencio: cada backend habla un dialecto distinto y un fragmento mal leído se
pierde sin dar error.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from backends.llamacpp_backend import delta_openai
from backends.ollama_backend import delta_ollama


class TestFragmentosDeOllama(unittest.TestCase):
    """Ollama devuelve NDJSON: una línea de JSON por fragmento."""

    def test_saca_el_texto_de_una_linea_normal(self):
        self.assertEqual(delta_ollama(b'{"response":"Hola","done":false}'), "Hola")

    def test_conserva_los_espacios_del_fragmento(self):
        self.assertEqual(delta_ollama(b'{"response":" mundo","done":false}'), " mundo")

    def test_la_linea_final_no_aporta_texto(self):
        self.assertEqual(delta_ollama(b'{"response":"","done":true}'), "")

    def test_una_linea_vacia_no_revienta(self):
        self.assertIsNone(delta_ollama(b""))

    def test_una_linea_ilegible_se_ignora_en_vez_de_romper(self):
        self.assertIsNone(delta_ollama(b"{esto no es json"))


class TestFragmentosDeLlamaCpp(unittest.TestCase):
    """llama.cpp habla SSE al estilo OpenAI: 'data: {...}'."""

    def test_saca_el_texto_del_delta(self):
        linea = b'data: {"choices":[{"delta":{"content":"Hola"}}]}'
        self.assertEqual(delta_openai(linea), "Hola")

    def test_el_primer_fragmento_suele_traer_solo_el_rol(self):
        linea = b'data: {"choices":[{"delta":{"role":"assistant"}}]}'
        self.assertEqual(delta_openai(linea), "")

    def test_reconoce_el_final_del_stream(self):
        self.assertIsNone(delta_openai(b"data: [DONE]"))

    def test_ignora_las_lineas_de_keepalive(self):
        self.assertIsNone(delta_openai(b""))
        self.assertIsNone(delta_openai(b": keep-alive"))

    def test_una_linea_ilegible_se_ignora_en_vez_de_romper(self):
        self.assertIsNone(delta_openai(b"data: {roto"))


class TestLosDosBackendsSabenTransmitir(unittest.TestCase):

    def test_ollama_expone_generate_stream(self):
        from backends.ollama_backend import OllamaBackend
        self.assertTrue(hasattr(OllamaBackend, "generate_stream"))

    def test_llamacpp_expone_generate_stream(self):
        from backends.llamacpp_backend import LlamacppBackend
        self.assertTrue(hasattr(LlamacppBackend, "generate_stream"))


if __name__ == "__main__":
    unittest.main()

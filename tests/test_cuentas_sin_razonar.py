# -*- coding: utf-8 -*-
"""Las cuentas del motor también cuando se corta el razonamiento.

Alfa, 16 de septiembre de 2026, 23:42. Un turno de chat real: Qwen3.6 razonó
hasta el techo de 500 tokens, se le cortó, se le volvió a preguntar sin dejarle
pensar, y contestó. Bien. Pero el cierre del stream traía esto:

    "cuentas": {"hay": false, "prompt": 0, "salida": 0, "tok_s": 0.0}

Y `data/campo.jsonl` lo confirmaba: **6 de las 7 filas del ensayo de campo sin
velocidad**. La única con `tok_s` era la que NO había tocado el techo.

LA CAUSA. `_contesta_ya()` es el reintento sin razonar. Recibe `cuentas` en su
firma y **nunca lo llama**: el segundo cuerpo no pide `stream_options.
include_usage`, y su bucle sólo saca texto de cada línea. El primer intento sí
recogía las cuentas… del razonamiento cortado, que nunca llega al `usage`
final porque le cerramos el socket.

Así que precisamente los turnos que tocan el techo —los que más importan para
saber si el techo está bien puesto— son los que salen sin medir. El
velocímetro se queda apagado y el ensayo de seis días graba ceros.
"""
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))


class RespuestaFalsa:
    """Lo mínimo de `requests.Response` que usa el backend en streaming."""

    def __init__(self, lineas):
        self._lineas = lineas
        self.cerrada = False

    def raise_for_status(self):
        pass

    def iter_lines(self):
        for l in self._lineas:
            yield l

    def close(self):
        self.cerrada = True


def _sse(d: dict) -> bytes:
    return ("data: " + json.dumps(d)).encode("utf-8")


class ElReintentoTambienCuenta(unittest.TestCase):

    def setUp(self):
        from backends.llamacpp_backend import LlamacppBackend
        self.b = LlamacppBackend(model_path="qwen3.6-35b-a3b")
        self.recibidas = []
        self.enviado = {}

        def post(url, json=None, timeout=None, stream=False, **kw):
            self.enviado.update(json or {})
            return RespuestaFalsa([
                _sse({"choices": [{"delta": {"content": "Son las "}}]}),
                _sse({"choices": [{"delta": {"content": "23:50."}}]}),
                # El chunk final de llama.cpp con `include_usage`: sin choices,
                # con usage y timings.
                _sse({"choices": [], "usage": {"prompt_tokens": 1200,
                                                "completion_tokens": 9},
                      "timings": {"predicted_per_second": 26.4,
                                  "prompt_ms": 800.0}}),
                b"data: [DONE]",
            ])

        self.post = post

    def _correr(self):
        cuerpo = {"model": "qwen3.6-35b-a3b", "stream": True,
                  "messages": [{"role": "user", "content": "qué hora es"}]}
        with mock.patch("backends.llamacpp_backend.requests.post", self.post):
            texto = "".join(self.b._contesta_ya(cuerpo, None,
                                                lambda c: self.recibidas.append(c),
                                                500))
        return texto

    def test_PIDE_las_cuentas_al_motor(self):
        # llama.cpp no manda los contadores en un stream salvo que se le pida.
        # Sin esto, lo demás no puede funcionar.
        self._correr()
        self.assertEqual(self.enviado.get("stream_options"),
                         {"include_usage": True})

    def test_y_las_ENTREGA(self):
        self._correr()
        self.assertTrue(self.recibidas, "nunca llamó a `cuentas`")
        c = self.recibidas[-1]
        self.assertTrue(c.get("hay"), c)
        self.assertEqual(c.get("salida"), 9)
        self.assertAlmostEqual(c.get("tok_s"), 26.4, places=1)

    def test_el_texto_sigue_saliendo_igual(self):
        # Medir no puede costar ni una letra de la respuesta.
        self.assertEqual(self._correr(), "Son las 23:50.")

    def test_sin_callback_no_pide_ni_revienta(self):
        cuerpo = {"model": "x", "stream": True,
                  "messages": [{"role": "user", "content": "hola"}]}
        with mock.patch("backends.llamacpp_backend.requests.post", self.post):
            texto = "".join(self.b._contesta_ya(cuerpo, None, None, 500))
        self.assertEqual(texto, "Son las 23:50.")
        self.assertNotIn("stream_options", self.enviado)


if __name__ == "__main__":
    unittest.main()

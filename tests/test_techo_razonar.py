# -*- coding: utf-8 -*-
"""El techo de razonamiento: que pensar mucho no signifique no contestar.

EL DÍA — 15 de septiembre de 2026. Alfa preguntó algo sencillo en el chat y
esperó **nueve minutos** para recibir cuatro líneas. La barra decía
«pensando» y no se movía. Los números de su propia pantalla:

    6.431 tokens de salida   ·   ~80 de respuesta visible   ·   9,4 tok/s

Todo lo demás fue razonamiento. Y era invisible por dos motivos a la vez:

  1. `num_predict` es UN presupuesto para pensar Y responder, así que el
     modelo puede gastárselo entero pensando y devolver la respuesta vacía.
  2. El razonamiento viaja en el campo `thinking` y `delta_ollama` sólo mira
     `response`. O sea que durante esos minutos el stream no soltaba NADA: ni
     texto, ni señal de vida, ni forma de saber cuánto llevaba.

Medido ese día con omnicoder-9b y una pregunta corriente: 569 trozos de
`thinking` desde los 3,5 s, y la respuesta sin empezar hasta los 17,7 s.

Estas pruebas fijan las cuatro decisiones que salieron de ahí.
"""
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

from backends.ollama_backend import (  # noqa: E402
    OllamaBackend, TECHO_RAZONAR, delta_ollama, delta_razonamiento)


def _linea(**campos) -> bytes:
    return json.dumps(campos).encode()


class RespuestaFalsa:
    """Lo justo de `requests.Response` que usa el stream."""

    def __init__(self, lineas):
        self._lineas = lineas
        self.status_code = 200
        self.text = ""
        self.cerrada = False
        self.raw = None

    def iter_lines(self):
        for l in self._lineas:
            if self.cerrada:
                return
            yield l

    def raise_for_status(self):
        pass

    def close(self):
        self.cerrada = True


class LeerElCampoQueSeTiraba(unittest.TestCase):

    def test_delta_razonamiento_lee_thinking(self):
        self.assertEqual(
            delta_razonamiento(_linea(thinking="El usuario pregunta", done=False)),
            "El usuario pregunta")

    def test_y_delta_ollama_sigue_leyendo_solo_response(self):
        # Si esto cambiara, el razonamiento se derramaría en el chat de Alfa.
        linea = _linea(thinking="pensando alto", response="", done=False)
        self.assertEqual(delta_ollama(linea), "")

    def test_una_linea_rota_no_tumba_el_stream(self):
        self.assertIsNone(delta_razonamiento(b"{esto no es json"))
        self.assertIsNone(delta_razonamiento(b""))


class ElTecho(unittest.TestCase):

    def setUp(self):
        self.b = OllamaBackend()
        self.b.model = "modelo-de-prueba"
        p = patch.object(OllamaBackend, "_en_reposo", return_value=False)
        p.start()
        self.addCleanup(p.stop)
        # 17 de septiembre de 2026: el techo ya no es la constante TECHO_RAZONAR
        # sino lo que el usuario tenga en core/ajustes.py (por defecto 8.000,
        # muy por encima de lo que generan estas pruebas). Se fija aqui al
        # valor historico para que sigan probando el MECANISMO —cortar y
        # repreguntar— y de paso prueban que el backend lee el ajuste.
        import os, shutil, tempfile
        self._dir = tempfile.mkdtemp(prefix="viotecho_")
        self._antes = os.environ.get("VIOLETA_DATA_DIR")
        os.environ["VIOLETA_DATA_DIR"] = self._dir
        from core import ajustes
        ajustes.guardar(techo_agente=TECHO_RAZONAR)

        def _restaurar():
            if self._antes is None:
                os.environ.pop("VIOLETA_DATA_DIR", None)
            else:
                os.environ["VIOLETA_DATA_DIR"] = self._antes
            shutil.rmtree(self._dir, ignore_errors=True)
        self.addCleanup(_restaurar)

    def _correr(self, lineas, respuesta_final="Aquí tienes.", **kw):
        """Primera llamada: `lineas`. Si hay segunda, contesta directo."""
        self.llamadas = []

        def falso_post(url, json=None, **_):
            self.llamadas.append(json)
            if len(self.llamadas) == 1:
                return RespuestaFalsa(lineas)
            return RespuestaFalsa([
                _linea(response=respuesta_final, done=False),
                _linea(response="", done=True, eval_count=40,
                       eval_duration=1_000_000_000),
            ])

        with patch("backends.ollama_backend.requests.post", falso_post), \
                patch("backends.ollama_backend._rechaza_pensar", return_value=False):
            return "".join(self.b.generate_stream("hola", **kw))

    def test_pensar_sin_parar_acaba_contestando_algo(self):
        # El caso de Alfa: miles de tokens pensando y ni una palabra.
        lineas = [_linea(thinking="vuelta ", done=False)
                  for _ in range(TECHO_RAZONAR + 60)]
        salida = self._correr(lineas)
        self.assertIn("Aquí tienes", salida,
                      "se pasó pensando y no llegó a contestar nada")
        self.assertEqual(len(self.llamadas), 2, "no hubo reintento")

    def test_el_reintento_va_SIN_pensar_y_con_presupuesto_corto(self):
        lineas = [_linea(thinking="x", done=False)
                  for _ in range(TECHO_RAZONAR + 60)]
        self._correr(lineas)
        segunda = self.llamadas[1]
        self.assertIs(segunda.get("think"), False)
        self.assertEqual(segunda["options"]["num_predict"], 1024)

    def test_si_YA_esta_respondiendo_no_le_corta(self):
        # Lo más importante: un modelo que piensa mucho PERO contesta no se
        # toca. Cortar ahí sería romper respuestas buenas.
        lineas = [_linea(response="Empiezo. ", done=False)]
        lineas += [_linea(thinking="sigo pensando ", done=False)
                   for _ in range(TECHO_RAZONAR + 200)]
        lineas += [_linea(response="Y termino.", done=True, eval_count=10,
                          eval_duration=1_000_000_000)]
        salida = self._correr(lineas)
        self.assertIn("Empiezo.", salida)
        self.assertIn("Y termino.", salida)
        self.assertEqual(len(self.llamadas), 1, "cortó una respuesta que iba bien")

    def test_pensar_poco_no_dispara_nada(self):
        lineas = [_linea(thinking="poco ", done=False) for _ in range(50)]
        lineas += [_linea(response="Ya está.", done=True, eval_count=8,
                          eval_duration=1_000_000_000)]
        salida = self._correr(lineas)
        self.assertEqual(salida, "Ya está.")
        self.assertEqual(len(self.llamadas), 1)


class QueSeVEAQuePiensa(unittest.TestCase):
    """Nueve minutos de «pensando» quieto es indistinguible de estar colgada."""

    def setUp(self):
        self.b = OllamaBackend()
        self.b.model = "modelo-de-prueba"
        p = patch.object(OllamaBackend, "_en_reposo", return_value=False)
        p.start()
        self.addCleanup(p.stop)
        # 17 de septiembre de 2026: el techo ya no es la constante TECHO_RAZONAR
        # sino lo que el usuario tenga en core/ajustes.py (por defecto 8.000,
        # muy por encima de lo que generan estas pruebas). Se fija aqui al
        # valor historico para que sigan probando el MECANISMO —cortar y
        # repreguntar— y de paso prueban que el backend lee el ajuste.
        import os, shutil, tempfile
        self._dir = tempfile.mkdtemp(prefix="viotecho_")
        self._antes = os.environ.get("VIOLETA_DATA_DIR")
        os.environ["VIOLETA_DATA_DIR"] = self._dir
        from core import ajustes
        ajustes.guardar(techo_agente=TECHO_RAZONAR)

        def _restaurar():
            if self._antes is None:
                os.environ.pop("VIOLETA_DATA_DIR", None)
            else:
                os.environ["VIOLETA_DATA_DIR"] = self._antes
            shutil.rmtree(self._dir, ignore_errors=True)
        self.addCleanup(_restaurar)

    def _trozos(self, lineas, **kw):
        with patch("backends.ollama_backend.requests.post",
                   lambda *a, **k: RespuestaFalsa(lineas)), \
                patch("backends.ollama_backend._rechaza_pensar", return_value=False):
            return list(self.b.generate_stream("hola", **kw))

    def test_avisa_de_cuantos_tokens_lleva_pensando(self):
        lineas = [_linea(thinking="t", done=False) for _ in range(100)]
        lineas += [_linea(response="listo", done=True, eval_count=5,
                          eval_duration=1_000_000_000)]
        vistos = [x["razonando"] for x in self._trozos(lineas, razonando=True)
                  if isinstance(x, dict)]

        self.assertTrue(vistos, "nadie se entera de que está razonando")
        # De veinte en veinte: son cientos por respuesta, y cada uno cruza
        # hasta la interfaz.
        self.assertEqual(vistos, [20, 40, 60, 80, 100])

    def test_el_aviso_NUNCA_es_texto_que_pueda_colarse_en_el_chat(self):
        # Va como diccionario a propósito. Si fuera texto, cualquier día
        # acabaría escrito en mitad de una respuesta de Violeta.
        lineas = [_linea(thinking="t", done=False) for _ in range(40)]
        lineas += [_linea(response="sobrevivo", done=True, eval_count=3,
                          eval_duration=1_000_000_000)]
        trozos = self._trozos(lineas, razonando=True)
        self.assertEqual("".join(x for x in trozos if isinstance(x, str)),
                         "sobrevivo")

    def test_quien_no_lo_pide_no_recibe_ni_un_diccionario(self):
        # `agent_mode` consume este mismo stream y no pide avisos: si le
        # llegaran diccionarios, reventaría al concatenar.
        lineas = [_linea(thinking="t", done=False) for _ in range(40)]
        lineas += [_linea(response="limpio", done=True, eval_count=3,
                          eval_duration=1_000_000_000)]
        trozos = self._trozos(lineas)
        self.assertFalse([x for x in trozos if isinstance(x, dict)])
        self.assertEqual("".join(trozos), "limpio")


if __name__ == "__main__":
    unittest.main()

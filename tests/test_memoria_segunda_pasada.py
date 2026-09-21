# -*- coding: utf-8 -*-
"""La búsqueda de memoria informa la respuesta.

Hasta el 21 de septiembre de 2026, [MEMORY:search] se parseaba DESPUÉS de que
el modelo hubiera escrito su texto (core/agent.py 866) y el resultado iba a
memory_notes → daily_log. El modelo decía «no lo sé», luego buscaba, y lo
encontrado no lo leía nadie.

Ahora: se busca, se le devuelve el resultado como dato real y contesta con
él. Su respuesta se PEGA a la primera —en streaming la primera ya se enseñó;
no se puede des-decir— y no hay tercera vuelta: la segunda respuesta no puede
pedir otra búsqueda. Si no hay resultados no se gasta modelo: una línea
honesta y se sigue.

El router es falso y contesta por turnos, como el de tests/test_chat_stream.py.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from tests.base import VioletaTestCase
from core.agent import VioletaAgent

BUSCA = 'No lo tengo a mano. [MEMORY:search] {"query": "cumpleaños"} [/MEMORY]'
NADA = 'No sé. [MEMORY:search] {"query": "zzzz"} [/MEMORY]'
RESPUESTA = "Tu cumpleaños es el 3 de marzo."


class RouterPorTurnos:
    """Contesta una respuesta distinta en cada llamada, y las apunta."""

    def __init__(self, respuestas):
        self.respuestas = list(respuestas)
        self.llamadas = []
        self.active_model = "modelo-falso"
        self.active_backend = self

    def _siguiente(self, prompt, system):
        self.llamadas.append({"prompt": prompt, "system": system})
        return self.respuestas.pop(0) if self.respuestas else ""

    def generate(self, prompt, system="", temperature=0.7, **kw):
        return {"success": True, "content": self._siguiente(prompt, system),
                "model_used": self.active_model, "backend_used": "falso"}

    def generate_stream(self, prompt, system="", temperature=0.7):
        texto = self._siguiente(prompt, system)
        for i in range(0, len(texto), 7):
            yield texto[i:i + 7]


class ConCumpleanos(VioletaTestCase):
    def setUp(self):
        super().setUp()
        self.ag = VioletaAgent()
        self.ag.memory.set_user_name("Alfa")
        self.ag.memory.add_fact("cumpleaños", "3 de marzo", user="Alfa")

    def con(self, *respuestas):
        self.ag.router = RouterPorTurnos(respuestas)
        return self.ag.router


class TestContestaConLoQueEncontro(ConCumpleanos):

    def test_la_respuesta_lleva_el_dato(self):
        router = self.con(BUSCA, RESPUESTA)
        r = self.ag.chat("¿cuándo es mi cumpleaños?")
        self.assertIn("3 de marzo", r["content"])
        self.assertEqual(len(router.llamadas), 2)

    def test_la_segunda_vuelta_lleva_el_dato_real_como_dato(self):
        router = self.con(BUSCA, RESPUESTA)
        self.ag.chat("¿cuándo es mi cumpleaños?")
        segunda = router.llamadas[1]["system"]
        self.assertIn("RESULTADO DE TU BÚSQUEDA EN MEMORIA", segunda)
        self.assertIn("hecho · cumpleaños: 3 de marzo", segunda)
        self.assertIn("No vuelvas a buscar", segunda)

    def test_lo_que_ya_dijo_se_conserva_delante(self):
        self.con(BUSCA, RESPUESTA)
        r = self.ag.chat("¿cuándo es mi cumpleaños?")
        self.assertTrue(r["content"].startswith("No lo tengo a mano."), r["content"])

    def test_no_queda_ninguna_marca_en_el_texto(self):
        self.con(BUSCA, RESPUESTA)
        r = self.ag.chat("¿cuándo es mi cumpleaños?")
        self.assertNotIn("[MEMORY:", r["content"])


class TestNoSeDesboca(ConCumpleanos):

    def test_no_hay_tercera_vuelta(self):
        router = self.con(BUSCA, BUSCA, "tercera que no debe llegar")
        r = self.ag.chat("¿cuándo es mi cumpleaños?")
        self.assertEqual(len(router.llamadas), 2)
        self.assertNotIn("tercera", r["content"])
        self.assertNotIn("[MEMORY:", r["content"])

    def test_sin_resultados_no_gasta_modelo_y_lo_dice(self):
        router = self.con(NADA, "no debería llamarse")
        r = self.ag.chat("¿qué sabes de zzzz?")
        self.assertEqual(len(router.llamadas), 1)
        self.assertIn("no tengo nada guardado", r["content"])
        self.assertNotIn("no debería", r["content"])

    def test_un_guardado_en_la_segunda_vuelta_si_vale(self):
        self.con(BUSCA, RESPUESTA + ' [MEMORY:save] {"category": "fact", "key": "signo", "value": "piscis"} [/MEMORY]')
        r = self.ag.chat("¿cuándo es mi cumpleaños?")
        self.assertNotIn("[MEMORY:", r["content"])
        self.assertTrue(any(f["key"] == "signo" for f in self.ag.memory.get_facts("Alfa")))


class TestEnStreaming(ConCumpleanos):

    def recoger(self, mensaje):
        visto, fin = [], None
        for ev in self.ag.chat_stream(mensaje):
            if ev["tipo"] == "texto":
                visto.append(ev["fragmento"])
            elif ev["tipo"] == "fin":
                fin = ev
        return "".join(visto), fin

    def test_el_dato_llega_a_la_pantalla(self):
        self.con(BUSCA, RESPUESTA)
        visto, fin = self.recoger("¿cuándo es mi cumpleaños?")
        self.assertIn("3 de marzo", visto)
        self.assertNotIn("[MEMORY:", visto)
        self.assertIn("3 de marzo", fin["content"])

    def test_lo_ya_ensenado_no_se_repite(self):
        self.con(BUSCA, RESPUESTA)
        visto, _ = self.recoger("¿cuándo es mi cumpleaños?")
        self.assertEqual(visto.count("No lo tengo a mano."), 1)


if __name__ == "__main__":
    unittest.main()

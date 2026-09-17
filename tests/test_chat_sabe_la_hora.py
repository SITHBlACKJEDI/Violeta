# -*- coding: utf-8 -*-
"""El chat sabe qué hora es y qué hay en el tablero. Sin adivinar.

Alfa, 16 de septiembre de 2026, 23:42. Turno de chat real, la pregunta más
tonta posible —«qué hora es y cuántas tareas tengo pendientes»— y la respuesta:

    «Son las 16:30 y tienes 1 tarea pendiente.»

Eran las 23:42 y había 97 tareas. El saludo de esa misma pantalla decía «Tienes
97 tareas pendientes». O sea que Violeta lo SABÍA al saludar y lo INVENTÓ al
contestar.

LA CAUSA, medida en el código: en `core/prompts.py` y `core/agent.py` no hay ni
un `datetime`. El prompt del chat no lleva la hora. Y `linea_pendientes()` se
llama en UN sitio: el saludo. El chat no la ve.

Un modelo al que se le pregunta la hora y no la tiene delante no dice «no lo
sé»: dice una hora. Ésa no es una limitación del modelo, es un hueco del
prompt. Y es la versión más barata de arreglar del fallo que más ha salido
esta semana: que conteste sobre el estado de la máquina de memoria en vez de
mirarlo.
"""
import sys
import unittest
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from tests.base import VioletaTestCase       # noqa: E402

MESES = ("", "enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre")


class ElChatLlevaElReloj(VioletaTestCase):

    def _prompt(self):
        from core.agent import VioletaAgent
        antes = datetime.now()
        p = VioletaAgent()._build_context()
        return p, antes, datetime.now()

    # El bloque se llama RELOJ Y TABLERO y no «AHORA MISMO»: eso ya lo dice el
    # bloque del cerebro («TU CEREBRO AHORA MISMO»), y la primera version de
    # esta prueba PASABA sin haber arreglado nada por culpa de ese sustring.
    # Una prueba que aprueba el codigo roto es peor que ninguna.
    CABECERA = "RELOJ Y TABLERO"

    def _bloque(self, p):
        i = p.index(self.CABECERA)
        return p[i:i + 400]

    def test_hay_un_bloque_de_reloj_y_tablero(self):
        p, _, _ = self._prompt()
        self.assertIn(self.CABECERA, p)

    def test_con_la_fecha_en_castellano(self):
        p, antes, _ = self._prompt()
        self.assertIn(f"{antes.day} de {MESES[antes.month]} de {antes.year}", p)

    def test_y_la_hora(self):
        # Se acepta la hora de antes o la de después de construir el prompt:
        # la prueba puede cruzar el cambio de minuto.
        p, antes, despues = self._prompt()
        self.assertTrue(antes.strftime("%H:%M") in p
                        or despues.strftime("%H:%M") in p, "no lleva la hora")

    def test_y_el_tablero(self):
        # Con los datos aislados no hay tareas: tiene que decirlo igual. Un
        # «0 pendientes» que se calla parece «no lo sé», y entonces se inventa.
        p, _, _ = self._prompt()
        self.assertIn("pendiente", self._bloque(p).lower())

    def test_con_tareas_dice_CUANTAS(self):
        from core import tareas
        tareas.crear("una", prioridad="alta")
        tareas.crear("otra")
        p, _, _ = self._prompt()
        self.assertIn("2 tareas pendientes", p)

    def test_le_DICE_que_esto_es_lo_que_vale(self):
        # El bloque no sirve si el modelo prefiere su memoria. Hay que decirle
        # que ante la duda gana esto.
        p, _, _ = self._prompt()
        bloque = self._bloque(p).lower()
        self.assertTrue("no lo adivines" in bloque or "no adivines" in bloque
                        or "no la adivines" in bloque, bloque)


if __name__ == "__main__":
    unittest.main()

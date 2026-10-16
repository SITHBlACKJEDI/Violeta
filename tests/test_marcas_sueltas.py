"""Una marca sin su pareja NO se queda en la pantalla de Alfa.

EL CASO — 16 de octubre de 2026, en su conversacion por Telegram. En medio de
una respuesta le salio esto, tal cual:

    .) [/AGENTE]

Y en otra:

    <tool_call>
    <function=AGENTE>
    ejecuta tareas_ver [/AGENTE]

`[AGENTE] ... [/AGENTE]` se detecta por PAREJAS. Cuando el modelo escribe solo
el cierre --o se le corta la generacion a mitad, o lo repite seis veces sin
abrirlo-- no hay pareja que casar y el trozo pasa entero a la pantalla.

Lo que ve Alfa es basura de fontaneria dentro de una respuesta por lo demas
buena, y da la impresion de que la aplicacion esta rota.

La regla del proyecto ya estaba escrita para los `<tool_call>` cortados a
medias: «un patron que exigiera el cierre lo dejaria entero en pantalla, que
es el caso peor porque el trozo suelto parece un fallo de la aplicacion». Lo
mismo vale para nuestras propias marcas.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.agent import VioletaAgent  # noqa: E402


class LAS_MARCAS_HUERFANAS_NO_SE_VEN(unittest.TestCase):

    def limpio(self, crudo):
        return VioletaAgent()._parse_agent_blocks(crudo)[0]

    def test_un_cierre_suelto_desaparece(self):
        self.assertNotIn("[/AGENTE]", self.limpio("Mira el tablero.) [/AGENTE]"))

    def test_una_apertura_suelta_tambien(self):
        """Pasa cuando al modelo se le acaban los tokens a mitad."""
        self.assertNotIn("[AGENTE]", self.limpio("Voy a ello [AGENTE] lee run.py"))

    def test_el_sobrante_despues_de_una_pareja_buena(self):
        crudo = "Vale [AGENTE] ejecuta tareas_ver [/AGENTE] y ya [/AGENTE]"

        self.assertNotIn("[/AGENTE]", self.limpio(crudo))

    def test_pero_el_TEXTO_de_alrededor_se_queda(self):
        """Limpiar no puede comerse lo que Violeta estaba diciendo."""
        r = self.limpio("Mira el tablero.) [/AGENTE]")

        self.assertIn("Mira el tablero", r)

    def test_y_la_pareja_BUENA_sigue_dando_su_instruccion(self):
        """Lo que ya funcionaba no se toca."""
        _, instr = VioletaAgent()._parse_agent_blocks(
            "Vale [AGENTE] ejecuta tareas_ver [/AGENTE]")

        self.assertEqual(instr, "ejecuta tareas_ver")


if __name__ == "__main__":
    unittest.main(verbosity=2)

"""Que el prompt sea corto SIN que Violeta pierda nada.

El primer carácter de cada respuesta tardaba 36 segundos en aparecer. Eso no es
la aplicación: es lo que el modelo tarda en PROCESAR el prompt antes de generar
nada. Su prompt de chat eran 9.175 caracteres, y el 44% se lo llevaba el bloque
de herramientas de memoria — siete plantillas, cinco ejemplos completos y siete
reglas que se repetían entre sí.

Este archivo existe para que el recorte no se convierta en una amputación. Fija
lo que TIENE que sobrevivir; el resto puede encogerse todo lo que haga falta.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from tests.base import VioletaTestCase
from core.prompts import MEMORY_TOOLS_BLOCK, build_system_prompt
from core.agent import VioletaAgent


class TestElContratoDeMemoriaSobrevive(unittest.TestCase):
    """Sin esto Violeta no sabría guardar nada, por muy corto que sea el prompt."""

    def test_estan_las_cuatro_acciones(self):
        for accion in ("[MEMORY:save]", "[MEMORY:delete]",
                       "[MEMORY:search]", "[MEMORY:read_session]"):
            self.assertIn(accion, MEMORY_TOOLS_BLOCK, f"falta {accion}")

    def test_estan_todas_las_categorias(self):
        for cat in ("fact", "preference", "skill", "learning",
                    "project", "personality_evolution", "user_note"):
            self.assertIn(cat, MEMORY_TOOLS_BLOCK, f"falta la categoría {cat}")

    def test_se_cierra_el_bloque(self):
        self.assertIn("[/MEMORY]", MEMORY_TOOLS_BLOCK)

    def test_queda_al_menos_un_ejemplo_resuelto(self):
        """Un contrato sin ejemplo lo cumple mal cualquier modelo pequeño."""
        self.assertIn('{"category":', MEMORY_TOOLS_BLOCK.replace(" ", ""))

    def test_sigue_diciendo_que_el_bloque_es_invisible(self):
        """Si no, Violeta se disculpa por 'escribir cosas raras' al usuario."""
        self.assertIn("invisible", MEMORY_TOOLS_BLOCK.lower())

    def test_sigue_exigiendo_json_estricto(self):
        self.assertIn("JSON", MEMORY_TOOLS_BLOCK)


class TestElTamano(unittest.TestCase):
    """El límite es el punto de este trabajo: sin número, se vuelve a inflar."""

    def test_el_bloque_de_memoria_cabe_en_la_mitad(self):
        self.assertLess(len(MEMORY_TOOLS_BLOCK), 1500,
                        f"el bloque de memoria son {len(MEMORY_TOOLS_BLOCK)} chars")


class TestElPromptEntero(VioletaTestCase):

    def test_el_prompt_de_chat_baja_de_6000_caracteres(self):
        prompt = VioletaAgent()._build_context()

        self.assertLess(len(prompt), 6000,
                        f"el prompt de chat son {len(prompt)} chars")

    def test_y_aun_asi_sabe_lo_que_puede_hacer(self):
        """Recortar no puede volver a dejarla creyendo que no tiene manos."""
        prompt = VioletaAgent()._build_context()

        for tool in ("fs_read", "fs_write", "shell_run", "biblio_buscar"):
            self.assertIn(tool, prompt, f"ya no sabe que tiene {tool}")
        self.assertIn("[AGENTE]", prompt)

    def test_y_sigue_sabiendo_quien_es(self):
        prompt = VioletaAgent()._build_context()

        self.assertIn("Violeta", prompt)


if __name__ == "__main__":
    unittest.main()

"""El `<tool_call>` de Ornith no se enseña NI MIENTRAS SE ESCRIBE.

EL CASO — 13 de octubre de 2026. Alfa pidio «muestrame el INDICE.md» y,
mientras Violeta trabajaba, en su pantalla aparecio esto:

    <tool_call>
    <function=fs_read>
    <parameter=path>
    C:/AI/ESCARLATIA/INDICE.md
    </parameter>
    </function>
    </to

El dialecto crudo del modelo, a medio escribir.

YA SE QUITABA, PERO TARDE. `quitar_tool_calls_nativas()` existe desde el 21 de
septiembre y limpia la respuesta... en el camino SIN streaming. El chat en vivo
va soltando trozos segun llegan, y para cuando se limpia, Alfa ya lo ha visto.

Y EL MECANISMO YA ESTABA: `MARCAS_INVISIBLES` hace exactamente esto para
`[MEMORY:` y `[AGENTE]` --en cuanto asoman, se deja de enseñar--. Al dialecto
nativo no lo metio nadie en la lista. No habia que inventar nada, habia que
apuntarlo donde ya estaban los otros dos.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.agent import VioletaAgent


class LAS_MARCAS_QUE_NO_SE_ENSEÑAN(unittest.TestCase):

    def test_estan_las_dos_de_siempre(self):
        m = VioletaAgent.MARCAS_INVISIBLES

        self.assertIn("[MEMORY:", m)
        self.assertIn("[AGENTE]", m)

    def test_y_AHORA_tambien_el_dialecto_nativo(self):
        """Es lo que Alfa vio en pantalla el 13 de octubre."""
        m = VioletaAgent.MARCAS_INVISIBLES

        self.assertIn("<tool_call", m,
                      "el dialecto crudo del modelo sigue saliendo en vivo")

    def test_tambien_la_forma_sin_tool_call(self):
        """Ornith a veces abre directamente por `<function=`, sin el envoltorio.
        Lo trae el registro del 21 de septiembre."""
        self.assertIn("<function=", VioletaAgent.MARCAS_INVISIBLES)

    def test_ninguna_marca_esta_vacia(self):
        """Una cadena vacia la encuentra `find()` en la posicion 0 y cortaria
        la respuesta entera: Violeta se quedaria muda en el chat en vivo."""
        for marca in VioletaAgent.MARCAS_INVISIBLES:
            with self.subTest(marca=marca):
                self.assertTrue(marca.strip())


if __name__ == "__main__":
    unittest.main(verbosity=2)

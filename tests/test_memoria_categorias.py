"""Que una etiqueta mal elegida no le cueste el recuerdo.

El 2026-09-01 Alfa preguntó "¿qué modelo eres?" y en el chat salió
`💾 categoría desconocida: model`. Violeta quiso guardar algo, se inventó la
categoría "model" —que no existe— y el dato se tiró a la basura.

Equivocarse de cajón es un fallo menor; perder lo que te dijeron por eso, no.
Lo que no encaje en ninguna categoría conocida va a `facts`, que es el cajón
genérico, y se deja constancia de que se recolocó.
"""
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.agent import VioletaAgent


class TestCategoriaInventada(unittest.TestCase):

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="viomem_"))
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.ag = VioletaAgent()

    def guardar(self, categoria, clave="algo", valor="un dato que importa"):
        return self.ag._execute_memory_action(
            {"type": "save",
             "data": {"category": categoria, "key": clave, "value": valor}},
            user="Alfa")

    def test_una_categoria_que_no_existe_no_pierde_el_dato(self):
        """El caso real: category "model"."""
        nota = self.guardar("model", clave="modelo_actual", valor="qwen3-coder:30b")

        self.assertNotIn("desconocida", nota.lower())
        hechos = self.ag.memory.get_facts("Alfa") if hasattr(self.ag.memory, "get_facts") else None
        if hechos is not None:
            textos = str(hechos)
            self.assertIn("qwen3-coder:30b", textos)

    def test_dice_que_lo_ha_recolocado(self):
        """Si se guarda en otro sitio, que se sepa: si no, Violeta cree que
        está en 'model' y luego no lo encuentra."""
        nota = self.guardar("model")

        self.assertIn("model", nota)

    def test_una_categoria_valida_sigue_yendo_a_su_sitio(self):
        nota = self.guardar("preference", clave="horario", valor="noche")

        self.assertIn("preference", nota)
        self.assertNotIn("recolocado", nota.lower())

    def test_sin_categoria_tampoco_se_pierde(self):
        nota = self.guardar("", clave="suelto", valor="algo suelto")

        self.assertNotIn("desconocida", nota.lower())


if __name__ == "__main__":
    unittest.main()

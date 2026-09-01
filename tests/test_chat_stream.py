"""El chat también escribe delante de ti.

El efecto de máquina de escribir se hizo para el terminal agéntico, pero el
chat normal —que es donde Alfa habla con Violeta el 90% del tiempo— seguía
esperando la respuesta entera y soltándola de golpe.

EL DETALLE QUE COMPLICA ESTO
----------------------------
Violeta emite bloques invisibles al final de sus respuestas: [MEMORY:save]{...}
para guardar cosas, y [AGENTE]...[/AGENTE] para pedir herramientas. Si
transmitiéramos los fragmentos tal cual, Alfa vería esos bloques aparecer
letra a letra antes de que el backend los limpie.

Por eso el stream corta en cuanto huele el principio de un bloque: lo que va
detrás no se enseña, se procesa al final.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from tests.base import VioletaTestCase
from core.agent import VioletaAgent


class RouterQueTransmite:
    """Backend falso que suelta el texto por trozos, como hace el de verdad."""

    def __init__(self, trozos):
        self.trozos = list(trozos)
        self.active_model = "modelo-falso"
        self.active_backend = self

    def generate_stream(self, prompt, system="", temperature=0.7):
        for t in self.trozos:
            yield t

    def generate(self, prompt, system="", temperature=0.7, **kw):
        return {"success": True, "content": "".join(self.trozos),
                "model_used": self.active_model, "backend_used": "falso"}


class RouterSinStream:
    """Backend que no sabe transmitir: el chat debe funcionar igual."""

    def __init__(self, texto):
        self.texto = texto
        self.active_model = "modelo-lento"
        self.active_backend = object()

    def generate(self, prompt, system="", temperature=0.7, **kw):
        return {"success": True, "content": self.texto,
                "model_used": self.active_model, "backend_used": "falso"}


class BaseStream(VioletaTestCase):
    def agente(self, router):
        a = VioletaAgent()
        a.router = router
        return a

    def recoger(self, agente, mensaje="hola"):
        """Devuelve (fragmentos_visibles, resultado_final)."""
        fragmentos, final = [], None
        for ev in agente.chat_stream(mensaje):
            if ev["tipo"] == "texto":
                fragmentos.append(ev["fragmento"])
            elif ev["tipo"] == "fin":
                final = ev
        return fragmentos, final


class TestElTextoLlegaPorTrozos(BaseStream):

    def test_llegan_varios_fragmentos_no_uno_solo(self):
        a = self.agente(RouterQueTransmite(["Hola ", "Alfa", ", aquí ", "estoy."]))

        fragmentos, _ = self.recoger(a)

        self.assertGreater(len(fragmentos), 1)
        self.assertEqual("".join(fragmentos), "Hola Alfa, aquí estoy.")

    def test_al_final_llega_el_resultado_completo(self):
        a = self.agente(RouterQueTransmite(["Hola ", "Alfa"]))

        _, final = self.recoger(a)

        self.assertIsNotNone(final)
        self.assertTrue(final["success"])
        self.assertIn("Hola Alfa", final["content"])


class TestLosBloquesInvisiblesNoSeVen(BaseStream):

    def test_un_bloque_de_memoria_no_se_transmite(self):
        a = self.agente(RouterQueTransmite([
            "Claro, lo ", "guardo.", "\n[MEMORY:save] ",
            '{"category":"fact","key":"x","value":"y"}', " [/MEMORY]",
        ]))

        fragmentos, final = self.recoger(a)

        visible = "".join(fragmentos)
        self.assertNotIn("MEMORY", visible)
        self.assertIn("guardo", visible)
        self.assertNotIn("MEMORY", final["content"])

    def test_un_bloque_de_agente_tampoco(self):
        a = self.agente(RouterQueTransmite([
            "Voy a leerlo.", "\n[AGENTE] lee run.py [/AGENTE]",
        ]))

        fragmentos, _ = self.recoger(a)

        self.assertNotIn("AGENTE", "".join(fragmentos))

    def test_un_corchete_normal_si_se_ve(self):
        """No podemos cortar ante cualquier corchete: se comería texto legítimo."""
        a = self.agente(RouterQueTransmite(["El array ", "[1, 2, 3] ", "está bien."]))

        fragmentos, _ = self.recoger(a)

        self.assertIn("[1, 2, 3]", "".join(fragmentos))


class TestSinStreamTambienFunciona(BaseStream):

    def test_un_backend_que_no_transmite_devuelve_todo_de_una(self):
        a = self.agente(RouterSinStream("Respuesta entera de golpe."))

        fragmentos, final = self.recoger(a)

        self.assertEqual("".join(fragmentos), "Respuesta entera de golpe.")
        self.assertTrue(final["success"])


if __name__ == "__main__":
    unittest.main()

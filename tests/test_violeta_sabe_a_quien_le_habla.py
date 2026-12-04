"""Violeta le habla a quien tiene delante, no siempre a Alfa.

ALFA, 3 de diciembre de 2026: monta un laboratorio de IA en casa y su hija
entra a usar Violeta a diario como secretaria. O sea que por primera vez hay
una SEGUNDA persona.

EL PROBLEMA, medido ese mismo dia contra el codigo: **24 de las 40
descripciones de herramientas dicen «Alfa»**, y esas descripciones las lee el
modelo en cada vuelta. A su hija le hablaria de «el tablero de Alfa» y «la
biblioteca de Alfa». No es cosmetico: es lo primero que ve una usuaria nueva,
y le dice que esa maquina no es para ella.

Y LO QUE NO HABIA QUE HACER: un ajuste nuevo con el nombre. `core/memory.py`
YA tiene `set_user_name`, `get_user_name`, `get_all_users` y perfiles por
persona... y **nadie fuera de ese archivo los usa**. El nombre nunca llegaba
ni al prompt ni a las herramientas. Otra vez «la pieza esta construida y no
esta enchufada», que en este proyecto ya va por la vez diecisiete.

Asi que aqui no se construye maquinaria: se enchufa la que hay.
"""
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

from tests.base import VioletaTestCase  # noqa: E402


class VIOLETA_LE_HABLA_A_QUIEN_ESTA(VioletaTestCase):

    def herramientas(self):
        from core.agent_mode import herramientas_todas
        return herramientas_todas()

    def nombrar(self, nombre):
        from core.memory import Memory
        Memory().set_user_name(nombre)

    def test_si_la_usa_Michelle_no_le_habla_de_Alfa(self):
        """La prueba de fuego del 3-dic: una segunda persona delante."""
        self.nombrar("Michelle")

        culpables = [t["name"] for t in self.herramientas()
                     if "alfa" in t["description"].lower()]

        self.assertEqual(
            culpables, [],
            f"{len(culpables)} herramientas le hablan de Alfa a Michelle: "
            f"{culpables[:6]}")

    def test_y_la_nombra_a_ELLA(self):
        """No basta con borrar «Alfa»: la descripcion tiene que decir de quien
        es el tablero, o el modelo no sabe a nombre de quien apunta."""
        self.nombrar("Michelle")

        suyas = [t["name"] for t in self.herramientas()
                 if "Michelle" in t["description"]]

        self.assertGreaterEqual(
            len(suyas), 20,
            f"solo {len(suyas)} herramientas la nombran; el 3-dic habia 24 "
            f"que nombraban a Alfa, asi que no pueden salir menos de 20")

    def test_sin_nombre_puesto_sigue_siendo_Alfa(self):
        """Compatibilidad: la maquina de Alfa no cambia de comportamiento por
        esto. Si nadie se ha presentado, la de siempre."""
        suyas = [t["name"] for t in self.herramientas()
                 if "Alfa" in t["description"]]

        self.assertGreaterEqual(len(suyas), 20)

    def test_el_nombre_no_se_queda_pegado_de_una_llamada_a_otra(self):
        """Dos personas, la misma Violeta: si la lista se calcula una vez y se
        guarda, la segunda sigue viendo el nombre de la primera."""
        self.nombrar("Michelle")
        primera = [t for t in self.herramientas() if "Michelle" in t["description"]]
        self.assertTrue(primera, "no la nombro ni la primera vez")

        self.nombrar("Alfa")
        aun_michelle = [t["name"] for t in self.herramientas()
                        if "Michelle" in t["description"]]

        self.assertEqual(aun_michelle, [],
                         "la lista se quedo con el nombre anterior pegado")

    def test_no_queda_ninguna_marca_sin_sustituir(self):
        """Una descripcion que le llegue al modelo con `{usuario}` dentro es
        peor que una que diga Alfa: no significa nada."""
        self.nombrar("Michelle")

        texto = " ".join(t["description"] for t in self.herramientas())

        self.assertNotIn("{usuario}", texto)


class LA_PIEZA_QUE_YA_ESTABA_AHORA_ESTA_ENCHUFADA(VioletaTestCase):
    """`core/memory.py` ya sabia quien era el usuario. Lo que faltaba era que
    alguien se lo preguntara."""

    def test_memory_ya_sabia_el_nombre(self):
        from core.memory import Memory
        Memory().set_user_name("Michelle")

        self.assertEqual(Memory().get_user_name(), "Michelle")

    def test_y_ahora_las_herramientas_se_lo_preguntan(self):
        from core.agent_mode import a_quien_le_hablo
        from core.memory import Memory
        Memory().set_user_name("Michelle")

        self.assertEqual(a_quien_le_hablo(), "Michelle")

    def test_la_sustitucion_NO_puede_hacerse_con_format(self):
        """El riesgo real, probado directamente y no de rebote.

        Hoy ninguna descripcion lleva llaves --lo comprobe, mi primera version
        de esta prueba daba por hecho que si y era falso--. Pero el dia que
        alguien meta un ejemplo en JSON, `.format()` lanzaria KeyError y
        Violeta se quedaria sin esa herramienta sin decir por que. Con
        `.replace()` no pasa, y eso es lo que se fija aqui."""
        from core.agent_mode import _poner_el_nombre

        conllaves = 'Devuelve {"ok": true} a {usuario} y nada mas'

        self.assertEqual(
            _poner_el_nombre(conllaves, "Michelle"),
            'Devuelve {"ok": true} a Michelle y nada mas')

    def test_si_la_memoria_falla_no_se_queda_muda(self):
        """Una memoria rota no puede dejar a Violeta sin descripciones: son lo
        que le dice al modelo que existe cada herramienta."""
        from unittest.mock import patch
        from core.agent_mode import a_quien_le_hablo

        with patch("core.memory.Memory", side_effect=OSError("disco")):
            self.assertEqual(a_quien_le_hablo(), "Alfa")


if __name__ == "__main__":
    unittest.main(verbosity=2)

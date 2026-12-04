"""Quien pregunta se sabe en CADA peticion, no una vez para toda la casa.

LA SEGUNDA MITAD DE s2. La primera --3 de diciembre de 2026-- puso dueno a
cada chat y una cabecera `X-Violeta-Quien` que el navegador manda. Pero el
nombre que usan las 43 descripciones de herramientas seguia saliendo de
`memory.json`, que tiene UNO solo para toda la instalacion.

O sea que con Alfa y su hija contra la misma Violeta, el ultimo que se
presentara le cambiaba el nombre al otro. Las descripciones habrian dicho
«el tablero de Michelle» mientras contestaba a Alfa. Arreglar la mitad de
esto era peor que no arreglar nada, porque parece que funciona.

POR QUE UNA VARIABLE DE CONTEXTO Y NO UN ARGUMENTO: `herramientas_todas()`
se llama desde SIETE sitios --agent.py, agent_grammar.py, agent_prompt.py,
agent_mode.py en tres puntos, server.py-- y ninguno tiene a mano la peticion
HTTP. Pasar el nombre por todos esos sitios seria tocar siete archivos para
un dato que solo necesita el ultimo, y el dia que alguien anada el octavo se
le olvidara. Un `ContextVar` lo pone el middleware al entrar la peticion y lo
lee quien lo necesite, sin que nada por el medio se entere.

Y SE LIMPIA AL SALIR. Un `ContextVar` que no se resetea deja el nombre de la
peticion anterior colgando, que es exactamente el fallo que esto viene a
arreglar.
"""
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

from tests.base import VioletaTestCase  # noqa: E402


class EN_CADA_PETICION_SE_SABE_QUIEN(VioletaTestCase):

    def tearDown(self):
        from core import quien
        quien.olvidar()
        super().tearDown()

    def test_lo_que_fija_la_peticion_manda(self):
        from core import quien
        from core.agent_mode import a_quien_le_hablo
        from core.memory import Memory
        Memory().set_user_name("Alfa")

        quien.fijar("Michelle")

        self.assertEqual(a_quien_le_hablo(), "Michelle")

    def test_si_la_peticion_no_dice_nada_vale_el_de_la_memoria(self):
        """Una instalacion de una sola persona no cambia de comportamiento."""
        from core.agent_mode import a_quien_le_hablo
        from core.memory import Memory
        Memory().set_user_name("Alfa")

        self.assertEqual(a_quien_le_hablo(), "Alfa")

    def test_y_si_no_hay_nada_de_nada_tampoco_se_rompe(self):
        from core.agent_mode import a_quien_le_hablo

        self.assertTrue(a_quien_le_hablo())

    def test_las_descripciones_cambian_con_quien_pregunta(self):
        """Lo que de verdad importa: lo que lee el modelo."""
        from core import quien
        from core.agent_mode import herramientas_todas
        from core.memory import Memory
        Memory().set_user_name("Alfa")

        quien.fijar("Michelle")
        suyas = [t for t in herramientas_todas() if "Michelle" in t["description"]]

        self.assertGreaterEqual(len(suyas), 20)

    def test_el_nombre_NO_se_queda_colgando_para_la_siguiente(self):
        """El fallo que esto viene a arreglar, cometido por nosotros."""
        from core import quien
        from core.agent_mode import a_quien_le_hablo
        from core.memory import Memory
        Memory().set_user_name("Alfa")

        quien.fijar("Michelle")
        quien.olvidar()

        self.assertEqual(a_quien_le_hablo(), "Alfa")

    def test_un_nombre_vacio_no_cuenta_como_nombre(self):
        """La cabecera puede llegar vacia. Vacio no es «se llama cadena
        vacia»: es «no lo dijo»."""
        from core import quien
        from core.agent_mode import a_quien_le_hablo
        from core.memory import Memory
        Memory().set_user_name("Alfa")

        quien.fijar("   ")

        self.assertEqual(a_quien_le_hablo(), "Alfa")


class Y_EL_MIDDLEWARE_LO_PONE_SOLO(VioletaTestCase):
    """De nada sirve la variable si nadie la rellena al entrar la peticion."""

    def cliente(self):
        from fastapi.testclient import TestClient
        import server
        from core.sessions import SessionManager
        server.agent.sessions = SessionManager()
        return TestClient(server.app), server

    def test_la_cabecera_llega_hasta_las_herramientas(self):
        c, server = self.cliente()
        from core.memory import Memory
        Memory().set_user_name("Alfa")

        r = c.get("/api/health", headers={"X-Violeta-Quien": "Michelle"})
        self.assertEqual(r.status_code, 200)

        # Y fuera de la peticion, el nombre NO se quedo puesto.
        from core.agent_mode import a_quien_le_hablo
        self.assertEqual(a_quien_le_hablo(), "Alfa")

    def test_el_middleware_esta_declarado(self):
        """Guarda del enchufe: si alguien lo quita, la variable se queda
        siempre vacia y todo vuelve al nombre global sin avisar."""
        servidor = (RAIZ / "server.py").read_text(encoding="utf-8")

        # `assertIn` sobre server.py vuelca los CIEN KILOBYTES del archivo al
        # fallar, para decir que falta una palabra. Lo aprendi escribiendo
        # esta misma prueba.
        self.assertTrue("middleware" in servidor,
                        "server.py no declara ningun middleware")
        self.assertTrue("quien.fijar" in servidor,
                        "el middleware no fija quien hace la peticion")


if __name__ == "__main__":
    unittest.main(verbosity=2)

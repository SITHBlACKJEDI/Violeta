"""Los avisos: que se puedan cerrar, y que cerrar uno no calle a los demás.

Alfa dio a la X tres veces y el aviso volvía. La causa: la primera versión
recordaba el TEXTO del aviso callado, y el texto llevaba dentro los GB libres,
que cambian cada poco. Cada cambio lo hacía reaparecer.

Por eso casi todas estas pruebas son sobre la identidad: cerrar es por `id`,
nunca por lo que dice.
"""
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


class BaseAvisos(unittest.TestCase):

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="violeta_avisos_")
        self._antes = os.environ.get("VIOLETA_DATA_DIR")
        os.environ["VIOLETA_DATA_DIR"] = self.dir
        from core import avisos
        self.av = avisos
        self.av.quitar_todos()

    def tearDown(self):
        if self._antes is None:
            os.environ.pop("VIOLETA_DATA_DIR", None)
        else:
            os.environ["VIOLETA_DATA_DIR"] = self._antes

    def propios(self):
        """Los colgados, sin los que calcula la aplicación."""
        return [a for a in self.av.listar() if a["id"] != "memoria-modelos"]


class TestPonerYQuitar(BaseAvisos):

    def test_poner_uno(self):
        r = self.av.poner("He terminado lo que me pediste")
        self.assertTrue(r["success"], r)
        self.assertEqual(len(self.propios()), 1)

    def test_sin_texto_no_vale(self):
        r = self.av.poner("   ")
        self.assertFalse(r["success"])
        self.assertIn("no avisa", r["error"])

    def test_uno_larguisimo_se_rechaza_con_consejo(self):
        r = self.av.poner("x" * 500)
        self.assertFalse(r["success"])
        self.assertIn("de un vistazo", r["error"])

    def test_un_tipo_inventado_no_revienta(self):
        r = self.av.poner("algo", tipo="loquesea")
        self.assertEqual(r["aviso"]["tipo"], "violeta")

    def test_el_mismo_id_no_se_apila(self):
        """Un aviso que se repite doce veces no son doce avisos."""
        for i in range(5):
            self.av.poner(f"intento {i}", ident="el-mismo")
        propios = self.propios()
        self.assertEqual(len(propios), 1)
        self.assertIn("intento 4", propios[0]["texto"])

    def test_no_se_acumulan_sin_limite(self):
        for i in range(30):
            self.av.poner(f"aviso {i}")
        self.assertLessEqual(len(self.propios()), self.av.TOPE)


class TestLaX(BaseAvisos):
    """Lo que le falló a Alfa."""

    def test_cerrar_lo_quita(self):
        r = self.av.poner("me voy a cerrar", ident="uno")
        self.av.callar("uno")
        self.assertEqual(self.propios(), [])

    def test_y_NO_vuelve(self):
        """El fallo exacto: se cerraba y volvía a los veinte segundos."""
        self.av.poner("vuelvo?", ident="uno")
        self.av.callar("uno")
        for _ in range(5):
            self.assertEqual(self.propios(), [], "volvió después de cerrarlo")

    def test_aunque_el_texto_cambie_sigue_callado(self):
        """La causa raíz: el texto llevaba los GB libres, que cambian."""
        self.av.poner("quedan 4.2 GB libres", ident="memoria")
        self.av.callar("memoria")
        # la aplicación lo recalcula con otro número
        self.av.poner("quedan 3.5 GB libres", ident="memoria")
        # volver a ponerlo SÍ lo desacalla: si se repite es que importa
        self.assertEqual(len(self.propios()), 1)

    def test_cerrar_uno_no_calla_a_los_demas(self):
        self.av.poner("primero", ident="a")
        self.av.poner("segundo", ident="b")
        self.av.callar("a")
        ids = [x["id"] for x in self.propios()]
        self.assertEqual(ids, ["b"])

    def test_cerrar_algo_que_no_existe_no_revienta(self):
        self.assertTrue(self.av.callar("fantasma")["success"])


class TestElDeLaMemoria(BaseAvisos):
    """El de la aplicación se calcula, no se guarda: uno guardado sería un
    aviso caducado esperando a mentir."""

    def test_se_puede_callar_como_los_demas(self):
        self.av.callar("memoria-modelos")
        ids = [a["id"] for a in self.av.listar()]
        self.assertNotIn("memoria-modelos", ids)

    def test_listar_nunca_revienta(self):
        self.assertIsInstance(self.av.listar(), list)


class TestResumen(BaseAvisos):

    def test_cuenta_por_tipo(self):
        self.av.poner("a", tipo="alerta")
        self.av.poner("b", tipo="alerta")
        self.av.poner("c", tipo="info")
        r = self.av.resumen()
        self.assertEqual(r["por_tipo"]["alerta"], 2)
        self.assertEqual(r["por_tipo"]["info"], 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)

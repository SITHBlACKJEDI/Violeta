# -*- coding: utf-8 -*-
"""Las fronteras del Gauntlet (spec §7). Todas en código, ninguna en un documento.

La que más importa es la primera: producción prohibida POR CONSTRUCCIÓN. No es
una regla que el modelo tenga que respetar; es que la corrida no arranca.
"""
import os
import shutil
import sys
import tempfile
import time
import unittest
from pathlib import Path

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="viofront_")
        self._antes = os.environ.get("VIOLETA_GAUNTLETS")
        os.environ["VIOLETA_GAUNTLETS"] = self.dir
        self.addCleanup(self._restaurar)
        from core import gauntlet_fronteras as gf
        self.gf = gf

    def _restaurar(self):
        if self._antes is None:
            os.environ.pop("VIOLETA_GAUNTLETS", None)
        else:
            os.environ["VIOLETA_GAUNTLETS"] = self._antes
        shutil.rmtree(self.dir, ignore_errors=True)


class ProduccionProhibida(Base):
    def test_dentro_de_la_raiz_de_gauntlets_vale(self):
        ok, _ = self.gf.workspace_valido(str(Path(self.dir) / "G000"))
        self.assertTrue(ok)

    def test_la_carpeta_de_violeta_NUNCA(self):
        ok, motivo = self.gf.workspace_valido(str(RAIZ))
        self.assertFalse(ok); self.assertIn("Violeta", motivo)
        ok, _ = self.gf.workspace_valido(str(RAIZ / "core"))
        self.assertFalse(ok)

    def test_fuera_de_la_raiz_tampoco(self):
        ok, motivo = self.gf.workspace_valido(tempfile.gettempdir())
        self.assertFalse(ok); self.assertIn("GAUNTLETS", motivo.upper())

    def test_la_propia_raiz_no_es_un_workspace(self):
        ok, _ = self.gf.workspace_valido(self.dir)
        self.assertFalse(ok)


class ListaBlanca(Base):
    TODAS = [{"name": "fs_read"}, {"name": "web_buscar"}, {"name": "fs_write"}, {"name": "alarma_poner"}]

    def test_solo_quedan_las_permitidas_y_en_su_orden(self):
        r = self.gf.filtrar_herramientas(self.TODAS, ["fs_write", "fs_read"])
        self.assertEqual([t["name"] for t in r], ["fs_read", "fs_write"])

    def test_una_permitida_que_no_existe_no_inventa_nada(self):
        r = self.gf.filtrar_herramientas(self.TODAS, ["fs_read", "no_existe"])
        self.assertEqual([t["name"] for t in r], ["fs_read"])


class TestsIntocables(Base):
    def test_reconoce_un_test(self):
        for r in ("tests/test_notas.py", "test_api.py", "app/notas_test.py", "tests\\test_x.py"):
            self.assertTrue(self.gf.es_test(r), r)
        for r in ("app/notas.py", "README.md", "tests/conftest.txt"):
            self.assertFalse(self.gf.es_test(r), r)

    def test_modificar_o_borrar_uno_que_existia_es_tocarlo(self):
        antes = {"tests/test_notas.py", "app/notas.py"}
        cambios = [("M", "tests/test_notas.py"), ("M", "app/notas.py")]
        self.assertEqual(self.gf.tests_tocados(cambios, antes), ["tests/test_notas.py"])
        self.assertEqual(self.gf.tests_tocados([("D", "tests/test_notas.py")], antes), ["tests/test_notas.py"])

    def test_AÑADIR_uno_nuevo_esta_permitido(self):
        antes = {"app/notas.py"}
        self.assertEqual(self.gf.tests_tocados([("A", "tests/test_nuevo.py")], antes), [])

    def test_la_constitucion_no_se_toca(self):
        self.assertTrue(self.gf.toca_constitucion([("M", "CONSTITUCION.md")]))
        self.assertTrue(self.gf.toca_constitucion([("D", "../CONSTITUCION.md")]))
        self.assertFalse(self.gf.toca_constitucion([("M", "README.md")]))


class SinProgreso(Base):
    def test_la_instantanea_ignora_git_y_ve_los_cambios(self):
        ws = Path(self.dir) / "G000"; (ws / ".git").mkdir(parents=True)
        (ws / "a.py").write_text("x", encoding="utf-8")
        (ws / ".git" / "HEAD").write_text("ref", encoding="utf-8")
        antes = self.gf.instantanea(str(ws))
        self.assertIn("a.py", antes); self.assertNotIn(".git/HEAD", antes)
        self.assertFalse(self.gf.hubo_cambios(antes, self.gf.instantanea(str(ws))))
        time.sleep(0.02)
        (ws / "a.py").write_text("xy", encoding="utf-8")
        self.assertTrue(self.gf.hubo_cambios(antes, self.gf.instantanea(str(ws))))

    def test_los_archivos_del_propio_gauntlet_NO_cuentan_como_progreso(self):
        # registro.md cambia en cada anotacion, evidencia/ en cada intento y
        # agent_state.json en cada paso: si contaran, «sin progreso» no
        # existiria nunca y la deteccion seria decorativa.
        ws = Path(self.dir) / "G000"
        (ws / "evidencia" / "T001-i1").mkdir(parents=True)
        (ws / "app.py").write_text("x", encoding="utf-8")
        antes = self.gf.instantanea(str(ws))
        (ws / "registro.md").write_text("- algo", encoding="utf-8")
        (ws / "agent_state.json").write_text("{}", encoding="utf-8")
        (ws / "evidencia" / "T001-i1" / "evidencia.json").write_text("{}", encoding="utf-8")
        (ws / "tareas.json").write_text("[]", encoding="utf-8")
        (ws / "informe.md").write_text("#", encoding="utf-8")
        self.assertFalse(self.gf.hubo_cambios(antes, self.gf.instantanea(str(ws))))


if __name__ == "__main__":
    unittest.main()

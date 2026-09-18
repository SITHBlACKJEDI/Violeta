# -*- coding: utf-8 -*-
"""PASS sólo con evidencia. Spec §5 (Evidencia) y §7.4.

La regla de Korian para el crítico, en código: no «creo que funciona» sino
código de salida, conteos y un diff. Y `verificada` la pone esto, no el modelo.
"""
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

APP_OK = "def suma(a, b):\n    return a + b\n"
TEST_OK = "from app import suma\n\ndef test_suma():\n    assert suma(2, 2) == 4\n"
TEST_UNIT_OK = ("import unittest\nfrom app import suma\n\nclass T(unittest.TestCase):\n"
                "    def test_suma(self):\n        self.assertEqual(suma(2, 2), 4)\n")
TEST_MAL = "from app import suma\n\ndef test_suma():\n    assert suma(2, 2) == 5\n"


def _hay(modulo):
    try:
        __import__(modulo)
        return True
    except ImportError:
        return False


class Base(unittest.TestCase):
    def setUp(self):
        self.ws = Path(tempfile.mkdtemp(prefix="vioverif_"))
        self.addCleanup(shutil.rmtree, self.ws, True)
        from core import gauntlet_verificar as gv
        self.gv = gv
        (self.ws / "app.py").write_text(APP_OK, encoding="utf-8")


class Parsear(unittest.TestCase):
    def test_pytest(self):
        from core.gauntlet_verificar import parsear_pytest
        self.assertEqual(parsear_pytest("....\n7 passed in 0.12s\n"),
                         {"pasados": 7, "fallados": 0, "errores": 0})
        self.assertEqual(parsear_pytest("1 failed, 6 passed, 2 errors in 0.3s"),
                         {"pasados": 6, "fallados": 1, "errores": 2})
        self.assertEqual(parsear_pytest("no tests ran in 0.01s"),
                         {"pasados": 0, "fallados": 0, "errores": 0})

    def test_unittest(self):
        from core.gauntlet_verificar import parsear_unittest
        self.assertEqual(parsear_unittest("Ran 7 tests in 0.1s\n\nOK\n"),
                         {"pasados": 7, "fallados": 0, "errores": 0})
        self.assertEqual(parsear_unittest("Ran 7 tests in 0.1s\n\nFAILED (failures=1, errors=2)\n"),
                         {"pasados": 4, "fallados": 1, "errores": 2})


class Suite(Base):
    def test_sin_tests_no_es_un_fallo_pero_se_dice(self):
        r = self.gv.correr_suite(str(self.ws))
        self.assertEqual(r["codigo_salida"], 0)
        self.assertTrue(r.get("sin_tests"))

    def test_una_suite_que_pasa(self):
        (self.ws / ("test_app.py" if _hay("pytest") else "test_app_unit.py")).write_text(
            TEST_OK if _hay("pytest") else TEST_UNIT_OK, encoding="utf-8")
        r = self.gv.correr_suite(str(self.ws))
        self.assertEqual(r["codigo_salida"], 0)
        self.assertEqual(r["pasados"], 1)
        self.assertEqual(r["fallados"], 0)

    def test_una_suite_que_falla(self):
        if not _hay("pytest"):
            self.skipTest("sin pytest en esta maquina; la de unittest cubre el parseo")
        (self.ws / "test_app.py").write_text(TEST_MAL, encoding="utf-8")
        r = self.gv.correr_suite(str(self.ws))
        self.assertNotEqual(r["codigo_salida"], 0)
        self.assertEqual(r["fallados"], 1)


class Git(Base):
    def test_asegurar_crea_el_repo_y_el_primer_commit(self):
        self.gv.asegurar_git(str(self.ws))
        self.assertTrue((self.ws / ".git").is_dir())
        self.assertEqual(self.gv.cambios_pendientes(str(self.ws)), [])
        self.assertIn("app.py", self.gv.archivos_versionados(str(self.ws)))

    def test_checkpoint_guarda_y_devuelve_el_hash(self):
        self.gv.asegurar_git(str(self.ws))
        (self.ws / "nuevo.py").write_text("x = 1\n", encoding="utf-8")
        self.assertEqual(self.gv.cambios_pendientes(str(self.ws)), [("?", "nuevo.py")])
        h = self.gv.checkpoint(str(self.ws), "T001: nuevo")
        self.assertTrue(len(h) >= 7)
        self.assertEqual(self.gv.cambios_pendientes(str(self.ws)), [])
        self.assertEqual(self.gv.checkpoint(str(self.ws), "nada"), "")

    def test_el_repo_del_workspace_IGNORA_los_archivos_del_gauntlet(self):
        # registro.md, evidencia/ y agent_state.json cambian a cada paso. Si
        # git los viera, cada checkpoint arrastraria ruido y «cambios
        # pendientes» nunca estaria vacio.
        self.gv.asegurar_git(str(self.ws))
        ign = (self.ws / ".gitignore").read_text(encoding="utf-8")
        for n in ("registro.md", "evidencia/", "agent_state.json", "informe.md", "tareas.json"):
            self.assertIn(n, ign, n)
        (self.ws / "registro.md").write_text("- x", encoding="utf-8")
        (self.ws / "agent_state.json").write_text("{}", encoding="utf-8")
        self.assertEqual(self.gv.cambios_pendientes(str(self.ws)), [])

    def test_descartar_vuelve_al_ultimo_checkpoint(self):
        self.gv.asegurar_git(str(self.ws))
        (self.ws / "app.py").write_text("roto", encoding="utf-8")
        (self.ws / "basura.py").write_text("", encoding="utf-8")
        self.gv.descartar_cambios(str(self.ws))
        self.assertEqual((self.ws / "app.py").read_text(encoding="utf-8"), APP_OK)
        self.assertFalse((self.ws / "basura.py").exists())


class Evidencia(Base):
    def test_pass_solo_con_todo_en_orden(self):
        self.gv.asegurar_git(str(self.ws))
        ev = self.gv.evidencia(str(self.ws), "T001", 1)
        self.assertTrue(ev["pass_"])
        self.assertEqual(ev["diff"]["archivos"], 0)
        self.assertIn("cuando", ev)

    def test_tocar_un_test_existente_es_FAIL_aunque_la_suite_pase(self):
        nombre = "test_app.py" if _hay("pytest") else "test_app_unit.py"
        texto = TEST_OK if _hay("pytest") else TEST_UNIT_OK
        (self.ws / nombre).write_text(texto, encoding="utf-8")
        self.gv.asegurar_git(str(self.ws))
        antes = self.gv.archivos_versionados(str(self.ws))
        (self.ws / nombre).write_text(texto + "\n# tocado\n", encoding="utf-8")
        ev = self.gv.evidencia(str(self.ws), "T001", 1, existentes_antes=antes)
        self.assertEqual(ev["codigo_salida"], 0)
        self.assertFalse(ev["pass_"])
        self.assertEqual(ev["diff"]["toca_tests_existentes"], [nombre])

    def test_el_humo_que_no_contesta_es_FAIL(self):
        self.gv.asegurar_git(str(self.ws))
        with mock.patch("core.gauntlet_verificar.humo",
                        return_value={"comando": "GET http://127.0.0.1:1/x", "estado": 0}):
            ev = self.gv.evidencia(str(self.ws), "T001", 1, humo_url="http://127.0.0.1:1/x")
        self.assertFalse(ev["pass_"])
        self.assertEqual(ev["humo"]["estado"], 0)


if __name__ == "__main__":
    unittest.main()

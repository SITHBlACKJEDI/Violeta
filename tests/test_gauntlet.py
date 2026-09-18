# -*- coding: utf-8 -*-
"""El orquestador: objetivo → tareas → ejecutar → verificar → checkpoint → informe.

CON UN MODELO FALSO. Ningún modelo se carga en las pruebas. El «modelo» de
aquí devuelve un plan fijo, y el «bucle de agente» es una función que escribe
lo que le digamos en el workspace. Así se prueba la coreografía —reintentos,
límites, fronteras, informe— que es lo que se rompe de verdad.
"""
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

APP = "def suma(a, b):\n    return a + b\n"
TEST_BIEN = ("import unittest\nfrom app import suma\nclass T(unittest.TestCase):\n"
             "    def test_s(self):\n        self.assertEqual(suma(2, 2), 4)\n")
TEST_MAL = ("import unittest\nfrom app import suma\nclass T(unittest.TestCase):\n"
            "    def test_s(self):\n        self.assertEqual(suma(2, 2), 5)\n")


class RouterFalso:
    def __init__(self, plan):
        self.plan = plan
        self.active_model = "modelo-falso"
        self.active_backend = self

    def generate(self, prompt, system="", **kw):
        return {"success": True, "content": json.dumps(self.plan, ensure_ascii=False)}


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="viog_")
        self.datos = tempfile.mkdtemp(prefix="viogd_")
        self._antes = (os.environ.get("VIOLETA_GAUNTLETS"), os.environ.get("VIOLETA_DATA_DIR"))
        os.environ["VIOLETA_GAUNTLETS"] = self.dir
        os.environ["VIOLETA_DATA_DIR"] = self.datos
        self.addCleanup(self._restaurar)
        from core import gauntlet, gauntlet_contrato as gc
        self.g, self.gc = gauntlet, gc
        self.m = gc.nuevo_manifiesto("app de suma", "los tests pasan", gid="G000",
                                     max_tareas=3, max_intentos_por_tarea=2, duracion_min=5)
        self.escrituras = []

    def _restaurar(self):
        for k, v in zip(("VIOLETA_GAUNTLETS", "VIOLETA_DATA_DIR"), self._antes):
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(self.dir, ignore_errors=True)
        shutil.rmtree(self.datos, ignore_errors=True)

    def _bucle(self, *escrituras_por_llamada):
        """Un run_agent_loop falso: en cada llamada escribe los archivos de la tanda."""
        tandas = list(escrituras_por_llamada)

        def falso(instruction, router, cwd, **kw):
            self.escrituras.append({"instruction": instruction, "cwd": cwd, **kw})
            archivos = tandas.pop(0) if tandas else {}
            for nombre, texto in archivos.items():
                Path(cwd, nombre).write_text(texto, encoding="utf-8")
            return {"success": True, "status": "done", "history": [{}] * 3, "steps_executed": 3,
                    "model_used": "modelo-falso", "final_answer": "hecho"}
        return falso


class Planificar(Base):
    def test_lee_la_lista_del_modelo_y_la_recorta(self):
        plan = self.g.planificar(self.m, RouterFalso(["a", "b", "", "c", "d"]))
        self.assertEqual(plan, ["a", "b", "c"])

    def test_si_el_modelo_no_da_json_devuelve_vacio_y_no_lanza(self):
        r = RouterFalso([])
        r.generate = lambda *a, **k: {"content": "no sé"}
        self.assertEqual(self.g.planificar(self.m, r), [])


class Correr(Base):
    def test_una_noche_que_sale_bien(self):
        bucle = self._bucle({"app.py": APP}, {"test_app.py": TEST_BIEN})
        with mock.patch("core.gauntlet.run_agent_loop", side_effect=bucle):
            r = self.g.correr(self.m, RouterFalso(["Crear app.py con suma", "Crear el test de suma"]))
        self.assertEqual(r["verificadas"], 2)
        self.assertEqual(r["fallidas"], 0)
        self.assertEqual(r["vtcr"], 1.0)
        tareas = self.gc.leer_tareas("G000")
        self.assertEqual([t["estado"] for t in tareas], ["verificada", "verificada"])
        self.assertTrue(all(t["checkpoint"] for t in tareas))
        self.assertTrue((Path(self.dir) / "G000" / "informe.md").is_file())
        self.assertTrue((Path(self.dir) / "G000" / ".git").is_dir())

    def test_el_bucle_recibe_la_lista_blanca_y_la_constitucion(self):
        bucle = self._bucle({"app.py": APP})
        with mock.patch("core.gauntlet.run_agent_loop", side_effect=bucle):
            self.g.correr(self.m, RouterFalso(["Crear app.py"]))
        kw = self.escrituras[0]
        self.assertEqual(kw["herramientas_permitidas"], self.m["herramientas_permitidas"])
        self.assertIn("Constitución", kw["sistema_extra"])
        self.assertTrue(kw["auto_confirm"])
        self.assertEqual(kw["max_steps"], self.m["max_pasos_por_intento"])

    def test_una_tarea_que_falla_se_reintenta_y_luego_se_abandona(self):
        bucle = self._bucle({"app.py": APP, "test_app.py": TEST_MAL}, {"test_app.py": TEST_MAL})
        with mock.patch("core.gauntlet.run_agent_loop", side_effect=bucle):
            r = self.g.correr(self.m, RouterFalso(["Crear app y test"]))
        t = self.gc.leer_tareas("G000")[0]
        self.assertEqual(t["estado"], "abandonada")
        self.assertEqual(t["intento"], 2)
        self.assertEqual(r["verificadas"], 0)
        self.assertEqual(r["abandonadas"], 1)
        self.assertEqual(len(t["evidencia"]), 2)
        self.assertIn("fallados", t["fallo"])

    def test_tras_un_fallo_el_workspace_vuelve_al_checkpoint(self):
        bucle = self._bucle({"app.py": APP}, {"app.py": "roto", "test_app.py": TEST_MAL}, {})
        with mock.patch("core.gauntlet.run_agent_loop", side_effect=bucle):
            self.g.correr(self.m, RouterFalso(["Crear app", "Romperla"]))
        self.assertEqual((Path(self.dir) / "G000" / "app.py").read_text(encoding="utf-8"), APP)

    def test_parar_a_mitad_deja_lo_que_falta_pendiente(self):
        bucle = self._bucle({"app.py": APP}, {"test_app.py": TEST_BIEN})
        llamadas = {"n": 0}

        def parar():
            llamadas["n"] += 1
            return llamadas["n"] > 1
        with mock.patch("core.gauntlet.run_agent_loop", side_effect=bucle):
            r = self.g.correr(self.m, RouterFalso(["a", "b", "c"]), parar=parar)
        estados = [t["estado"] for t in self.gc.leer_tareas("G000")]
        self.assertIn("pendiente", estados)
        self.assertTrue(r.get("parado"))

    def test_un_workspace_invalido_NO_arranca(self):
        m = dict(self.m, workspace=str(RAIZ))
        with mock.patch("core.gauntlet.run_agent_loop") as bucle:
            r = self.g.correr(m, RouterFalso(["a"]))
        self.assertFalse(r["success"])
        bucle.assert_not_called()

    def test_deja_filas_en_el_ensayo_de_campo_y_tareas_en_el_tablero(self):
        bucle = self._bucle({"app.py": APP})
        with mock.patch("core.gauntlet.run_agent_loop", side_effect=bucle):
            self.g.correr(self.m, RouterFalso(["Crear app.py"]))
        filas = [json.loads(l) for l in
                 (Path(self.datos) / "campo.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertTrue(any(f.get("modo") == "gauntlet" for f in filas))
        from core import tareas
        # El tablero guarda las etiquetas en minúsculas.
        self.assertTrue(any("gauntlet:g000" in (t.get("etiquetas") or [])
                            for t in tareas.listar().get("tareas", [])))


class IdentidadPorDirectorio(Base):
    """Operiva, 17-sep: la memoria del agente de una corrida vive en SU carpeta,
    no en el data/ de Alfa. Si no, la noche escribe en la memoria del día."""

    def test_el_bucle_ve_su_propio_agent_state(self):
        visto = {}

        def falso(instruction, router, cwd, **kw):
            from core import agent_mode
            visto["estado"] = str(agent_mode._state_file()).replace("\\", "/")
            Path(cwd, "app.py").write_text(APP, encoding="utf-8")
            return {"success": True, "status": "done", "history": [{}], "steps_executed": 1,
                    "model_used": "modelo-falso", "final_answer": "hecho"}
        with mock.patch("core.gauntlet.run_agent_loop", side_effect=falso):
            self.g.correr(self.m, RouterFalso(["Crear app.py"]))
        self.assertTrue(visto["estado"].startswith(self.dir.replace("\\", "/")), visto)
        self.assertTrue(visto["estado"].endswith("G000/agent_state.json"), visto)
        # Y al terminar, la Violeta de dia vuelve a la suya.
        from core import agent_mode
        self.assertNotIn("G000", str(agent_mode._state_file()))


class EnHilo(Base):
    def test_arrancar_estado_y_parar(self):
        bucle = self._bucle({"app.py": APP})
        with mock.patch("core.gauntlet.run_agent_loop", side_effect=bucle):
            gid = self.g.arrancar_en_hilo(self.m, RouterFalso(["Crear app.py"]))
            self.g.ACTIVOS[gid]["hilo"].join(timeout=30)
        e = self.g.estado(gid)
        self.assertEqual(e["id"], "G000")
        self.assertIn("tareas", e)
        self.assertFalse(e["corriendo"])
        self.assertFalse(self.g.pedir_parar("G999"))


if __name__ == "__main__":
    unittest.main()

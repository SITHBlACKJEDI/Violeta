# -*- coding: utf-8 -*-
"""Los tres endpoints del Gauntlet y el comando del terminal."""
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="viogapi_")
        self.datos = tempfile.mkdtemp(prefix="viogapid_")
        self._antes = (os.environ.get("VIOLETA_GAUNTLETS"), os.environ.get("VIOLETA_DATA_DIR"))
        os.environ["VIOLETA_GAUNTLETS"] = self.dir
        os.environ["VIOLETA_DATA_DIR"] = self.datos
        self.addCleanup(self._restaurar)
        from fastapi.testclient import TestClient
        import server
        self.c = TestClient(server.app)

    def _restaurar(self):
        for k, v in zip(("VIOLETA_GAUNTLETS", "VIOLETA_DATA_DIR"), self._antes):
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(self.dir, ignore_errors=True)
        shutil.rmtree(self.datos, ignore_errors=True)


class Endpoints(Base):
    def test_arrancar_devuelve_el_id_y_no_bloquea(self):
        with mock.patch("core.gauntlet.arrancar_en_hilo", return_value="G000") as arr:
            r = self.c.post("/api/gauntlet", json={"objetivo": "app de notas",
                                                   "liston": "tests pasan", "duracion_min": 30})
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["id"], "G000")
        m = arr.call_args[0][0]
        self.assertEqual(m["duracion_min"], 30)
        self.assertFalse(m["produccion"])

    def test_sin_liston_es_un_400_con_motivo(self):
        r = self.c.post("/api/gauntlet", json={"objetivo": "algo", "liston": ""})
        self.assertEqual(r.status_code, 400)
        self.assertIn("list", r.json()["detail"].lower())

    def test_estado_de_uno_que_no_existe(self):
        r = self.c.get("/api/gauntlet/G777").json()
        self.assertFalse(r["existe"])

    def test_parar_uno_que_no_corre(self):
        self.assertFalse(self.c.post("/api/gauntlet/G777/parar").json()["success"])

    def test_la_lista(self):
        from core import gauntlet_contrato as gc
        gc.guardar_manifiesto(gc.nuevo_manifiesto("a", "b", gid="G000"))
        r = self.c.get("/api/gauntlet").json()
        self.assertEqual([g["id"] for g in r["gauntlets"]], ["G000"])


class ElTerminal(unittest.TestCase):
    def test_hay_comando_gauntlet_y_estado(self):
        js = (RAIZ / "ui" / "js" / "app.js").read_text(encoding="utf-8")
        self.assertIn("'/gauntlet'", js)
        self.assertIn("'/gauntlet-estado'", js)
        self.assertIn("/api/gauntlet", js)

    def test_el_tablero_general_oculta_las_del_gauntlet(self):
        js = (RAIZ / "ui" / "js" / "tareas.js").read_text(encoding="utf-8")
        self.assertIn("gauntlet:", js)


if __name__ == "__main__":
    unittest.main()

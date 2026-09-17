# -*- coding: utf-8 -*-
"""Los ajustes del motor, tocables desde Config y con instrucciones.

Alfa, 17 de septiembre de 2026: «si puedes poner botones de configuración para
los techos que se puedan configurar manualmente, hazlo. Todo tiene que poder
ser personalizable pero que sea intuitivo, que tenga instrucciones».

Tres números y su explicación, en una pestaña «Motor» al lado de «Identidad» y
«Carpetas». El presupuesto del servidor, al cambiarlo, se escribe en el preset
de CADA modelo de llama.cpp (es una bandera del hijo, no de Violeta) y se
avisa de que entra al reiniciar el motor. Nada se reinicia solo: eso tiraría
el modelo que Alfa tenga cargado a media conversación.
"""
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

INI = """[ornith-1.5-35b]
model = C:/x/Ornith.gguf
ctx-size = 131072

[qwen3.6-35b-a3b]
model = C:/x/Qwen.gguf
ctx-size = 131072
"""


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="vioajapi_")
        self._antes = os.environ.get("VIOLETA_DATA_DIR")
        os.environ["VIOLETA_DATA_DIR"] = self.dir
        self.ini = Path(self.dir) / "presets.ini"
        self.ini.write_text(INI, encoding="utf-8")
        from core import motores
        self.parche = mock.patch.object(
            motores, "_config",
            lambda: {"llamacpp": {"args": ["--models-preset", str(self.ini)]}})
        self.parche.start()
        self.addCleanup(self.parche.stop)
        self.addCleanup(self._restaurar)
        from fastapi.testclient import TestClient
        import server
        self.c = TestClient(server.app)

    def _restaurar(self):
        if self._antes is None:
            os.environ.pop("VIOLETA_DATA_DIR", None)
        else:
            os.environ["VIOLETA_DATA_DIR"] = self._antes
        shutil.rmtree(self.dir, ignore_errors=True)


class ElEndpoint(Base):

    def test_GET_da_los_numeros_Y_sus_fichas(self):
        r = self.c.get("/api/ajustes").json()
        self.assertIn("ajustes", r)
        self.assertIn("fichas", r)
        for k in ("presupuesto", "techo_chat", "techo_agente"):
            self.assertIn(k, r["ajustes"])
            self.assertIn("explica", r["fichas"][k])

    def test_POST_cambia_un_techo_sin_tocar_el_preset(self):
        r = self.c.post("/api/ajustes", json={"techo_chat": 9000})
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["ajustes"]["techo_chat"], 9000)
        self.assertFalse(r.json()["hay_que_reiniciar"])
        self.assertNotIn("reasoning-budget", self.ini.read_text(encoding="utf-8"))

    def test_POST_del_presupuesto_lo_escribe_en_TODOS_los_presets(self):
        r = self.c.post("/api/ajustes", json={"presupuesto": 6000})
        self.assertEqual(r.status_code, 200, r.text)
        t = self.ini.read_text(encoding="utf-8")
        self.assertEqual(t.count("reasoning-budget = 6000"), 2, t)
        self.assertTrue(r.json()["hay_que_reiniciar"])
        self.assertIn("reinici", r.json().get("aviso", "").lower())

    def test_presupuesto_CERO_escribe_menos_uno_para_llama(self):
        # Para llama-server «sin limite» se dice -1, no 0 (0 es «no pienses»).
        # La interfaz habla en 0 = sin limite; la traduccion es cosa nuestra.
        self.c.post("/api/ajustes", json={"presupuesto": 0})
        t = self.ini.read_text(encoding="utf-8")
        self.assertIn("reasoning-budget = -1", t)
        self.assertNotIn("reasoning-budget = 0", t)

    def test_un_valor_malo_es_un_400_con_motivo(self):
        r = self.c.post("/api/ajustes", json={"techo_chat": -3})
        self.assertEqual(r.status_code, 400)
        self.assertIn("negativo", r.json()["detail"])

    def test_restablecer(self):
        self.c.post("/api/ajustes", json={"techo_chat": 1})
        r = self.c.post("/api/ajustes", json={"restablecer": True})
        self.assertEqual(r.status_code, 200, r.text)
        from core.ajustes import predeterminados
        self.assertEqual(r.json()["ajustes"], predeterminados())


class LaPestanaMotor(unittest.TestCase):

    def setUp(self):
        self.html = (RAIZ / "ui" / "index.html").read_text(encoding="utf-8")

    def test_existe_al_lado_de_identidad_y_carpetas(self):
        self.assertIn('data-cfg="motor"', self.html)
        self.assertIn('id="cfg-hoja-motor"', self.html)
        self.assertIn('data-hoja="motor"', self.html)

    def test_tiene_los_tres_numeros_y_el_restablecer(self):
        for i in ("cfg-presupuesto", "cfg-techo-chat", "cfg-techo-agente",
                  "cfg-ajustes-restablecer", "cfg-ajustes-guardar"):
            self.assertIn(f'id="{i}"', self.html, i)

    def test_el_script_se_carga(self):
        self.assertIn("/js/ajustes.js", self.html)


class ElScript(unittest.TestCase):

    def setUp(self):
        self.js = (RAIZ / "ui" / "js" / "ajustes.js").read_text(encoding="utf-8")

    def test_lee_y_escribe_el_endpoint(self):
        self.assertIn("/api/ajustes", self.js)
        self.assertIn("method: 'POST'", self.js)

    def test_pinta_la_EXPLICACION_de_cada_ajuste(self):
        # Alfa: «que tenga instrucciones». La explicacion viene del servidor
        # (core/ajustes.FICHAS) y se pinta: no se duplica a mano en el HTML,
        # que es donde se desincronizaria.
        self.assertIn("explica", self.js)

    def test_dice_que_CERO_es_sin_limite(self):
        self.assertIn("sin límite", self.js.lower().replace("sin limite", "sin límite"))

    def test_avisa_cuando_toca_reiniciar_el_motor(self):
        self.assertIn("hay_que_reiniciar", self.js)

    def test_se_carga_al_abrir_la_pestana(self):
        self.assertIn("'motor'", self.js)


if __name__ == "__main__":
    unittest.main()

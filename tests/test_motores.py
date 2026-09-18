"""Que Violeta arranque sola sus motores.

Hoy Ollama sobrevive porque es un proceso del sistema, pero llama.cpp muere y
alguien tiene que resucitarlo a mano. Eso obliga a Alfa a abrir OTRA aplicación
de IA para poder usar la suya, que es exactamente lo contrario de lo que quiere.

SEGURIDAD — la regla que da forma a todo este módulo:
el endpoint recibe una CLAVE, jamás una ruta ni unos argumentos. La ruta y los
argumentos viven en data/motores.json. Si aceptáramos una ruta por HTTP,
tendríamos un ejecutor de procesos arbitrarios abierto en localhost, y el
sandbox entero dejaría de significar nada.
"""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from core import motores


class BaseMotores(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="viomotor_"))
        # Ejecutable de mentira pero REAL en disco: `arrancar` comprueba que
        # existe antes de intentar nada, y esa comprobación queremos probarla.
        self.exe = self.dir / "llama-server.exe"
        self.exe.write_text("", encoding="utf-8")
        self.cfg = self.dir / "motores.json"
        self.cfg.write_text(json.dumps({
            "llamacpp": {
                "nombre": "Qwen3.6 35B (llama.cpp)",
                "ejecutable": str(self.exe).replace("\\", "/"),
                "args": ["-m", "modelo.gguf", "--port", "8080"],
                "salud": "http://127.0.0.1:8080/v1/models",
                "puerto": 8080,
                "aviso": "Son 20 GB, tarda un par de minutos.",
            }
        }, ensure_ascii=False), encoding="utf-8")
        p = patch.object(motores, "ARCHIVO_MOTORES", self.cfg)
        p.start()
        self.addCleanup(p.stop)
        self.addCleanup(shutil.rmtree, self.dir, True)


class TestSoloClavesConocidas(BaseMotores):
    """Lo que impide que esto sea un ejecutor de procesos arbitrarios."""

    def test_una_clave_desconocida_se_rechaza(self):
        r = motores.arrancar("no_existe")

        self.assertFalse(r["success"])
        self.assertIn("desconocido", r["error"].lower())

    def test_no_se_puede_colar_una_ruta_como_clave(self):
        r = motores.arrancar("C:/Windows/System32/cmd.exe")

        self.assertFalse(r["success"])

    def test_listar_no_expone_la_ruta_del_ejecutable(self):
        """La UI necesita saber qué motores hay, no dónde vive el binario."""
        lista = motores.listar()

        self.assertIn("llamacpp", lista)
        self.assertNotIn("ejecutable", lista["llamacpp"])
        self.assertEqual(lista["llamacpp"]["nombre"], "Qwen3.6 35B (llama.cpp)")
        self.assertIn("aviso", lista["llamacpp"])


class TestEstado(BaseMotores):

    def test_dice_si_esta_vivo_preguntandole_a_su_url_de_salud(self):
        with patch.object(motores, "_responde", return_value=True):
            e = motores.estado("llamacpp")

        self.assertTrue(e["vivo"])
        self.assertEqual(e["clave"], "llamacpp")

    def test_dice_si_esta_caido(self):
        with patch.object(motores, "_responde", return_value=False):
            self.assertFalse(motores.estado("llamacpp")["vivo"])

    def test_estado_de_un_motor_desconocido_no_revienta(self):
        e = motores.estado("no_existe")

        self.assertFalse(e["vivo"])
        self.assertIn("error", e)


class TestArranque(BaseMotores):

    def test_si_ya_esta_vivo_no_lanza_otro_proceso(self):
        """Arrancar dos veces el mismo modelo de 20 GB llenaría la RAM."""
        # Vivo Y nuestro: desde el 17-sep, que algo conteste en el puerto no
        # basta (habia un llama-server ajeno). Ver test_motor_ajeno.py.
        with patch.object(motores, "_responde", return_value=True), \
             patch.object(motores, "es_nuestro", return_value=True), \
             patch.object(motores, "_lanzar") as lanzar:
            r = motores.arrancar("llamacpp")

        self.assertTrue(r["success"])
        self.assertTrue(r["ya_estaba"])
        lanzar.assert_not_called()

    def test_si_esta_caido_lo_lanza_con_lo_que_dice_la_config(self):
        with patch.object(motores, "_responde", return_value=False), \
             patch.object(motores, "_lanzar") as lanzar:
            r = motores.arrancar("llamacpp")

        self.assertTrue(r["success"])
        self.assertFalse(r["ya_estaba"])
        lanzar.assert_called_once()
        ejecutable, args = lanzar.call_args[0]
        self.assertEqual(ejecutable, str(self.exe).replace("\\", "/"))
        self.assertIn("--port", args)

    def test_devuelve_el_aviso_para_que_la_ui_lo_ensene(self):
        """Dos minutos de espera sin explicación parecen un cuelgue."""
        with patch.object(motores, "_responde", return_value=False), \
             patch.object(motores, "_lanzar"):
            r = motores.arrancar("llamacpp")

        self.assertIn("20 GB", r["aviso"])


if __name__ == "__main__":
    unittest.main()

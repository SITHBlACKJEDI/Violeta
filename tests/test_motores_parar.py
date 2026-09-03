"""Parar un motor: liberar la RAM de verdad, y no matar a quien no es.

Alfa pulsó "Liberar RAM" el 2026-09-02 y el modelo seguía ocupando 16,6 GB.
`reposo` descargaba los modelos de Ollama, pero llama-server es un proceso
aparte que nadie tocaba. La aplicación decía "dormida" y hasta informaba de
que quedaban 3,8 GB libres: veía el problema y no lo tocaba.

Lo que más se prueba aquí no es que pare, sino QUÉ NO PARA. Matar procesos
desde un servidor que escucha en localhost es la clase de función que hay que
acorralar antes de escribirla.
"""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from core import motores

CONFIG = {
    "llamacpp": {
        "nombre": "Motor de prueba",
        "ejecutable": "C:/falso/llama-server.exe",
        "args": [],
        "salud": "http://127.0.0.1:8080/v1/models",
        "puerto": 8080,
    }
}


class BaseParar(unittest.TestCase):
    def setUp(self):
        self.p_config = patch.object(motores, "_config", lambda: CONFIG)
        self.p_config.start()

    def tearDown(self):
        self.p_config.stop()


class TestLoQueNoPara(BaseParar):
    """Las guardas. Cada una evita matar un proceso que no toca."""

    def test_motor_desconocido(self):
        r = motores.parar("no_existe")
        self.assertFalse(r["success"])
        self.assertIn("desconocido", r["error"])

    def test_si_no_esta_en_marcha_no_busca_a_quien_matar(self):
        with patch.object(motores, "_responde", return_value=False), \
             patch.object(motores, "_pid_en_puerto") as buscar:
            r = motores.parar("llamacpp")
        self.assertTrue(r["success"])
        self.assertTrue(r["ya_estaba"])
        buscar.assert_not_called()

    def test_si_no_encuentra_el_pid_no_mata_a_ciegas(self):
        with patch.object(motores, "_responde", return_value=True), \
             patch.object(motores, "_pid_en_puerto", return_value=None), \
             patch("subprocess.run") as correr:
            r = motores.parar("llamacpp")
        self.assertFalse(r["success"])
        self.assertIn("no paro nada a ciegas", r["error"].lower().replace("á", "a"))
        correr.assert_not_called()

    def test_si_el_ejecutable_no_coincide_NO_LO_TOCA(self):
        """La guarda que más importa.

        El puerto dice quién escucha, pero un puerto se reutiliza. Si en el
        8080 hay otra cosa —un servidor de Alfa, otra aplicación— matarla
        porque el config dice que ahí debería haber un llama-server sería
        exactamente el fallo que este proyecto no se puede permitir.
        """
        with patch.object(motores, "_responde", return_value=True), \
             patch.object(motores, "_pid_en_puerto", return_value=1234), \
             patch.object(motores, "_imagen_de", return_value="python.exe"), \
             patch("subprocess.run") as correr:
            r = motores.parar("llamacpp")
        self.assertFalse(r["success"])
        self.assertIn("python.exe", r["error"])
        correr.assert_not_called()

    def test_si_sigue_respondiendo_lo_dice(self):
        """Mandar parar no es haber parado."""
        with patch.object(motores, "_responde", return_value=True), \
             patch.object(motores, "_pid_en_puerto", return_value=1234), \
             patch.object(motores, "_imagen_de", return_value="llama-server.exe"), \
             patch("subprocess.run"):
            r = motores.parar("llamacpp")
        self.assertFalse(r["success"])
        self.assertIn("sigue respondiendo", r["error"])


class TestCuandoSiPara(BaseParar):

    def test_para_y_lo_confirma(self):
        respuestas = iter([True] + [False] * 12)   # vivo al mirar, muerto después
        with patch.object(motores, "_responde", lambda *a, **k: next(respuestas)), \
             patch.object(motores, "_pid_en_puerto", return_value=1234), \
             patch.object(motores, "_imagen_de", return_value="llama-server.exe"), \
             patch("subprocess.run") as correr:
            r = motores.parar("llamacpp")
        self.assertTrue(r["success"], r)
        self.assertEqual(r["pid"], 1234)
        self.assertIn("parado", r["mensaje"])
        correr.assert_called_once()
        self.assertIn("1234", " ".join(correr.call_args[0][0]))


class TestReposoLosPara(unittest.TestCase):
    """El botón de Alfa tiene que llegar hasta aquí."""

    def test_dormir_para_los_motores(self):
        from core import reposo
        with patch.object(reposo, "cargados", return_value=[]), \
             patch.object(reposo, "_guardar"), \
             patch.object(reposo, "memoria", return_value={"libre_gb": 20.0, "total_gb": 32.0}), \
             patch("core.motores.listar", return_value={"llamacpp": {}}), \
             patch("core.motores.parar", return_value={"success": True, "clave": "llamacpp"}) as parar:
            r = reposo.dormir()
        parar.assert_called_once_with("llamacpp")
        self.assertIn("llamacpp", r["soltados"])

    def test_un_motor_que_falla_no_tumba_el_reposo(self):
        """Dormir tiene que dormir aunque un motor se resista."""
        from core import reposo
        with patch.object(reposo, "cargados", return_value=[]), \
             patch.object(reposo, "_guardar"), \
             patch.object(reposo, "memoria", return_value={"libre_gb": 4.0, "total_gb": 32.0}), \
             patch("core.motores.listar", side_effect=RuntimeError("boom")):
            r = reposo.dormir()
        self.assertTrue(r["success"])
        self.assertTrue(r["dormida"])


if __name__ == "__main__":
    unittest.main(verbosity=2)

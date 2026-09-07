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


def matanzas(correr) -> list:
    """Las llamadas que MATAN algo, separadas de las que solo miran.

    Estos tests decian `correr.assert_called_once()`, y eso conto de mas en
    cuanto `parar()` empezo a mirar tambien si el motor dejo hijos sueltos
    (una consulta, no una matanza). Lo que hay que exigir no es "una sola
    llamada al sistema" sino "un solo proceso muerto".
    """
    return [c for c in correr.call_args_list
            if c[0] and c[0][0] and str(c[0][0][0]).lower() in ("taskkill", "kill")]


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

    def test_si_no_hay_ningun_proceso_no_hace_nada(self):
        """Ni escuchando en su puerto ni colgado por ahí: nada que matar."""
        with patch.object(motores, "_responde", return_value=False), \
             patch.object(motores, "_pid_en_puerto", return_value=None), \
             patch.object(motores, "_pid_por_imagen", return_value=None), \
             patch("subprocess.run") as correr:
            r = motores.parar("llamacpp")
        self.assertTrue(r["success"])
        self.assertTrue(r["ya_estaba"])
        self.assertEqual(matanzas(correr), [])

    def test_MATA_UN_ZOMBI(self):
        """El fallo del 2026-09-03, exacto.

        Un llama-server colgado: no escuchaba en su puerto, no contestaba a su
        endpoint de salud, y ocupaba 7.430 de los 8.188 MiB de la GPU. `parar()`
        miraba solo si respondía, decía "no estaba en marcha" y lo dejaba ahí
        mientras Ollama peleaba por lo que quedaba.

        Un proceso colgado es justo el que MÁS hay que matar.
        """
        imagenes = iter(["llama-server.exe"] + [""] * 12)
        with patch.object(motores, "_responde", return_value=False), \
             patch.object(motores, "_pid_en_puerto", return_value=None), \
             patch.object(motores, "_pid_por_imagen", return_value=40804), \
             patch.object(motores, "_imagen_de", lambda pid: next(imagenes)), \
             patch("subprocess.run") as correr:
            r = motores.parar("llamacpp")
        self.assertTrue(r["success"], r)
        self.assertTrue(r["zombi"])
        self.assertIn("colgado", r["mensaje"])
        self.assertEqual(len(matanzas(correr)), 1)

    def test_si_no_encuentra_el_pid_no_mata_a_ciegas(self):
        with patch.object(motores, "_responde", return_value=True), \
             patch.object(motores, "_pid_en_puerto", return_value=None), \
             patch("subprocess.run") as correr:
            r = motores.parar("llamacpp")
        self.assertFalse(r["success"])
        self.assertIn("no paro nada a ciegas", r["error"].lower().replace("á", "a"))
        self.assertEqual(matanzas(correr), [])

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
        self.assertEqual(matanzas(correr), [])

    def test_si_sigue_respondiendo_lo_dice(self):
        """Mandar parar no es haber parado."""
        with patch.object(motores, "_responde", return_value=True), \
             patch.object(motores, "_pid_en_puerto", return_value=1234), \
             patch.object(motores, "_imagen_de", return_value="llama-server.exe"), \
             patch("subprocess.run"):
            r = motores.parar("llamacpp")
        self.assertFalse(r["success"])
        self.assertIn("sigue vivo", r["error"])


class TestCuandoSiPara(BaseParar):

    def test_para_y_lo_confirma(self):
        # La imagen del PID: primero la suya, para la guarda de seguridad;
        # después vacía, que es como se sabe que el proceso ya no existe.
        imagenes = iter(["llama-server.exe"] + [""] * 12)
        with patch.object(motores, "_responde", return_value=True), \
             patch.object(motores, "_pid_en_puerto", return_value=1234), \
             patch.object(motores, "_imagen_de", lambda pid: next(imagenes)), \
             patch("subprocess.run") as correr:
            r = motores.parar("llamacpp")
        self.assertTrue(r["success"], r)
        self.assertEqual(r["pid"], 1234)
        self.assertIn("parado", r["mensaje"])
        muertes = matanzas(correr)
        self.assertEqual(len(muertes), 1)
        self.assertIn("1234", " ".join(muertes[0][0][0]))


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

"""Modo reposo: que dormida NO cargue un modelo, por ninguna puerta.

Alfa lo pidió en mitad de una llamada: iba a cargar un modelo en LM Studio y
Violeta tenía 19 GB ocupados. Descargar el modelo no basta —la siguiente frase
que escriba lo vuelve a subir—, así que dormida tiene que BLOQUEAR.

Y bloquear endpoint por endpoint es jugar al topo: puse el guardia en
`/api/agent/run` creyendo que era `/api/agent/stream`, y el modo agente cargó
7,1 GB con ella supuestamente dormida, en mitad del experimento. Por eso el
cierre de verdad está en el backend, que es por donde pasa todo.

Estas pruebas no hablan con Ollama: comprueban que el backend se niega ANTES
de llamar a nadie. Si tuvieran que hablar con Ollama medirían si hoy está
arrancado, que es otra cosa.
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent.parent))


class BaseReposo(unittest.TestCase):

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="violeta_reposo_")
        self._antes = os.environ.get("VIOLETA_DATA_DIR")
        os.environ["VIOLETA_DATA_DIR"] = self.dir

    def tearDown(self):
        if self._antes is None:
            os.environ.pop("VIOLETA_DATA_DIR", None)
        else:
            os.environ["VIOLETA_DATA_DIR"] = self._antes

    def poner(self, durmiendo):
        (Path(self.dir) / "reposo.json").write_text(
            json.dumps({"dormida": durmiendo}), encoding="utf-8")


class TestElInterruptor(BaseReposo):

    def test_por_defecto_esta_despierta(self):
        from core.reposo import dormida
        self.assertFalse(dormida())

    def test_dormida_se_recuerda_entre_arranques(self):
        """Si el servidor se reinicia mientras Alfa experimenta, tiene que
        seguir dormida: si no, el reinicio le revienta el experimento."""
        self.poner(True)
        from core.reposo import dormida
        self.assertTrue(dormida())

    def test_un_archivo_roto_no_la_deja_muda(self):
        (Path(self.dir) / "reposo.json").write_text("{roto", encoding="utf-8")
        from core.reposo import dormida
        self.assertFalse(dormida(), "ante la duda, despierta: es lo util")

    def test_la_memoria_se_puede_leer(self):
        from core.reposo import memoria
        m = memoria()
        self.assertGreater(m["total_gb"], 0)
        self.assertGreaterEqual(m["libre_gb"], 0)


class TestElCierreEstaEnElBackend(BaseReposo):
    """Lo que impide el topo: el candado está donde pasa todo."""

    def backend(self):
        from backends.ollama_backend import OllamaBackend
        return OllamaBackend(model="el-que-sea:30b")

    def test_dormida_no_llama_a_ollama_ni_una_vez(self):
        self.poner(True)
        with patch("requests.post") as post:
            r = self.backend().generate("hola")
        post.assert_not_called()
        self.assertFalse(r["success"])
        self.assertTrue(r.get("reposo"))

    def test_ni_transmitiendo(self):
        self.poner(True)
        with patch("requests.post") as post:
            trozos = list(self.backend().generate_stream("hola"))
        post.assert_not_called()
        self.assertIn("reposo", "".join(trozos).lower())

    def test_despierta_si_llama(self):
        """El candado no puede quedarse puesto: es la mitad que se olvida."""
        self.poner(False)
        with patch("requests.post") as post:
            post.return_value.status_code = 200
            post.return_value.json.return_value = {"response": "hola"}
            self.backend().generate("hola")
        post.assert_called()

    def test_el_aviso_dice_como_volver(self):
        """Un 'no puedo' sin decir qué hacer deja a Alfa atascado."""
        from core.reposo import AVISO
        self.assertIn("botón", AVISO)
        self.assertIn("reposo", AVISO.lower())


class TestLasPuertasDelServidor(unittest.TestCase):
    """Los tres endpoints que despiertan al modelo llevan su guardia.

    Se mira el código porque levantar el servidor en un test lo haría lento y
    dependiente de que el puerto esté libre. Lo que se vigila aquí es que
    nadie añada una puerta nueva sin candado.
    """

    def fuente(self):
        return (Path(__file__).parent.parent / "server.py").read_text(encoding="utf-8")

    def test_los_CUATRO_endpoints_lo_comprueban(self):
        """Cuatro, y preguntando por el modelo.

        Dos arreglos del 12 de octubre de 2026. Esta prueba vigilaba TRES
        puertas y hay cuatro: `/api/agent/run` tiene su propio guardia desde el
        susto de los 7,1 GB y se le quedaba fuera. Una puerta que nadie vigila
        es la que se queda con el candado viejo.

        Y el candado pregunta ahora `frena(modelo)` en vez de `dormida()`,
        porque el reposo existe para liberar RAM y un modelo de nube no gasta
        ninguna. Ver tests/test_reposo_no_frena_la_nube.py.
        """
        s = self.fuente()
        for endpoint in ('@app.post("/api/chat")',
                         '@app.post("/api/chat/stream")',
                         '@app.post("/api/agent/run")',
                         '@app.post("/api/agent/stream")'):
            i = s.find(endpoint)
            self.assertGreater(i, 0, f"no existe {endpoint}")
            self.assertIn("_frena(", s[i:i + 1800],
                          f"{endpoint} puede cargar un modelo estando dormida")

    def test_hay_interruptor(self):
        s = self.fuente()
        self.assertIn('@app.get("/api/reposo")', s)
        self.assertIn('@app.post("/api/reposo")', s)


if __name__ == "__main__":
    unittest.main(verbosity=2)


class ElReposoNoAplicaALaNUBE(BaseReposo):
    """Dormida no puede impedir hablar con un modelo que no gasta su memoria.

    EL CASO — 26 de septiembre de 2026. Alfa eligió Ollama Cloud en el
    selector, escribió «hola Violeta ¿estás activa?» y le contestó:

        Estoy en reposo: he soltado los modelos para dejarte libre la RAM y la
        GPU. Dale al botón de reposo cuando quieras que vuelva.

    La frase es verdad y el bloqueo no tiene sentido. **El reposo existe para
    liberar RAM y GPU**, y un modelo que corre en los servidores de Ollama no
    ocupa un byte de esta máquina. Dormida, Violeta se negaba a hacer lo único
    que sí podía hacer sin gastar memoria.

    La regla estaba bien y el alcance estaba mal: `_en_reposo()` preguntaba
    «¿está dormida?» cuando la pregunta es **«¿esto va a gastar memoria de
    esta máquina?»**. Dos preguntas distintas que coincidían mientras todo era
    local.

    LOS DOS CAMINOS A LA NUBE, y los dos cuentan: el backend `ollama_cloud`
    contra api.ollama.com, y el Ollama de casa sirviendo un modelo `:cloud`,
    que es proxy y tampoco carga nada aquí.
    """

    def backend(self, **kw):
        from backends.ollama_backend import OllamaBackend
        return OllamaBackend(**kw)

    def test_dormida_SIGUE_bloqueando_lo_local(self):
        # Lo que no puede romperse: es la razón por la que existe el reposo.
        self.poner(True)

        self.assertTrue(self.backend(model="ornith-1.5:35b")._en_reposo())

    def test_pero_NO_bloquea_el_backend_de_nube(self):
        self.poner(True)

        self.assertFalse(self.backend(model="glm-5", cloud=True)._en_reposo())

    def test_ni_un_modelo_cloud_servido_por_el_ollama_de_casa(self):
        # `minimax-m3:cloud` lo lista el demonio local pero lo ejecuta Ollama
        # en sus servidores: aquí no se carga nada.
        self.poner(True)

        self.assertFalse(self.backend(model="minimax-m3:cloud")._en_reposo())

    def test_tambien_con_el_guion_delante(self):
        self.poner(True)

        self.assertFalse(self.backend(model="qwen3-coder:480b-cloud")._en_reposo())

    def test_despierta_no_bloquea_nada_de_nada(self):
        self.poner(False)

        self.assertFalse(self.backend(model="ornith-1.5:35b")._en_reposo())
        self.assertFalse(self.backend(model="minimax-m3:cloud")._en_reposo())

    def test_un_nombre_que_solo_MENCIONA_la_palabra_no_cuela(self):
        # «cloudy-llama» es un modelo local con una palabra dentro. Si colara,
        # el reposo se saltaría solo y Alfa se quedaría sin RAM sin saber por qué.
        self.poner(True)

        self.assertTrue(self.backend(model="cloudy-llama:7b")._en_reposo())
        self.assertTrue(self.backend(model="nubecloud")._en_reposo())

    def test_llamacpp_SIEMPRE_respeta_el_reposo(self):
        # llama.cpp es local por definición: no hay variante de nube.
        from backends.llamacpp_backend import LlamacppBackend
        self.poner(True)

        self.assertTrue(LlamacppBackend()._en_reposo())

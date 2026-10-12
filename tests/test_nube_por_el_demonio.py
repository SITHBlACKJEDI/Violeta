"""La nube de Ollama entra por el demonio de casa, no por api.ollama.com.

LO QUE ALFA HACE DE VERDAD, y que es lo que hay que soportar —12 de octubre de
2026—: abre la app de Ollama de la barra de tareas, entra con una cuenta de
Gmail, gasta los créditos gratuitos, sale y entra con otra. Es lo mismo que
hace con Claude Code y con cualquier otro harness. Nunca ha tenido una llave de
API y no va a tenerla.

Hay DOS caminos a Ollama Cloud y sólo uno existe para él:

  api.ollama.com + OLLAMA_API_KEY   -> 401. No hay llave. Nunca la hubo
  localhost:11434 con sesión abierta -> funciona. El demonio hace de puente

Violeta estaba construida sobre el primero. El segundo es el que usa el mundo.

EL DAÑO QUE HIZO, en cadena:

  1. `list_models()` devolvia [] en nube sin llave
  2. el selector se quedaba vacio
  3. alguien metio una lista ESCRITA A MANO en ui/js/app.js para taparlo
  4. esa lista envejecio: 7 de sus 12 modelos ya no existen (410)
  5. y el backend seguia fallando siempre, asi que nadie noto 1, 2 ni 3

Un parche tapando el sintoma del fallo de debajo, cuatro capas.

LA IDEA QUE ARREGLA LAS CINCO: **sólo hay un Ollama, y algunos de sus modelos
corren fuera.** Los dos backends hablan con `localhost:11434`; lo que los
distingue es QUÉ MODELOS LISTAN, no a quién llaman.
"""
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from backends.ollama_backend import OllamaBackend

# Lo que devuelve de verdad su /api/tags, recortado. Mezcla las dos clases.
TAGS = {"models": [
    {"name": "ornith-1.5:35b"},
    {"name": "qwen3.5:9b"},
    {"name": "qwen3-coder:30b"},
    {"name": "glm-5.2:cloud"},
    {"name": "minimax-m3:cloud"},
    {"name": "qwen3-coder:480b-cloud"},
]}


class ElCaminoALaNube(unittest.TestCase):

    def test_la_nube_NO_llama_a_api_ollama_com(self):
        """El 401 de Alfa salia de aqui: una URL que pide una llave que no tiene."""
        b = OllamaBackend(model="glm-5.2:cloud", cloud=True)

        self.assertNotIn("api.ollama.com", b.base_url)

    def test_la_nube_entra_por_el_demonio_de_casa(self):
        b = OllamaBackend(model="glm-5.2:cloud", cloud=True)

        self.assertIn("11434", b.base_url)

    def test_y_no_manda_ninguna_llave_NI_AUNQUE_HAYA_UNA(self):
        """Mandar un Bearer al demonio de casa no ayuda a nadie y es una
        credencial viajando sin motivo. Se pone la variable a proposito: sin
        ella esta prueba pasaria por casualidad del entorno."""
        with patch.dict(os.environ, {"OLLAMA_API_KEY": "llave-de-mentira"}):
            b = OllamaBackend(model="glm-5.2:cloud", cloud=True)

            self.assertEqual(b._cabeceras(), {})


class CadaBackendListaLoSuyo(unittest.TestCase):
    """Lo que los distingue ya no es a quien llaman, sino que ensenan."""

    def listar(self, **kw):
        class Resp:
            status_code = 200
            @staticmethod
            def json():
                return TAGS
        with patch("requests.get", return_value=Resp()), \
             patch("core.red.de_url", return_value=True):
            return OllamaBackend(**kw).list_models()

    def test_la_nube_lista_SOLO_los_cloud(self):
        m = self.listar(model="glm-5.2:cloud", cloud=True)

        self.assertIn("glm-5.2:cloud", m)
        self.assertIn("qwen3-coder:480b-cloud", m)
        self.assertNotIn("ornith-1.5:35b", m)

    def test_lo_local_lista_SOLO_lo_que_esta_en_el_disco(self):
        m = self.listar(model="qwen3.5:9b", cloud=False)

        self.assertIn("ornith-1.5:35b", m)
        self.assertNotIn("glm-5.2:cloud", m,
                         "un :cloud en la lista local hace creer que no sale de aqui")

    def test_la_nube_YA_NO_devuelve_vacio_sin_llave(self):
        """La raiz de las cuatro capas de parche. Si esto vuelve a devolver [],
        alguien volvera a escribir una lista a mano en el frontend."""
        self.assertTrue(self.listar(model="glm-5.2:cloud", cloud=True))

    def test_las_dos_listas_juntas_son_todo_y_no_se_pisan(self):
        nube = set(self.listar(model="glm-5.2:cloud", cloud=True))
        local = set(self.listar(model="qwen3.5:9b", cloud=False))

        self.assertEqual(nube | local, {m["name"] for m in TAGS["models"]})
        self.assertEqual(nube & local, set())


class LoQueNoPuedeRomperse(unittest.TestCase):
    """El reposo y la salud dependian de `cloud`; siguen teniendo que valer."""

    def test_dormida_sigue_sin_bloquear_la_nube(self):
        # La decision del 26 de septiembre: un modelo que corre en los
        # servidores de Ollama no gasta un byte de esta maquina.
        with patch("core.reposo.dormida", return_value=True):
            self.assertFalse(
                OllamaBackend(model="glm-5.2:cloud", cloud=True)._en_reposo())

    def test_pero_SIGUE_bloqueando_lo_local(self):
        with patch("core.reposo.dormida", return_value=True):
            self.assertTrue(
                OllamaBackend(model="ornith-1.5:35b")._en_reposo())

    def test_la_nube_esta_sana_si_el_demonio_esta_vivo(self):
        """Antes se declaraba muerta por no tener llave, y por eso el chequeo
        de salud decia `ollama_cloud: false` con la nube funcionando."""
        with patch("core.red.de_url", return_value=True), \
             patch("requests.get") as g:
            g.return_value.status_code = 200
            self.assertTrue(OllamaBackend(model="glm-5.2:cloud", cloud=True).health_check())


class LaNubeNO_SE_MUDA_POR_FALTA_DE_RAM(unittest.TestCase):
    """Un modelo que corre fuera no compite por la memoria de esta maquina.

    EL CASO DE ALFA, 12 de octubre de 2026, con sus palabras: esta programando
    en Operiva por SSH, con muchas ventanas, muchas pestañas, dos brokers y
    TradingView abiertos porque tambien opera. Elige nube **precisamente para
    no gastar su maquina**.

    `_mudar_si_no_caben` existe porque repartir la RAM entre dos runtimes
    locales hace que cada mensaje pague una carga entera: 62 s contra 16 s,
    medido el 2 de septiembre. Correcto para dos modelos locales, y sin sentido
    para uno que corre en los servidores de Ollama: no hay nada que repartir.

    Si no se distingue, Violeta le devuelve a local a escondidas justo cuando
    menos le conviene, y encima le cambia el modelo sin decirlo. Es el mismo
    fallo de alcance que el reposo tuvo hasta el 26 de septiembre: preguntaba
    «¿estan los dos cargados?» cuando la pregunta es «¿este gasta memoria de
    esta maquina?».
    """

    def mudar(self, chat_model, caben):
        from core import cerebro
        par = {"chat_backend": "ollama_cloud", "chat_model": chat_model,
               "agent_backend": "llamacpp", "agent_model": "ornith-1.5-35b"}
        with patch.object(cerebro, "diagnostico", return_value={"caben": caben,
                                                               "motivo": "no caben"}):
            return cerebro._mudar_si_no_caben(par)

    def test_un_modelo_de_nube_se_queda_donde_esta(self):
        par = self.mudar("glm-5.2:cloud", caben=False)

        self.assertEqual(par["chat_model"], "glm-5.2:cloud")
        self.assertEqual(par["chat_backend"], "ollama_cloud")
        self.assertNotIn("chat_mudado", par)

    def test_pero_uno_LOCAL_sigue_mudandose(self):
        # La razon por la que existe la funcion no se puede perder.
        par = self.mudar("qwen3.5:9b", caben=False)

        self.assertEqual(par["chat_backend"], "llamacpp")
        self.assertIn("chat_mudado", par)

    def test_y_si_caben_no_se_muda_nadie(self):
        self.assertEqual(self.mudar("qwen3.5:9b", caben=True)["chat_backend"],
                         "ollama_cloud")


if __name__ == "__main__":
    unittest.main(verbosity=2)

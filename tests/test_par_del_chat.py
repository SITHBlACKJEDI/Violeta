"""El par del CHAT también se comprueba, no sólo el del agente.

EL CASO — 11 de octubre de 2026, encontrado por Alfa. Le escribió «hola Violeta
¿qué día es hoy y qué hora?» y recibió esto, en un segundo:

    Ollama falló: 401 Client Error: Unauthorized for url:
    https://api.ollama.com/api/generate

En la barra ponía `ornith-1.5-35b`, que es un modelo LOCAL. En disco había:

    "chat_backend": "ollama_cloud",     <- motor de nube
    "chat_model":   "ornith-1.5-35b",   <- modelo local

Ese par no existe en ninguna parte. Ornith no está en api.ollama.com, así que
cada mensaje salía a internet a pedir un modelo que vive en su disco duro, y
volvía con un 401 porque además no hay llave de API.

LO QUE DUELE: la guarda ya estaba escrita. `par_valido()` existe desde el 15 de
septiembre y su docstring describe este fallo palabra por palabra —«se guardan
por separado, así que se pueden desparejar cambiando sólo uno»—. Pero se aplica
en dos sitios y los dos miran `agent_backend`/`agent_model`. **Al par del chat
no lo comprueba nadie.** La pieza construida y enchufada a medias, que es el
fallo que más se repite en este proyecto.

Y había un agravante: el endpoint que guarda conserva los campos que no vienen
—se añadió en septiembre porque la interfaz mandaba huecos y pisaba lo bueno—,
así que mandar sólo el modelo deja el motor viejo emparejado con el modelo
nuevo. El arreglo de un fallo fabricando el siguiente.

LA REGLA QUE SE FIJA AQUÍ: si el par del chat no existe, **manda el modelo**.
Es lo que Alfa eligió y lo que la barra le enseña; el motor es fontanería. Se
busca quién sirve ese modelo y se corrige el motor. Sólo si el modelo no está
en ninguna parte se cambia de modelo, y entonces se dice que es un apaño.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from core import cerebro


class BaseDelPar(unittest.TestCase):

    def setUp(self):
        cerebro._ULTIMA = None
        cerebro._CACHE.clear()

    tearDown = setUp

    def resolver(self, guardado, sirve):
        """`seleccion_activa()` con un disco y un mapa de quién sirve qué.

        `sirve` es {(backend, modelo): True}. Todo lo que no esté, no existe.
        """
        def _par_valido(b, m):
            return bool(sirve.get((b, m)))

        disco = Path(tempfile.mkdtemp(prefix="violeta_par_")) / "model_selections.json"
        disco.write_text(json.dumps(guardado), encoding="utf-8")

        with patch.object(cerebro, "_ruta_seleccion", return_value=disco), \
             patch.object(cerebro, "par_valido", side_effect=_par_valido), \
             patch.object(cerebro, "_mudar_si_no_caben", side_effect=lambda p: p):
            return cerebro.seleccion_activa()


class ElParImposibleSeCorrige(BaseDelPar):

    GUARDADO = {"chat_backend": "ollama_cloud", "chat_model": "ornith-1.5-35b",
                "agent_backend": "llamacpp", "agent_model": "ornith-1.5-35b"}

    SIRVE = {("llamacpp", "ornith-1.5-35b"): True,
             ("ollama_local", "qwen3.5:9b"): True}

    def test_el_caso_de_alfa_no_sale_con_el_motor_de_nube(self):
        par = self.resolver(self.GUARDADO, self.SIRVE)

        self.assertNotEqual(par["chat_backend"], "ollama_cloud",
                            "el chat sigue saliendo a api.ollama.com: el 401 vuelve")

    def test_y_se_queda_con_el_modelo_que_alfa_eligio(self):
        """Lo que no puede pasar: arreglarlo cambiándole el modelo por detrás.

        El proyecto ya tiene una regla escrita contra eso, del 15 de
        septiembre: «un motor declarado es una elección legítima; lo que falta
        es arrancarlo, no cambiar de modelo a espaldas del usuario».
        """
        par = self.resolver(self.GUARDADO, self.SIRVE)

        self.assertEqual(par["chat_model"], "ornith-1.5-35b")
        self.assertEqual(par["chat_backend"], "llamacpp",
                         "hay que ponerle el motor que SI sirve ese modelo")

    def test_el_par_del_agente_no_se_toca(self):
        par = self.resolver(self.GUARDADO, self.SIRVE)

        self.assertEqual(par["agent_backend"], "llamacpp")
        self.assertEqual(par["agent_model"], "ornith-1.5-35b")


class UnParBuenoSeRespeta(BaseDelPar):
    """La guarda no puede apretar tanto que le cambie la elección a nadie."""

    def test_un_par_que_existe_sale_intacto(self):
        par = self.resolver(
            {"chat_backend": "ollama_local", "chat_model": "qwen3.5:9b",
             "agent_backend": "llamacpp", "agent_model": "ornith-1.5-35b"},
            {("ollama_local", "qwen3.5:9b"): True,
             ("llamacpp", "ornith-1.5-35b"): True})

        self.assertEqual(par["chat_backend"], "ollama_local")
        self.assertEqual(par["chat_model"], "qwen3.5:9b")
        self.assertNotIn("chat_por_descarte", par)

    def test_un_modelo_de_nube_DE_VERDAD_sigue_valiendo(self):
        """No vale arreglar esto prohibiendo la nube: el 26 de septiembre
        decidimos que los `:cloud` son una elección legítima."""
        par = self.resolver(
            {"chat_backend": "ollama_local", "chat_model": "minimax-m3:cloud",
             "agent_backend": "llamacpp", "agent_model": "ornith-1.5-35b"},
            {("ollama_local", "minimax-m3:cloud"): True,
             ("llamacpp", "ornith-1.5-35b"): True})

        self.assertEqual(par["chat_model"], "minimax-m3:cloud")


class SiElModeloNoEstaEnNingunSitio(BaseDelPar):

    def test_se_cae_a_algo_que_funcione(self):
        par = self.resolver(
            {"chat_backend": "ollama_cloud", "chat_model": "un-modelo-que-ya-no-existe",
             "agent_backend": "llamacpp", "agent_model": "ornith-1.5-35b"},
            {("llamacpp", "ornith-1.5-35b"): True,
             ("ollama_local", "qwen3.5:9b"): True})

        self.assertTrue(cerebro.par_valido is not None)
        self.assertNotEqual(par["chat_model"], "un-modelo-que-ya-no-existe")

    def test_y_SE_DICE_que_es_un_apano(self):
        """Un cambio de modelo callado es peor que un error: Alfa se pasa la
        tarde preguntándose por qué contesta raro. Mismo criterio que
        `agente_por_descarte`."""
        par = self.resolver(
            {"chat_backend": "ollama_cloud", "chat_model": "un-modelo-que-ya-no-existe",
             "agent_backend": "llamacpp", "agent_model": "ornith-1.5-35b"},
            {("llamacpp", "ornith-1.5-35b"): True,
             ("ollama_local", "qwen3.5:9b"): True})

        self.assertTrue(par.get("chat_por_descarte"),
                        "le ha cambiado el modelo y no se lo ha dicho")


if __name__ == "__main__":
    unittest.main(verbosity=2)

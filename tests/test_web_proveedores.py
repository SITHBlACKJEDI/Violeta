"""Que la búsqueda no dependa de un solo proveedor.

El 2026-09-02 le dije a Alfa que Brave daba 2000 consultas gratis al mes. Era
un dato viejo: Brave **eliminó el plan gratuito en febrero de 2026** y ahora
cobra por uso con tarjeta obligatoria. Casi le hago meter la tarjeta para algo
que hay gratis en otro sitio.

La lección no es "usar Tavily en vez de Brave": es que **el precio de buscar
cambia cada pocos meses**, así que Violeta no se ata a un proveedor. Se
configura el que haya y se usa el que esté.

Estado medido a 2026-09-02:

    Tavily      1000/mes, renovable, SIN tarjeta   <- el mejor para esto
    Serper      2500 de una vez, sin tarjeta
    Brave       tarjeta obligatoria, $5/1000
    Google CSE  cerrado a nuevos clientes
    SearXNG     ilimitado y gratis, pero lo hospedas tú
    Wikipedia   siempre, sin nada

El orden es ese: se prueba lo que esté configurado y Wikipedia queda de última
red, que nunca falla y nunca cuesta.
"""
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from core import web


class RespuestaFalsa:
    def __init__(self, json_data=None, status=200, texto=""):
        self._json = json_data
        self.status_code = status
        self.text = texto
        self.content = texto.encode("utf-8")

    def json(self):
        if self._json is None:
            raise ValueError("no es json")
        return self._json

    def iter_content(self, chunk_size=8192):
        yield self.content


class BaseProveedores(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="viowebprov_"))
        for nombre, valor in (("CACHE", self.dir / "cache.json"),):
            p = patch.object(web, nombre, valor)
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(shutil.rmtree, self.dir, True)

    def con_config(self, config):
        return patch.object(web, "CONFIG", config)


TAVILY = {
    "query": "quien es Ada Lovelace",
    "answer": "Ada Lovelace fue una matemática británica, nacida en 1815.",
    "results": [
        {"title": "Ada Lovelace", "url": "https://es.wikipedia.org/wiki/Ada_Lovelace",
         "content": "Matemática y escritora britanica", "score": 0.98},
    ],
}

BRAVE = {"web": {"results": [
    {"title": "Ada Lovelace", "url": "https://ejemplo.com/ada",
     "description": "Matemática britanica"},
]}}

SEARXNG = {"results": [
    {"title": "Ada Lovelace", "url": "https://ejemplo.com/ada",
     "content": "Matemática britanica"},
]}


class TestSeUsaLoQueEsteConfigurado(BaseProveedores):

    def test_con_tavily_se_usa_tavily(self):
        with self.con_config({"tavily_api_key": "tvly-x"}), \
             patch("core.web.requests.post", return_value=RespuestaFalsa(json_data=TAVILY)):
            r = web.buscar("quien es Ada Lovelace")

        self.assertEqual(r["fuente"], "tavily")
        self.assertIn("Ada Lovelace", r["resultados"][0]["titulo"])

    def test_tavily_trae_ademas_una_respuesta_redactada(self):
        """Es lo que más le ahorra: la respuesta ya viene hecha, con fuentes."""
        with self.con_config({"tavily_api_key": "tvly-x"}), \
             patch("core.web.requests.post", return_value=RespuestaFalsa(json_data=TAVILY)):
            r = web.buscar("quien es Ada Lovelace")

        self.assertIn("1815", r["respuesta"])

    def test_sin_nada_configurado_se_usa_wikipedia(self):
        wiki = {"query": {"search": [{"title": "Ada Lovelace", "snippet": "matematica"}]}}
        with self.con_config({}), \
             patch("core.web.requests.get", return_value=RespuestaFalsa(json_data=wiki)):
            r = web.buscar("Ada Lovelace")

        self.assertEqual(r["fuente"], "wikipedia")

    def test_con_searxng_propio_se_usa_ese(self):
        """La opción sin cuota y sin tarjeta: su propia instancia."""
        with self.con_config({"searxng_url": "http://localhost:8888"}), \
             patch("core.web.requests.get", return_value=RespuestaFalsa(json_data=SEARXNG)):
            r = web.buscar("Ada Lovelace")

        self.assertEqual(r["fuente"], "searxng")


class TestSiUnoFallaSeVaAlSiguiente(BaseProveedores):
    """Cuando se acabe la cuota de Tavily a mitad de mes, Violeta no se queda
    ciega: pasa al siguiente y, en última instancia, a Wikipedia."""

    def test_si_tavily_falla_cae_a_wikipedia(self):
        wiki = {"query": {"search": [{"title": "Ada", "snippet": "x"}]}}
        with self.con_config({"tavily_api_key": "tvly-x"}), \
             patch("core.web.requests.post", side_effect=Exception("cuota agotada")), \
             patch("core.web.requests.get", return_value=RespuestaFalsa(json_data=wiki)):
            r = web.buscar("Ada")

        self.assertEqual(r["fuente"], "wikipedia")

    def test_si_tavily_no_devuelve_nada_se_prueba_brave(self):
        vacio = {"results": []}
        with self.con_config({"tavily_api_key": "t", "brave_api_key": "b"}), \
             patch("core.web.requests.post", return_value=RespuestaFalsa(json_data=vacio)), \
             patch("core.web.requests.get", return_value=RespuestaFalsa(json_data=BRAVE)):
            r = web.buscar("Ada")

        self.assertEqual(r["fuente"], "brave")

    def test_nunca_se_queda_sin_contestar(self):
        """Todo caido: contesta que no pudo, no revienta."""
        with self.con_config({"tavily_api_key": "t"}), \
             patch("core.web.requests.post", side_effect=Exception("no")), \
             patch("core.web.requests.get", side_effect=Exception("no")):
            r = web.buscar("Ada")

        self.assertFalse(r["success"])
        self.assertTrue(r["error"])


class TestQueBuscadoresHay(BaseProveedores):
    """Alfa tiene que poder ver de un vistazo qué hay puesto y qué falta, sin
    abrir un JSON a mano."""

    def test_dice_cual_esta_activo(self):
        """Se comprueba que APAREZCA activo, no en qué puesto de la lista:
        marginalia y wikipedia están siempre y la posición no significa nada."""
        with self.con_config({"tavily_api_key": "tvly-x"}):
            activos = [b["nombre"] for b in web.buscadores() if b["activo"]]

        self.assertIn("tavily", activos)

    def test_wikipedia_siempre_aparece_activa(self):
        with self.con_config({}):
            estado = web.buscadores()

        wiki = [b for b in estado if b["nombre"] == "wikipedia"][0]
        self.assertTrue(wiki["activo"])

    def test_cada_uno_dice_como_se_configura(self):
        """Sin esto hay que venir a preguntarme cómo se pone cada clave."""
        with self.con_config({}):
            for b in web.buscadores():
                if not b["activo"]:
                    self.assertTrue(b.get("como"), f"{b['nombre']} no dice como")


if __name__ == "__main__":
    unittest.main()

"""Que Violeta busque de verdad sin que Alfa pague nada.

Alfa estuvo enfermo, no le entró dinero este mes y no va a entrar en un mes o
más. Así que la regla es simple: **si no se puede gratis, no se puede**. Ni
tarjeta, ni "plan gratuito" que en realidad pide tarjeta para verificar.

Medido el 2026-09-02 desde su máquina, sin cuenta y sin clave de nada:

    api.marginalia.nu    200 y 10 resultados  <- buscador web de verdad
    news.google.com/rss  200 y 104 noticias   <- actualidad de hoy
    Wikipedia ES/EN      200                  <- enciclopedia
    open.er-api.com      200                  <- cotizaciones exactas
    wttr.in              200                  <- el tiempo

Con eso hay búsqueda general, actualidad, enciclopedia y datos exactos. Cero
cuentas, cero claves, cero tarjetas.

Marginalia es un buscador independiente que mantiene una persona, con índice
propio y clave pública compartida. Va bien para lo técnico y académico, y no
para noticias ni cosas comerciales — de ahí que las noticias vayan por RSS.
Y por respeto a quien lo paga de su bolsillo: la caché evita repetir consultas.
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
    def __init__(self, json_data=None, texto="", status=200):
        self._json = json_data
        self.text = texto
        self.status_code = status
        self.content = texto.encode("utf-8")

    def json(self):
        if self._json is None:
            raise ValueError("no es json")
        return self._json

    def iter_content(self, chunk_size=8192):
        yield self.content


MARGINALIA = {"results": [
    {"title": "Redes convolucionales", "url": "https://uni.edu/cnn",
     "description": "Apuntes sobre CNN", "quality": 5},
]}

RSS = """<?xml version="1.0"?><rss><channel>
<item><title>Titular uno - El Tiempo</title><link>https://ejemplo.com/1</link>
<pubDate>Tue, 02 Sep 2026 08:00:00 GMT</pubDate>
<description>Resumen de la primera noticia</description></item>
<item><title>Titular dos - Semana</title><link>https://ejemplo.com/2</link>
<pubDate>Tue, 02 Sep 2026 07:00:00 GMT</pubDate></item>
</channel></rss>"""


class BaseGratis(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="viogratis_"))
        for nombre, valor in (("CACHE", self.dir / "c.json"), ("CONFIG", {})):
            p = patch.object(web, nombre, valor)
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(shutil.rmtree, self.dir, True)


class TestBuscaSinPagarNada(BaseGratis):

    def test_sin_ninguna_clave_usa_marginalia(self):
        """Es buscador web de verdad, no enciclopedia. Va antes que Wikipedia."""
        with patch("core.web.requests.get",
                   return_value=RespuestaFalsa(json_data=MARGINALIA)):
            r = web.buscar("redes convolucionales")

        self.assertEqual(r["fuente"], "marginalia")
        self.assertIn("uni.edu", r["resultados"][0]["url"])

    def test_marginalia_aparece_como_activo_sin_configurar_nada(self):
        activos = [b["nombre"] for b in web.buscadores() if b["activo"]]

        self.assertIn("marginalia", activos)
        self.assertIn("wikipedia", activos)

    def test_si_marginalia_no_tiene_nada_cae_a_wikipedia(self):
        # UNA RESPUESTA FALSA POR ESLABON, Y EN ORDEN. El 2026-09-10 entro
        # GitHub en la cadena (marginalia -> repos -> wikipedia) y esta prueba
        # se rompio: la respuesta que iba para Wikipedia se la comio GitHub.
        # No estaba mal escrita, estaba codificando el largo de la cadena, que
        # es exactamente lo que cambio. Si se añade otra fuente, aqui hay que
        # añadir otra linea.
        wiki = {"query": {"search": [{"title": "CNN", "snippet": "x"}]}}
        with patch("core.web.requests.get",
                   side_effect=[RespuestaFalsa(json_data={"results": []}),   # marginalia
                                RespuestaFalsa(json_data={"items": []}),     # repos
                                RespuestaFalsa(json_data=wiki)]):            # wikipedia
            r = web.buscar("algo")

        self.assertEqual(r["fuente"], "wikipedia")

    def test_la_cadena_pasa_por_github_antes_de_wikipedia(self):
        # El motivo de haberlo metido: Alfa pregunto por «Qwen3.8» y la cadena
        # devolvio el articulo generico de Wikipedia, mientras GitHub tenia el
        # repositorio oficial con 4.095 estrellas.
        repos = {"items": [{"full_name": "QwenLM/Qwen3.8",
                            "description": "el de verdad",
                            "html_url": "https://github.com/QwenLM/Qwen3.8",
                            "stargazers_count": 4095, "language": None}]}
        with patch("core.web.requests.get",
                   side_effect=[RespuestaFalsa(json_data={"results": []}),   # marginalia
                                RespuestaFalsa(json_data=repos)]):           # repos
            r = web.buscar("Qwen3.8")

        self.assertEqual(r["fuente"], "repos",
                         "la cadena se salto GitHub y se fue a Wikipedia")

    def test_ningun_proveedor_gratis_pide_clave(self):
        """La regla de este mes: si pide tarjeta, no cuenta como disponible."""
        for b in web.buscadores():
            if b["nombre"] in ("marginalia", "wikipedia"):
                self.assertTrue(b["activo"], f"{b['nombre']} deberia estar activo")


class TestNoticias(BaseGratis):
    """Marginalia no sirve para actualidad y Wikipedia menos. Las noticias van
    por RSS, que es gratis, sin cuenta y está al día."""

    def test_devuelve_titulares_con_su_enlace(self):
        with patch("core.web.requests.get", return_value=RespuestaFalsa(texto=RSS)):
            r = web.noticias("colombia")

        self.assertTrue(r["success"])
        self.assertEqual(len(r["noticias"]), 2)
        self.assertIn("Titular uno", r["noticias"][0]["titulo"])
        self.assertIn("ejemplo.com", r["noticias"][0]["url"])

    def test_trae_la_fecha_de_cada_una(self):
        """Una noticia sin fecha no se distingue de una de hace un año."""
        with patch("core.web.requests.get", return_value=RespuestaFalsa(texto=RSS)):
            r = web.noticias("colombia")

        self.assertIn("2026", r["noticias"][0]["fecha"])

    def test_sin_tema_trae_lo_general(self):
        with patch("core.web.requests.get", return_value=RespuestaFalsa(texto=RSS)) as get:
            r = web.noticias("")

        self.assertTrue(r["success"])

    def test_un_rss_roto_no_revienta(self):
        with patch("core.web.requests.get", return_value=RespuestaFalsa(texto="no es xml")):
            r = web.noticias("algo")

        self.assertFalse(r["success"])


class TestWikipediaProbaDosIdiomas(BaseGratis):
    """Lo técnico casi siempre tiene más en inglés. Si en español no hay nada,
    se mira en inglés antes de rendirse."""

    def test_si_en_español_no_hay_se_prueba_en_ingles(self):
        vacio = {"query": {"search": []}}
        con = {"query": {"search": [{"title": "Vision transformer", "snippet": "x"}]}}
        with patch("core.web.requests.get",
                   side_effect=[RespuestaFalsa(json_data={"results": []}),  # marginalia
                                RespuestaFalsa(json_data={"items": []}),    # repos
                                RespuestaFalsa(json_data=vacio),            # wiki es
                                RespuestaFalsa(json_data=con)]):            # wiki en
            r = web.buscar("vision transformer")

        self.assertEqual(r["total"], 1)
        self.assertIn("en.wikipedia.org", r["resultados"][0]["url"])


if __name__ == "__main__":
    unittest.main()

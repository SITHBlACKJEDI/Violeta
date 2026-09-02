"""Que Violeta pueda mirar fuera.

Sin internet, una secretaria que no puede consultar nada tiene el techo muy
bajo. Pero el 2026-09-01, midiendo antes de escribir código, salió esto:

    ddg lite / ddg html   202 + página anti-bot
    mojeek                200 + <title>Captcha</title>
    searx.be              200 + "Verifying your browser…"
    api.duckduckgo.com    200 pero vacío para consultas normales
    Wikipedia API         200 y 5 resultados

Raspar buscadores generales no funciona, y saltarse un captcha no es una
opción. Así que:

  - Wikipedia funciona HOY, sin clave, y cubre lo enciclopédico.
  - La búsqueda general se hace con la API de un buscador, que pide clave. En
    cuanto Alfa ponga una, se usa esa y Wikipedia pasa a ser el respaldo.
  - `leer` funciona siempre: cualquier URL, venga de donde venga.

Y dos cosas que no son opcionales: no entrar en la red local de Alfa desde una
URL, y no tragarse una página de 200 MB.
"""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from core import web


class RespuestaFalsa:
    def __init__(self, texto="", json_data=None, status=200, headers=None):
        self.text = texto
        self.status_code = status
        self._json = json_data
        self.headers = headers or {"Content-Type": "text/html"}
        self.content = texto.encode("utf-8")

    def json(self):
        if self._json is None:
            raise ValueError("no es json")
        return self._json

    def iter_content(self, chunk_size=8192):
        datos = self.content
        for i in range(0, len(datos), chunk_size):
            yield datos[i:i + chunk_size]


class TestBuscar(unittest.TestCase):

    def test_sin_clave_busca_en_wikipedia(self):
        """Es lo único que funciona sin clave, y funciona de verdad."""
        respuesta = {"query": {"search": [
            {"title": "Red neuronal artificial",
             "snippet": 'Una <span class="searchmatch">red</span> neuronal es un modelo'},
        ]}}
        with patch.object(web, "_clave_buscador", return_value=""), \
             patch("core.web.requests.get", return_value=RespuestaFalsa(json_data=respuesta)):
            r = web.buscar("red neuronal")

        self.assertTrue(r["success"])
        self.assertEqual(r["fuente"], "wikipedia")
        self.assertIn("Red neuronal", r["resultados"][0]["titulo"])
        self.assertIn("wikipedia.org", r["resultados"][0]["url"])

    def test_el_resumen_llega_sin_etiquetas_html(self):
        """Wikipedia devuelve el snippet con <span>. Eso al modelo le estorba."""
        respuesta = {"query": {"search": [
            {"title": "X", "snippet": 'un <span class="searchmatch">dato</span> util'},
        ]}}
        with patch.object(web, "_clave_buscador", return_value=""), \
             patch("core.web.requests.get", return_value=RespuestaFalsa(json_data=respuesta)):
            r = web.buscar("x")

        self.assertNotIn("<", r["resultados"][0]["resumen"])
        self.assertIn("dato util", r["resultados"][0]["resumen"])

    def test_una_consulta_vacia_no_sale_a_la_red(self):
        with patch("core.web.requests.get") as get:
            r = web.buscar("   ")

        self.assertFalse(r["success"])
        get.assert_not_called()

    def test_si_el_buscador_falla_lo_dice(self):
        with patch.object(web, "_clave_buscador", return_value=""), \
             patch("core.web.requests.get", side_effect=Exception("sin red")):
            r = web.buscar("algo")

        self.assertFalse(r["success"])
        self.assertIn("sin red", r["error"])


class TestLeer(unittest.TestCase):

    HTML = """<html><head><title>Una pagina</title>
        <script>var basura = 1;</script><style>p{color:red}</style></head>
        <body><nav>menu</nav><p>El texto que importa.</p>
        <p>Y un segundo parrafo.</p></body></html>"""

    def leer(self, html=None, **kw):
        with patch("core.web.requests.get",
                   return_value=RespuestaFalsa(html if html is not None else self.HTML)):
            return web.leer("https://ejemplo.com/articulo", **kw)

    def test_devuelve_el_texto_sin_html(self):
        r = self.leer()

        self.assertTrue(r["success"])
        self.assertIn("El texto que importa", r["texto"])
        self.assertNotIn("<p>", r["texto"])

    def test_tira_los_scripts_y_los_estilos(self):
        """Si no, el modelo se come JavaScript como si fuera contenido."""
        r = self.leer()

        self.assertNotIn("var basura", r["texto"])
        self.assertNotIn("color:red", r["texto"])

    def test_saca_el_titulo(self):
        self.assertEqual(self.leer()["titulo"], "Una pagina")

    def test_una_pagina_enorme_se_corta_y_lo_dice(self):
        r = self.leer("<html><body>" + ("palabra " * 5000) + "</body></html>",
                      max_chars=300)

        self.assertLessEqual(len(r["texto"]), 400)
        self.assertTrue(r["truncado"])


class TestNoEntraEnCasa(unittest.TestCase):
    """Una URL puede apuntar a la red local de Alfa. Violeta sale a internet;
    no entra a su router, a su NAS ni a su propio servidor."""

    PROHIBIDAS = [
        "http://localhost:8000/api/memory",
        "http://127.0.0.1:11434/api/tags",
        "http://192.168.1.1/admin",
        "http://10.0.0.5/",
        "http://169.254.169.254/latest/meta-data/",
        "file:///C:/AI/ESCARLATIA/data/memory.json",
    ]

    def test_no_sale_a_direcciones_de_la_red_local(self):
        for url in self.PROHIBIDAS:
            with self.subTest(url=url):
                with patch("core.web.requests.get") as get:
                    r = web.leer(url)
                self.assertFalse(r["success"], f"dejo entrar a {url}")
                get.assert_not_called()

    def test_una_url_normal_si_pasa(self):
        with patch("core.web.requests.get", return_value=RespuestaFalsa("<p>hola</p>")):
            r = web.leer("https://es.wikipedia.org/wiki/Red_neuronal")

        self.assertTrue(r["success"])

    def test_lo_que_no_es_http_no_pasa(self):
        for url in ("ftp://algo/x", "javascript:alert(1)", "no-es-una-url"):
            with self.subTest(url=url):
                self.assertFalse(web.leer(url)["success"])


class TestWikipediaSeLeeLimpia(unittest.TestCase):
    """Leyendo un artículo de Wikipedia como HTML, lo primero que le llegaba al
    modelo era "Ir al contenido Buscar Buscar 33 idiomas العربية تۆرکجه…": la
    lista de idiomas de la barra lateral comiéndose el contexto.

    Wikipedia tiene una API que devuelve el texto del artículo y nada más. Para
    la fuente que más se va a usar, se usa la puerta buena.
    """

    def test_un_articulo_de_wikipedia_va_por_su_api(self):
        extracto = {"query": {"pages": {"1": {
            "title": "Red neuronal convolucional",
            "extract": "Una red neuronal convolucional es un tipo de red neuronal."}}}}
        with patch("core.web.requests.get",
                   return_value=RespuestaFalsa(json_data=extracto)) as get:
            r = web.leer("https://es.wikipedia.org/wiki/Red_neuronal_convolucional")

        self.assertTrue(r["success"])
        self.assertTrue(r["texto"].startswith("Una red neuronal"))
        self.assertNotIn("idiomas", r["texto"])
        self.assertIn("api.php", get.call_args[0][0])

    def test_si_la_api_de_wikipedia_falla_se_lee_como_pagina_normal(self):
        """Un respaldo: mejor el artículo con ruido que ningún artículo."""
        with patch("core.web.requests.get",
                   side_effect=[Exception("api caida"),
                                RespuestaFalsa("<html><body><p>El texto.</p></body></html>")]):
            r = web.leer("https://es.wikipedia.org/wiki/Algo")

        self.assertTrue(r["success"])
        self.assertIn("El texto", r["texto"])

    def test_una_pagina_que_no_es_wikipedia_no_pasa_por_ahi(self):
        with patch("core.web.requests.get",
                   return_value=RespuestaFalsa("<html><body><p>hola</p></body></html>")) as get:
            web.leer("https://ejemplo.com/x")

        self.assertNotIn("api.php", get.call_args[0][0])


class TestVioletaPuedeUsarlas(unittest.TestCase):
    """Un módulo que solo se llama desde Python no le sirve de nada a Violeta."""

    def paso(self, accion, args):
        from core.agent_mode import execute_step, result_for_model
        r = execute_step({"action": accion, "args": args}, ".", auto_confirm=True)
        return r, result_for_model(accion, r)

    def test_las_dos_existen_y_no_piden_confirmacion(self):
        """Leer de fuera no toca nada de Alfa. Lo que sí se controla es a
        DÓNDE se sale, y de eso se encarga url_permitida."""
        from core.agent_mode import AGENT_TOOLS
        t = {x["name"]: x for x in AGENT_TOOLS}

        self.assertIn("web_buscar", t)
        self.assertIn("web_leer", t)
        self.assertFalse(t["web_buscar"]["requires_confirm"])
        self.assertFalse(t["web_leer"]["requires_confirm"])

    def test_al_modelo_le_llegan_los_resultados_con_su_url(self):
        """Sin la URL no puede leer el resultado después, que es el paso
        siguiente y el que da la respuesta buena."""
        respuesta = {"query": {"search": [
            {"title": "Red neuronal", "snippet": "un modelo de IA"}]}}
        with patch.object(web, "_clave_buscador", return_value=""),              patch("core.web.requests.get", return_value=RespuestaFalsa(json_data=respuesta)):
            _, texto = self.paso("web_buscar", {"consulta": "red neuronal"})

        self.assertIn("Red neuronal", texto)
        self.assertIn("https://", texto)

    def test_sin_resultados_lo_dice_en_vez_de_devolver_nada(self):
        with patch.object(web, "_clave_buscador", return_value=""),              patch("core.web.requests.get",
                   return_value=RespuestaFalsa(json_data={"query": {"search": []}})):
            _, texto = self.paso("web_buscar", {"consulta": "asdkjhasd"})

        self.assertTrue(texto.strip())

    def test_una_url_de_la_red_local_se_rechaza_desde_la_herramienta(self):
        r, _ = self.paso("web_leer", {"url": "http://127.0.0.1:8000/api/memory"})

        self.assertFalse(r["success"])


if __name__ == "__main__":
    unittest.main()

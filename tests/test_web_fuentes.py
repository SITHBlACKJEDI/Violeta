"""Que Violeta sepa cuántas puertas tiene, y pueda probar otra.

Alfa lo pidió así: *"que ella sepa cuántas opciones tiene para buscar algo, que
cuando no encuentre en un lugar tenga otra herramienta con la cual buscar"*.

Antes la cadena paraba en el PRIMER proveedor que devolviera algo. Si
Marginalia devolvía tres tesis que no venían a cuento, Violeta no llegaba a
mirar en Wikipedia: para ella la búsqueda había "funcionado". Poder elegir
fuente es lo que convierte un callejón en una segunda oportunidad.

Y va todo en UNA herramienta con parámetro `fuente`, no en ocho herramientas.
Con un modelo de 30B, ocho nombres más en la lista es ruido: se equivoca de
herramienta y da vueltas. Una con opciones enumeradas la deja elegir sin
perderse.

Fuentes medidas el 2026-09-02, todas sin cuenta ni clave ni tarjeta:

    marginalia   buscador web independiente
    wikipedia    enciclopedia, español y luego inglés
    codigo       Stack Overflow (quota 300/día)
    repos        GitHub
    papers       arXiv
    paquete      PyPI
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


STACK = {"items": [{"title": "Como capturar excepciones en asyncio.gather",
                    "link": "https://stackoverflow.com/q/1",
                    "score": 42, "is_answered": True,
                    "body": "<p>Usa return_exceptions=True</p>"}]}
GITHUB = {"items": [{"full_name": "ollama/ollama", "html_url": "https://github.com/ollama/ollama",
                     "description": "Corre modelos en local", "stargazers_count": 90000,
                     "language": "Go"}]}
# Con el namespace de Atom, que es lo que arXiv sirve de verdad.
ARXIV = """<feed xmlns="http://www.w3.org/2005/Atom">
<entry><title>Deep Residual Learning</title>
<id>http://arxiv.org/abs/1512.03385v1</id><published>2015-12-10T00:00:00Z</published>
<summary>Presentamos un marco residual para entrenar redes muy profundas.</summary>
</entry></feed>"""
PYPI = {"info": {"name": "fastapi", "version": "0.141.1",
                 "summary": "Framework web moderno", "home_page": "https://fastapi.tiangolo.com"}}


class BaseFuentes(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="viofuentes_"))
        for nombre, valor in (("CACHE", self.dir / "c.json"), ("CONFIG", {})):
            p = patch.object(web, nombre, valor)
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(shutil.rmtree, self.dir, True)


class TestViolentaSabeQueFuentesTiene(BaseFuentes):

    def test_las_lista_con_para_que_sirve_cada_una(self):
        """Sin saber para qué sirve cada una, tener seis es tener una."""
        fs = web.fuentes()

        nombres = [f["nombre"] for f in fs]
        for esperada in ("marginalia", "wikipedia", "codigo", "repos", "papers", "paquete"):
            self.assertIn(esperada, nombres)
        for f in fs:
            self.assertTrue(f["para"], f"{f['nombre']} no dice para que sirve")

    def test_dice_cuales_estan_disponibles_ahora(self):
        disponibles = [f["nombre"] for f in web.fuentes() if f["disponible"]]

        self.assertIn("marginalia", disponibles)
        self.assertIn("codigo", disponibles)

    def test_tavily_aparece_como_opcion_aunque_no_este_puesta(self):
        """Alfa la quiere de opción: que exista y se sepa cómo activarla."""
        tavily = [f for f in web.fuentes() if f["nombre"] == "tavily"][0]

        self.assertFalse(tavily["disponible"])
        self.assertIn("cuenta", tavily["como"].lower())


class TestPuedeElegirLaFuente(BaseFuentes):
    """Lo que pidió Alfa: que si en un sitio no encuentra, pruebe en otro."""

    def test_puede_pedir_wikipedia_directamente(self):
        wiki = {"query": {"search": [{"title": "Ada", "snippet": "x"}]}}
        with patch("core.web.requests.get", return_value=RespuestaFalsa(json_data=wiki)):
            r = web.buscar("Ada", fuente="wikipedia")

        self.assertEqual(r["fuente"], "wikipedia")

    def test_puede_pedir_solo_codigo(self):
        with patch("core.web.requests.get", return_value=RespuestaFalsa(json_data=STACK)):
            r = web.buscar("asyncio gather excepciones", fuente="codigo")

        self.assertEqual(r["fuente"], "codigo")
        self.assertIn("asyncio", r["resultados"][0]["titulo"])

    def test_una_fuente_que_no_existe_lo_dice_y_enumera_las_que_hay(self):
        r = web.buscar("algo", fuente="google")

        self.assertFalse(r["success"])
        self.assertIn("marginalia", r["error"])

    def test_sin_fuente_sigue_probando_en_cadena(self):
        with patch("core.web.requests.get",
                   return_value=RespuestaFalsa(json_data={"results": [
                       {"title": "x", "url": "https://a/b", "description": "y"}]})):
            r = web.buscar("algo")

        self.assertEqual(r["fuente"], "marginalia")


class TestLasFuentesNuevas(BaseFuentes):

    def test_codigo_trae_la_pregunta_con_su_puntuacion(self):
        """En Stack Overflow el voto dice más que el orden."""
        with patch("core.web.requests.get", return_value=RespuestaFalsa(json_data=STACK)):
            r = web.buscar("asyncio", fuente="codigo")

        self.assertIn("42", r["resultados"][0]["resumen"])
        self.assertIn("stackoverflow.com", r["resultados"][0]["url"])

    def test_repos_trae_las_estrellas_y_el_lenguaje(self):
        with patch("core.web.requests.get", return_value=RespuestaFalsa(json_data=GITHUB)):
            r = web.buscar("ollama", fuente="repos")

        self.assertIn("ollama/ollama", r["resultados"][0]["titulo"])
        self.assertIn("Go", r["resultados"][0]["resumen"])

    def test_papers_lee_el_xml_de_arxiv(self):
        with patch("core.web.requests.get", return_value=RespuestaFalsa(texto=ARXIV)):
            r = web.buscar("residual learning", fuente="papers")

        self.assertIn("Residual", r["resultados"][0]["titulo"])
        self.assertIn("arxiv.org", r["resultados"][0]["url"])

    def test_paquete_da_la_version_de_verdad(self):
        """"¿Cuál es la última versión de fastapi?" no se busca: se consulta."""
        with patch("core.web.requests.get", return_value=RespuestaFalsa(json_data=PYPI)):
            r = web.buscar("fastapi", fuente="paquete")

        self.assertIn("0.141.1", r["resultados"][0]["resumen"])

    def test_si_una_fuente_no_tiene_nada_lo_dice_sin_reventar(self):
        with patch("core.web.requests.get", return_value=RespuestaFalsa(json_data={"items": []})):
            r = web.buscar("asdkjhasd", fuente="codigo")

        self.assertFalse(r["success"])
        self.assertTrue(r["error"])


if __name__ == "__main__":
    unittest.main()

"""Que para lo que cambia a diario no haga falta un buscador.

Alfa preguntó cuánto vale el dólar y Violeta no supo, porque Wikipedia no
tiene cotizaciones. La respuesta fácil era "hace falta una clave de buscador",
pero es la respuesta perezosa: un buscador te da PÁGINAS que hablan del dólar.
Lo que se quiere es el número.

Medido el 2026-09-02, gratis y sin clave:

    open.er-api.com   200 → 1 USD = 3212.455939 COP, con fecha de hoy
    wttr.in           200 → "Bogota: 🌦️ +13°C 80% ↖8km/h"

Para lo que tiene una fuente autorizada y gratuita, se va a la fuente. Sale
exacto, no cuesta cuota, y no depende de que el modelo interprete bien un
resumen de búsqueda.

Y la caché, que es la otra mitad de la respuesta a "¿y si me paso de las 2000
consultas?": preguntar dos veces lo mismo no puede costar dos consultas.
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
    def __init__(self, texto="", json_data=None, status=200):
        self.text = texto
        self.status_code = status
        self._json = json_data
        self.content = texto.encode("utf-8")

    def json(self):
        if self._json is None:
            raise ValueError("no es json")
        return self._json

    def iter_content(self, chunk_size=8192):
        yield self.content


class TestCambioDeMoneda(unittest.TestCase):

    RESPUESTA = {"result": "success", "base_code": "USD",
                 "time_last_update_utc": "Wed, 02 Sep 2026 00:00:01 +0000",
                 "rates": {"COP": 3212.455939, "EUR": 0.92}}

    def test_devuelve_el_numero_y_la_fecha(self):
        """Sin la fecha, un dato de ayer parece de hoy."""
        with patch("core.web.requests.get", return_value=RespuestaFalsa(json_data=self.RESPUESTA)):
            r = web.cambio("USD", "COP")

        self.assertTrue(r["success"])
        self.assertAlmostEqual(r["valor"], 3212.455939, places=3)
        self.assertIn("2026", r["fecha"])

    def test_acepta_las_monedas_en_minusculas(self):
        with patch("core.web.requests.get", return_value=RespuestaFalsa(json_data=self.RESPUESTA)):
            r = web.cambio("usd", "cop")

        self.assertTrue(r["success"])

    def test_una_moneda_que_no_existe_lo_dice(self):
        with patch("core.web.requests.get", return_value=RespuestaFalsa(json_data=self.RESPUESTA)):
            r = web.cambio("USD", "XYZ")

        self.assertFalse(r["success"])
        self.assertIn("XYZ", r["error"])

    def test_si_el_servicio_falla_lo_dice(self):
        with patch("core.web.requests.get", side_effect=Exception("sin red")):
            r = web.cambio("USD", "COP")

        self.assertFalse(r["success"])


class TestTiempo(unittest.TestCase):

    def test_devuelve_el_tiempo_de_un_sitio(self):
        with patch("core.web.requests.get",
                   return_value=RespuestaFalsa("Bogota: +13°C 80% 8km/h")):
            r = web.tiempo("Bogota")

        self.assertTrue(r["success"])
        self.assertIn("13", r["resumen"])

    def test_sin_lugar_no_sale_a_la_red(self):
        with patch("core.web.requests.get") as get:
            r = web.tiempo("  ")

        self.assertFalse(r["success"])
        get.assert_not_called()


class TestLaCacheNoGastaCuotaDosVeces(unittest.TestCase):
    """2000 consultas al mes son 66 al día. Preguntar dos veces lo mismo no
    puede costar dos."""

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="viocache_"))
        p = patch.object(web, "CACHE", self.dir / "cache.json")
        p.start()
        self.addCleanup(p.stop)
        self.addCleanup(shutil.rmtree, self.dir, True)

    RESPUESTA = {"results": [{"title": "Red neuronal", "url": "https://x/y",
                              "description": "un modelo"}]}

    def buscar_dos_veces(self, consulta="red neuronal"):
        """Devuelve (primera, segunda, llamadas SOLO de la segunda vuelta).

        Se cuenta la segunda por separado y no el total: hay varios proveedores
        en cadena, así que el número absoluto de la primera vuelta depende de
        cuántos se prueben. Lo que importa es que la segunda no gaste ninguna.
        """
        with patch("core.web.requests.get",
                   return_value=RespuestaFalsa(json_data=self.RESPUESTA)) as get:
            primera = web.buscar(consulta)
            tras_primera = get.call_count
            segunda = web.buscar(consulta)
            de_la_segunda = get.call_count - tras_primera
        return primera, segunda, de_la_segunda

    def test_la_segunda_vez_no_sale_a_la_red(self):
        primera, segunda, de_la_segunda = self.buscar_dos_veces()

        self.assertEqual(de_la_segunda, 0, "gastó una consulta por lo mismo")
        self.assertEqual(primera["resultados"], segunda["resultados"])

    def test_se_nota_que_viene_de_la_cache(self):
        """Si no se dice, no hay forma de saber si el dato es de ahora."""
        _, segunda, _ = self.buscar_dos_veces()

        self.assertTrue(segunda.get("de_cache"))

    def test_una_consulta_distinta_si_sale(self):
        with patch("core.web.requests.get",
                   return_value=RespuestaFalsa(json_data=self.RESPUESTA)) as get:
            web.buscar("una cosa")
            tras_una = get.call_count
            web.buscar("otra cosa distinta")

        self.assertGreater(get.call_count, tras_una,
                           "no salió a buscar una consulta nueva")

    def test_lo_viejo_se_vuelve_a_buscar(self):
        """Una búsqueda de hace una semana ya no vale como respuesta de hoy."""
        with patch("core.web.requests.get",
                   return_value=RespuestaFalsa(json_data=self.RESPUESTA)) as get:
            web.buscar("algo")
            tras_primera = get.call_count
            with patch.object(web, "CACHE_HORAS", -1):    # todo caducado
                web.buscar("algo")

        self.assertGreater(get.call_count, tras_primera,
                           "sirvió una búsqueda caducada como respuesta de hoy")


if __name__ == "__main__":
    unittest.main()

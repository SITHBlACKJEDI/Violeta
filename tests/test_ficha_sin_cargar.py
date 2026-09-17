# -*- coding: utf-8 -*-
"""La ficha de un modelo NO carga el modelo.

16 de septiembre de 2026, 23:54. Se reinició Violeta y, cuatro segundos
después, sin ningún chat en curso, apareció un `llama-server` hijo del router
cargando 20 GB. Treinta segundos más tarde, otro. Se reprodujo a mano a las
23:59 con UNA llamada:

    GET /api/cerebro?refrescar=true   →  9,9 s  →  qwen3.6-35b-a3b: loaded

La cadena: `/api/cerebro` → `describir()` → `_de_llamacpp()` →
`GET /props?model=X`. En modo router, **para contestar `/props` de un modelo el
router tiene que levantar el hijo que lo tiene**, y levantar el hijo es cargar
el modelo. Un sondeo de la interfaz estaba pagando los 20 GB que, por diseño
escrito en server.py, «se pagan al pedirle el PRIMER MENSAJE, no al abrir».

EL `?model=` NO ERA UN ERROR. Se puso el 6 de septiembre porque sin él el router
contesta con sus propios datos —n_ctx null, ninguna capacidad— y la interfaz
escondía los interruptores de herramientas y razonamiento. Esa prueba sigue en
`test_router_llamacpp.py` y sigue verde: cuando el modelo YA está cargado, se
pregunta por él igual que antes.

Lo que cambia es el caso en que NO está cargado: entonces `/v1/models` lo dice
(`status.value: unloaded`), y la ficha se hace con lo que hay sin despertar a
nadie —el contexto del preset, el tamaño del meta— y se marca PROVISIONAL para
que no se cachee y la siguiente consulta, ya con el modelo cargado por un
mensaje de verdad, traiga las capacidades.
"""
import sys
import unittest
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))


def _respuesta(cuerpo):
    r = mock.MagicMock()
    r.json.return_value = cuerpo
    return r


MODELOS = {"data": [
    {"id": "qwen3.6-35b-a3b", "status": {"value": "unloaded"},
     "meta": {"n_ctx_train": 262144, "n_params": 35_000_000_000}},
    {"id": "ornith-1.5-35b", "status": {"value": "loaded"},
     "meta": {"n_ctx_train": 262144, "n_params": 35_000_000_000}},
]}

PROPS = {"default_generation_settings": {"n_ctx": 32768},
         "chat_template_caps": {"supports_tools": True},
         "modalities": {"vision": False},
         "model_path": "C:/x/modelo.gguf"}


class Base(unittest.TestCase):

    def setUp(self):
        from core import cerebro
        self.cerebro = cerebro
        self.llamadas = []

        def get(url, params=None, timeout=None, **kw):
            self.llamadas.append((url, params))
            if url.endswith("/v1/models"):
                return _respuesta(MODELOS)
            if url.endswith("/props"):
                return _respuesta(PROPS)
            raise AssertionError(f"URL inesperada: {url}")

        self.get = get

    def _ficha(self, modelo):
        with mock.patch.object(self.cerebro, "_llamacpp_vivo", return_value=True), \
             mock.patch("requests.get", side_effect=self.get), \
             mock.patch("core.motores.contexto_declarado", return_value=32768):
            return self.cerebro._de_llamacpp(modelo)

    def _props(self):
        return [p for u, p in self.llamadas if u.endswith("/props")]


class SinCargar(Base):

    def test_NO_pregunta_props_de_un_modelo_descargado(self):
        # Es la llamada que carga 20 GB. Con el modelo descargado, no se hace.
        self._ficha("qwen3.6-35b-a3b")
        self.assertEqual(self._props(), [], "pidió /props y eso carga el modelo")

    def test_pero_la_ficha_sale_igual_de_util(self):
        f = self._ficha("qwen3.6-35b-a3b")
        self.assertEqual(f["contexto"], 32768, "el contexto está en el preset")
        self.assertTrue(f["contexto_seguro"])
        self.assertEqual(f["contexto_maximo"], 262144)
        self.assertEqual(f["tamano"], "35B")

    def test_y_se_declara_PROVISIONAL(self):
        # Para que `describir` no la cachee: la siguiente consulta, ya con el
        # modelo cargado por un mensaje de verdad, tiene que traer las
        # capacidades.
        f = self._ficha("qwen3.6-35b-a3b")
        self.assertTrue(f.get("provisional"))
        self.assertFalse(f.get("cargado", True))

    def test_no_INVENTA_capacidades(self):
        # Sin preguntarle al hijo no se sabe si ve imágenes o usa herramientas.
        # Se dice que no se sabe; no se dice que no.
        f = self._ficha("qwen3.6-35b-a3b")
        self.assertNotIn("vision", f["capacidades"])
        self.assertNotIn("tools", f["capacidades"])


class Cargado(Base):
    """Lo del 6 de septiembre sigue en pie."""

    def test_si_esta_cargado_SI_pregunta_props_con_su_nombre(self):
        self._ficha("ornith-1.5-35b")
        self.assertEqual(self._props(), [{"model": "ornith-1.5-35b"}])

    def test_y_trae_las_capacidades(self):
        f = self._ficha("ornith-1.5-35b")
        self.assertIn("tools", f["capacidades"])
        self.assertFalse(f.get("provisional", False))


class ServidorClasico(Base):
    """Un llama-server de un solo modelo no trae `status`: se le pregunta."""

    def test_sin_status_se_comporta_como_siempre(self):
        global MODELOS
        original = MODELOS
        MODELOS = {"data": [{"id": "solo", "meta": {"n_ctx_train": 32768}}]}
        try:
            self._ficha("solo")
        finally:
            MODELOS = original
        self.assertEqual(self._props(), [{"model": "solo"}])


class DescribirNoCacheaLoProvisional(Base):

    def test_una_ficha_provisional_no_entra_en_la_cache(self):
        self.cerebro._CACHE.clear()
        with mock.patch.object(self.cerebro, "_llamacpp_vivo", return_value=True), \
             mock.patch("requests.get", side_effect=self.get), \
             mock.patch("core.motores.contexto_declarado", return_value=32768):
            f = self.cerebro.describir("llamacpp", "qwen3.6-35b-a3b", refrescar=True)
        self.assertTrue(f.get("provisional"))
        self.assertNotIn("llamacpp::qwen3.6-35b-a3b", self.cerebro._CACHE)

    def test_una_ficha_completa_SI(self):
        self.cerebro._CACHE.clear()
        with mock.patch.object(self.cerebro, "_llamacpp_vivo", return_value=True), \
             mock.patch("requests.get", side_effect=self.get), \
             mock.patch("core.motores.contexto_declarado", return_value=32768):
            self.cerebro.describir("llamacpp", "ornith-1.5-35b", refrescar=True)
        self.assertIn("llamacpp::ornith-1.5-35b", self.cerebro._CACHE)


if __name__ == "__main__":
    unittest.main()

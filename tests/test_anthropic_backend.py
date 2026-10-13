"""Violeta puede hablar con la API de Anthropic, sin dependencias nuevas.

PEDIDO POR ALFA — 13 de octubre de 2026: «quiero que Violeta tenga la
versatilidad de poderla usar en cualquier momento con mis modelos locales tal
como venimos haciendo, o cambiar a modelos cloud gratuitos, o si en algún
momento quiero ponerla a funcionar con modelos potentes como Sonnet 5.5 y
Opus 5.5». Y la condición que manda sobre todo lo demás: **«el predeterminado
al iniciar Violeta deja que siga siendo tal cual lo estamos usando»**.

POR QUÉ `requests` Y NO EL SDK OFICIAL. El paquete `anthropic` arrastra sus
propias dependencias, y Violeta tiene SEIS. Esa cifra no es una curiosidad: es
una de las cuatro ventajas reales del producto --una superficie que una
persona sola puede auditar entera-- en una categoría cuyo líder lleva 255
avisos de seguridad. `/v1/messages` es un POST con JSON y el streaming es SSE,
igual que el que ya leemos de Ollama y de llama.cpp. Cero dependencias nuevas.

LAS DOS TRAMPAS QUE TUMBAN ESTO SI NO SE VIGILAN, y por eso tienen prueba
propia. En los modelos actuales de Anthropic:

  * `temperature` **devuelve 400**. Está retirado en Opus 5.5, Opus 5, Sonnet
    5, Fable 5... y Violeta pasa `temperature=0.7` por TODAS partes, porque es
    lo que Ollama y llama.cpp esperan. Si se reenvía tal cual, no funciona ni
    un solo mensaje.
  * `budget_tokens` **devuelve 400** igual. Violeta tiene un presupuesto de
    razonar en sus ajustes, y traducirlo literalmente rompería todo. Lo que
    manda ahí es `output_config.effort`.

Las dos son invisibles leyendo el código: parecen parámetros normales.
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from backends.anthropic_backend import AnthropicBackend


class Respuesta:
    """Lo que devuelve /v1/messages, en su forma real: bloques, no texto."""
    status_code = 200

    def __init__(self, texto="hola"):
        self._texto = texto

    def raise_for_status(self):
        pass

    def json(self):
        return {"content": [{"type": "text", "text": self._texto}],
                "model": "claude-opus-5-5",
                "stop_reason": "end_turn",
                "usage": {"input_tokens": 10, "output_tokens": 3}}


class BaseAnthropic(unittest.TestCase):

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="violeta_anthropic_")
        self._antes = os.environ.get("VIOLETA_DATA_DIR")
        os.environ["VIOLETA_DATA_DIR"] = self.dir

    def tearDown(self):
        if self._antes is None:
            os.environ.pop("VIOLETA_DATA_DIR", None)
        else:
            os.environ["VIOLETA_DATA_DIR"] = self._antes

    def con_llave(self, llave="sk-ant-de-mentira"):
        (Path(self.dir) / "anthropic.json").write_text(
            json.dumps({"llave": llave}), encoding="utf-8")

    def pedir(self, **kw):
        """Llama a generate() y devuelve el cuerpo que SE HABRIA enviado."""
        with patch("requests.post", return_value=Respuesta()) as post:
            r = AnthropicBackend(**kw).generate("hola", system="eres Violeta")
        self.assertTrue(post.called, "no llego a llamar a la API")
        return r, post.call_args


class LaLlaveViveEnDATA(BaseAnthropic):
    """Nunca en el repositorio. Mismo sitio que el token de Telegram."""

    def test_sin_llave_no_esta_sana(self):
        self.assertFalse(AnthropicBackend().health_check())

    def test_sin_llave_no_sale_a_internet(self):
        """Preguntarle a una API que va a devolver 401 cuesta un viaje por
        internet cada vez que se abre la aplicacion. Misma regla que teniamos
        para la nube de Ollama."""
        with patch("requests.post") as post, patch("requests.get") as get:
            r = AnthropicBackend().generate("hola")
        post.assert_not_called()
        get.assert_not_called()
        self.assertFalse(r["success"])

    def test_y_el_aviso_dice_DONDE_se_pone(self):
        """Un «no puedo» sin decir que hacer deja a Alfa atascado."""
        r = AnthropicBackend().generate("hola")

        self.assertIn("anthropic.json", r["error"])

    def test_con_llave_si_esta_sana(self):
        self.con_llave()
        self.assertTrue(AnthropicBackend().health_check())

    def test_la_llave_viaja_en_su_cabecera(self):
        self.con_llave("sk-ant-secreta")
        _, (args, kw) = self.pedir()

        self.assertEqual(kw["headers"]["x-api-key"], "sk-ant-secreta")
        self.assertIn("anthropic-version", kw["headers"])


class LAS_DOS_TRAMPAS(BaseAnthropic):
    """Las que tumban todas las peticiones si se reenvian tal cual."""

    def setUp(self):
        super().setUp()
        self.con_llave()

    def test_NUNCA_manda_temperature(self):
        """Violeta pasa temperature=0.7 por todas partes porque es lo que
        esperan Ollama y llama.cpp. En los modelos actuales de Anthropic esta
        RETIRADO y devuelve 400: ni un mensaje funcionaria."""
        _, (args, kw) = self.pedir()

        self.assertNotIn("temperature", kw["json"])
        self.assertNotIn("top_p", kw["json"])
        self.assertNotIn("top_k", kw["json"])

    def test_NUNCA_manda_budget_tokens(self):
        """Tambien retirado: 400. La profundidad se controla con
        `output_config.effort`."""
        cuerpo = self.pedir()[1][1]["json"]

        self.assertNotIn("budget_tokens", json.dumps(cuerpo))


class LaFormaDeLaPeticion(BaseAnthropic):

    def setUp(self):
        super().setUp()
        self.con_llave()

    def test_el_system_va_APARTE_no_dentro_de_los_mensajes(self):
        """En Ollama el system es un mensaje mas; aqui es un campo de primer
        nivel. Meterlo como mensaje lo ignora en silencio."""
        cuerpo = self.pedir()[1][1]["json"]

        self.assertEqual(cuerpo["system"], "eres Violeta")
        self.assertEqual([m["role"] for m in cuerpo["messages"]], ["user"])

    def test_max_tokens_siempre_va(self):
        """Es obligatorio: sin el, 400."""
        cuerpo = self.pedir()[1][1]["json"]

        self.assertGreater(cuerpo["max_tokens"], 0)

    def test_la_respuesta_se_saca_de_los_BLOQUES(self):
        """`content` es una lista de bloques, no una cadena. Y puede traer
        bloques de pensamiento delante del texto."""
        self.con_llave()
        r, _ = self.pedir()

        self.assertTrue(r["success"])
        self.assertEqual(r["content"], "hola")

    def test_dice_que_backend_fue(self):
        r, _ = self.pedir()

        self.assertEqual(r["backend_used"], "anthropic")


class NO_GASTA_LA_MAQUINA_DE_ALFA(BaseAnthropic):
    """Hereda gratis todo lo que montamos para la nube de Ollama."""

    def test_no_gasta_memoria_local(self):
        self.assertFalse(AnthropicBackend()._gasta_memoria_local())

    def test_y_por_eso_dormida_NO_lo_frena(self):
        self.con_llave()
        with patch("core.reposo.dormida", return_value=True):
            self.assertFalse(AnthropicBackend()._en_reposo())


class LosModelosNO_SE_ESCRIBEN_A_MANO(BaseAnthropic):
    """La leccion de app.js:78, que nos costo siete modelos retirados.

    Una lista de modelos escrita en el codigo es una foto de un dia que
    envejece sin que nadie se entere. Anthropic tiene /v1/models; se pregunta.
    """

    def test_la_lista_sale_de_la_API(self):
        self.con_llave()

        class Lista:
            status_code = 200
            @staticmethod
            def json():
                return {"data": [{"id": "claude-opus-5-5"},
                                 {"id": "claude-sonnet-5-5"}]}
            @staticmethod
            def raise_for_status():
                pass

        with patch("requests.get", return_value=Lista()) as get:
            m = AnthropicBackend().list_models()

        self.assertIn("claude-opus-5-5", m)
        self.assertIn("/v1/models", get.call_args[0][0])

    def test_sin_llave_la_lista_esta_vacia(self):
        """Vacia, no inventada. Si manana sale vacio el selector, el fallo
        esta en la llave y no en una lista de hace meses."""
        self.assertEqual(AnthropicBackend().list_models(), [])

    def test_no_hay_nombres_de_modelo_escritos_en_el_codigo(self):
        """Salvo el modelo por defecto, que es uno y esta justificado."""
        import re
        fuente = (Path(__file__).parent.parent / "backends"
                  / "anthropic_backend.py").read_text(encoding="utf-8")
        # Solo el codigo, sin comentarios ni docstrings largos.
        codigo = "\n".join(l for l in fuente.splitlines()
                           if not l.strip().startswith("#"))
        nombres = set(re.findall(r'"(claude-[\w.\-]+)"', codigo))

        self.assertLessEqual(len(nombres), 1,
                             f"hay una lista de modelos a mano: {nombres}")


class EL_PREDETERMINADO_NO_CAMBIA(unittest.TestCase):
    """La condicion que Alfa puso por encima de todo lo demas.

    «el predeterminado al iniciar Violeta deja que siga siendo tal cual lo
    estamos usando». Añadir un motor no puede cambiarle el cerebro con el que
    arranca: si manana abre Violeta y le contesta Opus por su cuenta, le
    estamos gastando la cuenta de la empresa sin que lo haya pedido.
    """

    def fuente(self):
        return (Path(__file__).parent.parent / "core" / "cerebro.py").read_text(
            encoding="utf-8")

    def test_el_respaldo_sin_nada_guardado_sigue_siendo_local(self):
        s = self.fuente()
        i = s.find("SIN NADA GUARDADO")

        self.assertGreater(i, 0, "ha cambiado el bloque del respaldo")
        trozo = s[i:i + 2000]
        self.assertNotIn("anthropic", trozo.lower(),
                         "Anthropic se ha colado en el arranque por defecto")

    def test_y_no_entra_en_el_orden_de_respaldo_del_chat(self):
        """`fallback_order` es a donde salta el chat cuando su motor falla.
        Si Anthropic entra ahi, un fallo de llama.cpp acabaria cobrandole."""
        srv = (Path(__file__).parent.parent / "server.py").read_text(encoding="utf-8")
        i = srv.find("fallback_order = [")

        self.assertGreater(i, 0)
        self.assertNotIn("anthropic", srv[i:i + 200].lower(),
                         "un fallo local saltaria a un modelo de pago sin avisar")


if __name__ == "__main__":
    unittest.main(verbosity=2)

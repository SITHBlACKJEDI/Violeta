"""Violeta puede entrar en Anthropic con la sesión de Alfa, sin llave de API.

PEDIDO POR ALFA — 16 de octubre de 2026: «configuremos Violeta con la
autenticación de Anthropic a ver si logramos al seleccionar en el selector
Anthropic y sus modelos si nos funciona». Antes había dicho que si la API tenía
coste aparte de su plan, de momento no la usaría.

HAY DOS PUERTAS, Y NO SE ENTRA IGUAL POR LAS DOS:

    llave de API   x-api-key: sk-ant-...
    sesión OAuth   Authorization: Bearer <token corto>
                   anthropic-beta: oauth-2025-04-20     <- y ESTA no es opcional

La cabecera beta es el detalle que lo tumba todo si falta: hay endpoints que
funcionan sin ella, y `/v1/messages` --el único que usamos-- no. Convertir una
petición de llave a sesión es un cambio de CABECERAS, no de credencial.

EL TOKEN ES CORTO Y NO SE RENUEVA SOLO. Se le pide al CLI cada vez con
`ant auth print-credentials --access-token`, que lo refresca si hace falta. Por
eso no se guarda en disco ni se cachea mucho rato: lo que se guarda caduca.

Y LA TRAMPA NÚMERO UNO, que está escrita en la documentación del CLI: **el
perfil sólo se consulta si NO hay llave de API**. Una `ANTHROPIC_API_KEY` vieja
en el entorno gana siempre y en silencio, aunque esté vacía. Aquí se respeta
ese mismo orden a propósito, para que Violeta haga lo que hace todo lo demás
de su máquina y no una cosa distinta.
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


class BaseOAuth(unittest.TestCase):

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="violeta_oauth_"))
        self._antes = os.environ.get("VIOLETA_DATA_DIR")
        os.environ["VIOLETA_DATA_DIR"] = str(self.dir)
        # Sin llave en el entorno: es el caso que se prueba.
        self._llave = os.environ.pop("ANTHROPIC_API_KEY", None)

    def tearDown(self):
        if self._antes is None:
            os.environ.pop("VIOLETA_DATA_DIR", None)
        else:
            os.environ["VIOLETA_DATA_DIR"] = self._antes
        if self._llave is not None:
            os.environ["ANTHROPIC_API_KEY"] = self._llave

    def con_sesion(self, token="oat-de-mentira"):
        """El CLI contesta con un token. Lo que hace `ant` de verdad."""
        return patch("backends.anthropic_backend.token_de_sesion",
                     return_value=token)

    def con_llave(self, llave="sk-ant-de-mentira"):
        (self.dir / "anthropic.json").write_text(
            json.dumps({"llave": llave}), encoding="utf-8")


class LAS_CABECERAS_DE_LA_SESION(BaseOAuth):

    def test_el_token_va_en_Authorization_no_en_x_api_key(self):
        with self.con_sesion():
            h = AnthropicBackend()._cabeceras()

        self.assertEqual(h.get("Authorization"), "Bearer oat-de-mentira")
        self.assertNotIn("x-api-key", h)

    def test_Y_LLEVA_LA_CABECERA_BETA(self):
        """Sin ella `/v1/messages` no funciona. Es el detalle que lo tumba."""
        with self.con_sesion():
            h = AnthropicBackend()._cabeceras()

        self.assertEqual(h.get("anthropic-beta"), "oauth-2025-04-20")

    def test_sin_sesion_ni_llave_no_hay_cabeceras_de_credencial(self):
        with patch("backends.anthropic_backend.token_de_sesion", return_value=""):
            h = AnthropicBackend()._cabeceras()

        self.assertNotIn("Authorization", h)
        self.assertNotIn("x-api-key", h)


class LA_LLAVE_MANDA_SOBRE_LA_SESION(BaseOAuth):
    """Mismo orden que el CLI y los SDK. La trampa numero uno de su docu."""

    def test_con_llave_se_usa_la_llave(self):
        self.con_llave("sk-ant-la-buena")
        with self.con_sesion():
            h = AnthropicBackend()._cabeceras()

        self.assertEqual(h.get("x-api-key"), "sk-ant-la-buena")
        self.assertNotIn("Authorization", h)

    def test_y_con_llave_NO_se_molesta_al_CLI(self):
        """Lanzar un proceso por cada peticion cuando ya hay llave es tiempo
        regalado en cada mensaje."""
        self.con_llave()
        with patch("backends.anthropic_backend.token_de_sesion") as cli:
            AnthropicBackend()._cabeceras()

        cli.assert_not_called()


class ESTA_SANA_CON_CUALQUIERA_DE_LAS_DOS(BaseOAuth):

    def test_con_sesion_sola_ya_esta_viva(self):
        with self.con_sesion():
            self.assertTrue(AnthropicBackend().health_check())

    def test_sin_ninguna_esta_muerta(self):
        with patch("backends.anthropic_backend.token_de_sesion", return_value=""):
            self.assertFalse(AnthropicBackend().health_check())

    def test_y_el_aviso_nombra_LAS_DOS_salidas(self):
        """Decirle solo «pon la llave» le esconde la puerta que no cuesta."""
        with patch("backends.anthropic_backend.token_de_sesion", return_value=""):
            aviso = AnthropicBackend().generate("hola")["error"].lower()

        self.assertIn("anthropic.json", aviso)
        self.assertIn("ant auth login", aviso)


class EL_CLI_SE_LLAMA_BIEN(unittest.TestCase):
    """Dos cosas que la documentacion marca como trampas."""

    def fuente(self):
        return (Path(__file__).parent.parent / "backends"
                / "anthropic_backend.py").read_text(encoding="utf-8")

    def test_se_pide_el_token_pelado_no_el_JSON(self):
        """`print-credentials` SIN flags escupe el JSON entero, y meter eso en
        una cabecera da respuesta vacia o error de protocolo."""
        self.assertIn("--access-token", self.fuente())

    def test_no_se_guarda_en_disco(self):
        """El token caduca. Guardarlo seria guardar algo que manana no vale, y
        ademas es una credencial en un fichero que no hace falta."""
        s = self.fuente()
        i = s.find("def token_de_sesion")

        self.assertGreater(i, 0)
        self.assertNotIn("write_text", s[i:i + 1200])


if __name__ == "__main__":
    unittest.main(verbosity=2)

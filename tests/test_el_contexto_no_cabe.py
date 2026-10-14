"""«No cabe en el contexto» se dice en castellano y con los dos números.

EL CASO — 14 de octubre de 2026. Alfa bajó el contexto de llama.cpp a «medio»
y a partir de ahí el chat Y el modo agente fallaban los dos, con esto:

    El modelo falló en el paso 1: Error en llama.cpp: HTTPError:
    400 Client Error: Bad Request for url:
    http://127.0.0.1:8080/v1/chat/completions

Ni una palabra de lo que pasaba. Estuvimos buscando el fallo en el código de
hoy. Lo que llama.cpp devolvía en el cuerpo del 400, y que nadie leía, era
exactamente esto:

    request (12545 tokens) exceeds the available context size (8192 tokens),
    try increasing it

El prompt del agente con sus 25 herramientas declaradas son 12.545 tokens, y
el contexto estaba en 8.192. No cabía, y punto.

LA REGLA, que ya aplicamos a los errores de Ollama el 12 de octubre: un
volcado en inglés con una URL dentro no le dice a Alfa qué hacer. Aquí además
hay DOS NÚMEROS en el cuerpo del error --lo que hace falta y lo que hay-- y
son justo los que necesita para decidir a cuánto subirlo. Tirarlos y enseñar
«400 Bad Request» es tirar la respuesta y quedarse con la pregunta.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from backends.llamacpp_backend import explicar_fallo_llamacpp

CUERPO = ('{"error":{"code":400,"message":"request (12545 tokens) exceeds the '
          'available context size (8192 tokens), try increasing it",'
          '"type":"exceed_context_size_error","n_prompt_tokens":12545,'
          '"n_ctx":8192}}')


class UnError(Exception):
    """Lo que levanta `raise_for_status()`, con su respuesta pegada."""

    def __init__(self, texto, cuerpo=None):
        super().__init__(texto)
        if cuerpo is not None:
            class R:
                text = cuerpo
                status_code = 400
            self.response = R()


class NO_CABE_EN_EL_CONTEXTO(unittest.TestCase):

    def dicho(self):
        return explicar_fallo_llamacpp(
            UnError("400 Client Error: Bad Request for url: http://127.0.0.1:8080/v1/chat/completions",
                    CUERPO))

    def test_lo_dice_en_castellano(self):
        d = self.dicho().lower()

        self.assertIn("contexto", d)
        self.assertNotIn("bad request", d)

    def test_da_LOS_DOS_numeros(self):
        """Lo que hace falta y lo que hay. Son los que necesita para decidir."""
        d = self.dicho()

        self.assertIn("12.545", d.replace(",", "."))
        self.assertIn("8.192", d.replace(",", "."))

    def test_y_dice_DONDE_se_sube(self):
        """Un «no puedo» sin salida le deja atascado: misma regla que el aviso
        del reposo y que los errores de nube."""
        self.assertIn("laboratorio", self.dicho().lower())

    def test_no_enseña_la_url_por_dentro(self):
        self.assertNotIn("http", self.dicho())


class LO_QUE_NO_SE_TRAGA(unittest.TestCase):
    """Lo que no se entiende se sigue enseñando entero: tragárselo sería peor."""

    def test_un_400_de_otra_cosa_se_ve_tal_cual(self):
        d = explicar_fallo_llamacpp(UnError("400 Client Error", '{"error":{"message":"algo rarisimo"}}'))

        self.assertIn("algo rarisimo", d)

    def test_un_fallo_sin_respuesta_tampoco_revienta(self):
        d = explicar_fallo_llamacpp(UnError("se cayo la red"))

        self.assertIn("se cayo la red", d)


class EL_BACKEND_LA_USA(unittest.TestCase):
    """Que esté enchufada. Van trece."""

    def test_los_tres_sitios_que_arman_el_error_la_llaman(self):
        s = (Path(__file__).parent.parent / "backends"
             / "llamacpp_backend.py").read_text(encoding="utf-8")

        self.assertEqual(s.count("explicar_fallo_llamacpp(e)"), 3,
                         "alguno de los tres sigue enseñando el volcado crudo")


if __name__ == "__main__":
    unittest.main(verbosity=2)

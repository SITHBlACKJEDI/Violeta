"""El orden de la cadena de búsqueda, y por qué GitHub entró en ella.

Alfa, 10 de septiembre de 2026: «necesito que compruebes cómo está la función
de buscar en internet de Violeta, es importante que Violeta pueda hacer
búsquedas en internet».

Comprobadas las seis fuentes que no piden cuenta: las seis responden. Pero
salió un fallo de calidad real, y lo destapó su propia pregunta sobre Qwen3.8:

    «Qwen3.8 release»  ->  wikipedia  ->  el artículo genérico «Qwen»

Marginalia no encontró nada y Wikipedia —que casi siempre encuentra ALGO para
un nombre propio— cortó la cadena con una respuesta inútil. Mientras tanto,
GitHub tenía el repositorio oficial `QwenLM/Qwen3.8` con 4.095 estrellas, y
solo se llegaba a él nombrando la fuente a mano.

Estas pruebas no llaman a la red: comprueban el ORDEN, que es la decisión.
Una prueba que dependa de internet falla el día que no haya wifi y no dice
nada de nuestro código.
"""
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

from core import web  # noqa: E402


class ElOrdenDeLaCadena(unittest.TestCase):

    def setUp(self):
        self.orden = [n for n, _ in web._proveedores()]

    def test_github_esta_en_la_cadena(self):
        # Antes solo se llegaba nombrándolo a mano. En un proyecto sobre
        # modelos locales, media web útil está en GitHub.
        self.assertIn("repos", self.orden,
                      "GitHub fuera de la cadena: solo se llega nombrándolo")

    def test_wikipedia_va_ULTIMA(self):
        # Es la que nunca falla, y por eso es la peor primera: corta la cadena
        # con un artículo aproximado en vez de dejar que otra encuentre lo
        # bueno.
        self.assertEqual(self.orden[-1], "wikipedia")

    def test_github_va_DESPUES_del_buscador_general(self):
        # Una pregunta general no puede acabar en repositorios. Marginalia es
        # buscador web de verdad, así que va delante.
        self.assertLess(self.orden.index("marginalia"), self.orden.index("repos"))

    def test_github_va_ANTES_de_wikipedia(self):
        # Un repositorio con estrellas dice más de algo NUEVO que una
        # enciclopedia que todavía no lo ha escrito.
        self.assertLess(self.orden.index("repos"), self.orden.index("wikipedia"))

    def test_marginalia_siempre_esta(self):
        # No pide clave, ni cuenta, ni tarjeta. Es el suelo de la cadena.
        self.assertIn("marginalia", self.orden)

    def test_no_hay_fuentes_repetidas(self):
        self.assertEqual(len(self.orden), len(set(self.orden)))

    def test_todas_las_de_la_cadena_existen_como_fuente(self):
        for n in self.orden:
            with self.subTest(n):
                self.assertIn(n, web.FUENTES,
                              f"{n} está en la cadena y no en FUENTES: "
                              f"web_fuentes no lo sabría contar")


class ElPrimeroQueEncuentraGana(unittest.TestCase):
    """La cadena para en el primero con resultados. Es lo correcto y tiene una
    consecuencia que conviene tener escrita: una fuente que devuelve basura
    pero la devuelve, gana."""

    def test_para_en_el_primero_con_resultados(self):
        llamadas = []

        def vacia(c, m):
            llamadas.append("vacia")
            return {"success": True, "fuente": "vacia", "resultados": []}

        def buena(c, m):
            llamadas.append("buena")
            return {"success": True, "fuente": "buena",
                    "resultados": [{"titulo": "algo"}]}

        def nunca(c, m):
            llamadas.append("nunca")
            return {"success": True, "fuente": "nunca",
                    "resultados": [{"titulo": "no"}]}

        real_prov, real_leer, real_guardar = (
            web._proveedores, web._cache_leer, web._cache_guardar)
        web._proveedores = lambda: [("vacia", vacia), ("buena", buena), ("nunca", nunca)]
        web._cache_leer = lambda m: None
        web._cache_guardar = lambda m, r: None
        try:
            r = web.buscar("lo que sea", maximo=3)
        finally:
            web._proveedores, web._cache_leer, web._cache_guardar = (
                real_prov, real_leer, real_guardar)

        self.assertEqual(r["fuente"], "buena")
        self.assertEqual(llamadas, ["vacia", "buena"],
                         "siguió preguntando después de encontrar")

    def test_si_ninguna_encuentra_lo_dice_con_los_motivos(self):
        def vacia(c, m):
            return {"success": True, "resultados": []}

        real_prov, real_leer = web._proveedores, web._cache_leer
        web._proveedores = lambda: [("a", vacia), ("b", vacia)]
        web._cache_leer = lambda m: None
        try:
            r = web.buscar("nada de nada", maximo=3)
        finally:
            web._proveedores, web._cache_leer = real_prov, real_leer

        self.assertFalse(r["success"])
        self.assertIn("sin resultados", r["error"])

    def test_una_consulta_vacia_no_gasta_una_busqueda(self):
        for q in ("", "   ", None):
            with self.subTest(q=q):
                r = web.buscar(q)
                self.assertFalse(r["success"])


if __name__ == "__main__":
    unittest.main()

"""Un enlace que no se puede abrir no se enseña con sus corchetes a cuestas.

EL CASO — 13 de octubre de 2026. Alfa pidió el `INDICE.md` por el chat y
Violeta lo sacó perfecto... con esto en cada celda de la tabla:

    | Orientarte en 30 segundos | [LEEME_PRIMERO.md](LEEME_PRIMERO.md) | Casi nunca |

El nombre del fichero, repetido, entre corchetes y paréntesis. Siete veces en
una tabla y cuatro más en la lista de abajo.

NO ERA UN FALLO DEL RENDERIZADOR. `enlaceSeguro()` sólo deja pasar `http://` y
`https://`, y eso está bien y se queda: un enlace relativo en una burbuja de
chat no lleva a ninguna parte, y dejar pasar cualquier esquema --`file:`,
`javascript:`-- es por donde entran los problemas. Cuando no puede enlazar,
devolvía el markdown entero.

Correcto por dentro y ruidoso por fuera. Las dos cosas se pueden tener.

LA REGLA, que no esconde nada: si el texto del enlace y su destino son LO
MISMO --que es el caso de `[STATUS.md](STATUS.md)`, y el que ensucia-- se
enseña una sola vez. Si son distintos, se deja el markdown entero: ahí el
destino es información que Alfa no tiene de otra forma, y tragárselo sería
enseñar menos de lo que el modelo dijo.
"""
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

MD = Path(__file__).parent.parent / "ui" / "js" / "markdown.js"


class EL_FILTRO_DE_SEGURIDAD_NO_SE_TOCA(unittest.TestCase):
    """Lo que no puede perderse por limpiar la presentación."""

    def fuente(self):
        return MD.read_text(encoding="utf-8", errors="replace")

    def test_solo_http_y_https_se_vuelven_enlace(self):
        s = self.fuente()
        i = s.find("function enlaceSeguro")

        self.assertGreater(i, 0, "ha desaparecido el filtro de enlaces")
        self.assertIn("https?", s[i:i + 300],
                      "el filtro ya no exige http/https: entra cualquier esquema")


class UN_ENLACE_QUE_NO_ENLAZA_SE_ENSEÑA_LIMPIO(unittest.TestCase):
    """Se comprueba sobre el fuente porque es JavaScript y aquí no hay
    navegador. Lo que se vigila es que la rama exista, no el pixel."""

    def rama(self):
        s = MD.read_text(encoding="utf-8", errors="replace")
        i = s.find("enlaceSeguro(url.replace")   # la LLAMADA, no la definicion
        self.assertGreater(i, 0, "ha cambiado el reemplazo de enlaces")
        return s[i:i + 1600]

    def test_hay_una_rama_para_cuando_NO_se_puede_enlazar(self):
        """Antes esa rama devolvia `entero` a secas: el markdown crudo."""
        r = self.rama()

        self.assertIn("texto", r,
                      "cuando no puede enlazar sigue devolviendo el markdown entero")

    def test_y_distingue_si_el_texto_es_IGUAL_que_el_destino(self):
        """Es lo que separa «limpiar» de «esconder». Si son distintos, el
        destino es informacion y se queda."""
        r = self.rama()

        self.assertTrue(re.search(r"texto[\w.()]*\s*===?\s*url|url[\w.()]*\s*===?\s*texto", r),
                        f"no compara texto y destino: o ensucia o esconde\n{r[:300]}")


if __name__ == "__main__":
    unittest.main(verbosity=2)

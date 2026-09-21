# -*- coding: utf-8 -*-
"""Una vista del centro tapa el chat. TODAS, no cuatro de siete.

EL CASO — 21 de septiembre de 2026, probándola Alfa. Abrió Dimensión V y
Cerebro y le salió el botón «volver al final» flotando encima del panel, dos
veces y atravesado:

    «están haciendo estorbo, además de que cuando cambio de panel aparecen
     también en dimensión V y en cerebro están atravesados»

No era el botón. `ui/css/style.css` tenía la regla que oculta `.chat-main`
escrita a mano con TRES vistas dentro —biblioteca, tablero, laboratorio— y
`memoria`, `dimensionv` y `cerebro` se añadieron al mapa de `vistas.js`
después, sin acordarse de esta línea. Así que en esas tres el chat seguía
pintado debajo, y sus dos botones `position: sticky; z-index: 30` —el del chat
y el del terminal— salían por encima del panel nuevo.

ES EL FALLO QUE SE REPITE EN ESTE PROYECTO: la pieza está construida y no está
enchufada. Y la lista escrita a mano es justo el sitio donde se olvida.

POR QUÉ ESTA PRUEBA Y NO OTRA. Comprobar que hoy están las seis no sirve de
nada: lo que hace falta es que la SÉPTIMA vista que alguien añada rompa la
suite. Así que la prueba no lleva la lista dentro: la **lee de `vistas.js`** y
exige una regla para cada una. Si mañana entra `proyectos` en el mapa y nadie
toca el CSS, esto se pone rojo y dice qué falta.
"""
import re
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

VISTAS_JS = (RAIZ / "ui" / "js" / "vistas.js").read_text(encoding="utf-8")
CSS = (RAIZ / "ui" / "css" / "style.css").read_text(encoding="utf-8")


def vistas_declaradas() -> set:
    """Los nombres del mapa VISTAS de vistas.js, menos `chat`.

    Se lee del bloque `const VISTAS = { ... };` para no volver a escribir a
    mano una lista que ya existe: la copia es lo que se queda vieja.
    """
    i = VISTAS_JS.index("const VISTAS")
    bloque = VISTAS_JS[i:VISTAS_JS.index("};", i)]
    nombres = set(re.findall(r"^\s*([a-z][a-z0-9_]*)\s*:\s*\{", bloque, re.M))
    nombres.discard("chat")
    return nombres


class ElMapaSeLee(unittest.TestCase):

    def test_hay_mas_de_una_vista_y_estan_las_conocidas(self):
        # Si el parseo se rompiera, las demás pruebas pasarían vacías.
        v = vistas_declaradas()
        self.assertGreaterEqual(len(v), 6, f"leí {v}")
        for esperada in ("biblioteca", "tablero", "laboratorio", "memoria",
                         "dimensionv", "cerebro"):
            self.assertIn(esperada, v)


class CadaVistaTapaElChat(unittest.TestCase):

    def selectores_que_ocultan_el_chat(self) -> set:
        """Las vistas que el CSS oculta con `display: none` sobre `.chat-main`."""
        fuera = set()
        for bloque in re.findall(
                r"((?:\.app\[data-vista=\"[a-z0-9_]+\"\]\s*\.chat-main\s*,?\s*)+)\{([^}]*)\}",
                CSS):
            selector, cuerpo = bloque
            if re.search(r"display\s*:\s*none", cuerpo):
                fuera.update(re.findall(r'data-vista="([a-z0-9_]+)"', selector))
        return fuera

    def test_todas_las_vistas_del_centro_ocultan_el_chat(self):
        declaradas = vistas_declaradas()
        ocultan = self.selectores_que_ocultan_el_chat()
        faltan = sorted(declaradas - ocultan)
        self.assertFalse(
            faltan,
            "estas vistas del centro dejan el chat pintado debajo, y sus botones "
            f"sticky salen por encima: {faltan}. Añádelas a la regla de "
            "`.chat-main { display: none }` en ui/css/style.css.")

    def test_el_chat_no_se_oculta_a_si_mismo(self):
        self.assertNotIn("chat", self.selectores_que_ocultan_el_chat())


if __name__ == "__main__":
    unittest.main()

# -*- coding: utf-8 -*-
"""Volver del historial al presente: el botón estaba y no se podía ver.

Alfa, 15 de septiembre de 2026: «cuando yo subo en la historia de las respuestas
con el slide bar hay un momento donde ya leí lo que quería mirar y quiero volver
al último mensaje, a la línea del ahora».

El botón EXISTÍA —`botonVolverAbajo`, con su flecha y su scroll suave—, pero
sólo se encendía desde `irAbajo()`, que se llama **cuando llega contenido
nuevo**. En el caso que pidió Alfa no llega nada: la conversación está quieta y
él sube a releer. Así que el botón no aparecía nunca justo cuando hacía falta.

Y el rótulo decía siempre «sigue escribiendo», que describe el OTRO caso —el
que Violeta está generando y él se ha ido hacia arriba—. Con la conversación
parada, esa frase no significa nada.

Estas pruebas leen el JavaScript. No sustituyen a mirarlo en el navegador, pero
fijan lo que se rompería sin avisar: que nadie vuelva a quitar el listener, y
que el rótulo siga dependiendo de si hay algo generándose.
"""
import re
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

APP = (RAIZ / "ui" / "js" / "app.js").read_text(encoding="utf-8")
CSS = (RAIZ / "ui" / "css" / "style.css").read_text(encoding="utf-8")


class ApareceAlSubirConLaRueda(unittest.TestCase):

    def test_hay_un_vigilante_del_scroll(self):
        self.assertIn("function vigilarScroll", APP,
                      "el botón sólo aparece cuando llega texto nuevo, que es "
                      "justo cuando Alfa NO lo necesita")

    def test_escucha_el_evento_scroll_de_verdad(self):
        i = APP.index("function vigilarScroll")
        bloque = APP[i:i + 900]
        self.assertIn("addEventListener('scroll'", bloque)
        self.assertIn("botonVolverAbajo", bloque)

    def test_el_listener_es_pasivo_y_se_throttlea(self):
        # `scroll` dispara decenas de veces por gesto y aquí se toca el DOM.
        i = APP.index("function vigilarScroll")
        bloque = APP[i:i + 900]
        self.assertIn("passive", bloque)
        self.assertIn("requestAnimationFrame", bloque)

    def test_se_engancha_al_chat_Y_al_terminal_del_agente(self):
        # Los dos tienen historial que releer. El terminal más aún: una tanda
        # de doce pasos escribe sin parar.
        self.assertIn("vigilarScroll(chatMessages)", APP)
        self.assertRegex(APP, r"vigilarScroll\(\s*typeof cliOutput")

    def test_no_se_engancha_dos_veces_al_mismo_scroller(self):
        i = APP.index("function vigilarScroll")
        self.assertIn("dataset.vigilado", APP[i:i + 400],
                      "llamarlo dos veces apilaría listeners")


class ElRotuloDiceLoQuePasa(unittest.TestCase):

    def test_hay_un_hueco_para_cambiar_el_texto(self):
        self.assertIn("va-txt", APP,
                      "el rótulo está incrustado en el HTML y no se puede "
                      "cambiar sin rehacer el botón entero")

    def test_dice_volver_al_final_cuando_no_esta_generando(self):
        self.assertIn("'volver al final'", APP)

    def test_y_sigue_escribiendo_cuando_SI_esta_generando(self):
        self.assertIn("'sigue escribiendo'", APP)

    def test_el_rotulo_mira_isProcessing(self):
        i = APP.index("const txt = b.querySelector('.va-txt')")
        self.assertIn("isProcessing", APP[i:i + 400])

    def test_el_titulo_ya_no_promete_solo_el_final(self):
        self.assertIn("Volver al último mensaje", APP)


class SigueSiendoVisible(unittest.TestCase):
    """Si el estilo se pierde, el arreglo no sirve de nada."""

    @staticmethod
    def regla() -> str:
        """El cuerpo de `.volver-abajo`, hasta su llave de cierre.

        NI 400 NI 800 CARACTERES. Estas dos pruebas se escribieron mirando una
        ventana fija y han fallado DOS veces por eso, las dos sin que hubiera
        nada roto: la primera al crecer la regla, y el 21 de septiembre de 2026
        al añadirle un comentario de seis líneas que empujó el `z-index` más
        allá del carácter 800. Una prueba que se rompe cuando alguien comenta
        el código enseña a no comentarlo. Se lee la regla entera y se acabó.
        """
        i = CSS.index(".volver-abajo {")
        return CSS[i:CSS.index("}", i)]

    def test_el_boton_sigue_pegado_al_borde_de_abajo(self):
        self.assertIn("sticky", self.regla(),
                      "sin sticky hay que colocarlo a ojo, y el ojo se queda "
                      "viejo en cuanto crece el promptiador")

    def test_y_por_encima_de_lo_demas(self):
        m = re.search(r"z-index:\s*(\d+)", self.regla())
        self.assertIsNotNone(m, "sin z-index lo tapa el promptiador")
        self.assertGreaterEqual(int(m.group(1)), 10)


if __name__ == "__main__":
    unittest.main()

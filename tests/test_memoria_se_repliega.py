# -*- coding: utf-8 -*-
"""El despliegue de Memoria: sitio de verdad, Config fijo, y se cierra sola.

Alfa, 21 de septiembre de 2026, probándola: «en el panel izquierdo el botón
memoria y dimensión V y cerebro tienen un espacio extraño: cuando se despliega
el botón memoria para elegir los subbotones, lo uno aparece muy reducido
porque los botones de debajo están fijos. La idea mía sería que al clickear
memoria se desplegara y esos botones se corrieran hacia abajo sin correr el
botón configuración, el configuración queda fijo. Ya si no quiero usar el
botón de memoria, al dejar de estar ubicado ahí, después de unos segundos
debería replegarse solo».

LO QUE ESTABA MAL NO ERA LO QUE PARECÍA. Config ya estaba fijo —vive en
`.sidebar-footer`, fuera del scroll— y Dimensión V y Cerebro ya se corrían. El
culpable era `flex: 1 1 auto`, heredado de cuando la lista vivía en el panel
derecho y llenaba una columna entera: dentro de `.herramientas-lista` eso la
deja ENCOGERSE hasta nada. Medido en el navegador con 18 recuerdos dentro:
**10 px de alto**, con su propia barra de scroll dentro de la barra de la
columna. El `max-height` no servía de nada porque el problema era el mínimo.
Con `flex: 0 0 auto`: 430 px.

POR QUÉ ESTA PRUEBA MIRA EL CÓDIGO FUENTE. El comportamiento se comprobó donde
vive, en el navegador, y quedó medido: se repliega sola a los 6 s; NO se
repliega con el foco dentro de la lista, ni con la vista del centro en
`memoria`, ni con una ventana abierta; Config no se mueve. Lo que esto vigila
es otra cosa: que nadie quite uno de los cuatro frenos en un arreglo de
prisas. Los dos que fallaron al escribirlos están nombrados abajo, porque son
los dos que un futuro yo volvería a escribir mal.
"""
import re
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

VISTAS = (RAIZ / "ui" / "js" / "vistas.js").read_text(encoding="utf-8")
CSS = (RAIZ / "ui" / "css" / "style.css").read_text(encoding="utf-8")
HTML = (RAIZ / "ui" / "index.html").read_text(encoding="utf-8")


def bloque_repliegue() -> str:
    i = VISTAS.index("memoriaSeRepliegaSola")
    return VISTAS[i:]


class LaListaTieneSitio(unittest.TestCase):

    def regla(self) -> str:
        i = CSS.index(".herramientas-lista > .memory-list {")
        return CSS[i:CSS.index("}", i)]

    def test_NO_se_encoge_hasta_nada(self):
        # `flex: 1 1 auto` la dejaba en 10 px con 18 recuerdos dentro.
        self.assertRegex(self.regla(), r"flex:\s*0\s+0\s+auto",
                         "sin esto la lista se encoge y el max-height no sirve")

    def test_y_tiene_un_tope_generoso(self):
        m = re.search(r"max-height:\s*(\d+)vh", self.regla())
        self.assertIsNotNone(m, "sin tope, cien recuerdos empujan todo fuera")
        self.assertGreaterEqual(int(m.group(1)), 50,
                                "34vh era lo que Alfa llamó «muy reducido»")


class ConfigNoSeMueve(unittest.TestCase):

    def test_vive_fuera_de_la_lista_que_hace_scroll(self):
        # Es lo que lo mantiene fijo: si algún día se metiera dentro de
        # `.herramientas-lista`, se iría hacia abajo con los demás.
        i_pie = HTML.index('class="sidebar-footer"')
        i_lista = HTML.index('class="herramientas-lista"')
        i_cierre_nav = HTML.index('<div class="sidebar-footer"')
        self.assertGreater(i_pie, i_lista, "Config tiene que ir después de la lista")
        self.assertIn("btn-settings", HTML[i_cierre_nav:i_cierre_nav + 400])


class SeRepliegaSolaConSusFrenos(unittest.TestCase):

    def setUp(self):
        self.src = bloque_repliegue()

    def test_existe_y_tiene_una_espera_de_segundos_no_de_milisegundos(self):
        m = re.search(r"ESPERA_MS\s*=\s*(\d+)", self.src)
        self.assertIsNotNone(m, "no hay temporizador")
        self.assertGreaterEqual(int(m.group(1)), 4000,
                                "un panel que se cierra mientras lo lees es peor "
                                "que uno que se queda abierto")

    def test_freno_1_el_raton_encima(self):
        self.assertIn("matches(':hover')", self.src)
        self.assertIn("mouseenter", self.src)
        self.assertIn("mouseleave", self.src)

    def test_freno_2_el_foco_DENTRO_DE_LA_LISTA_y_no_en_el_boton(self):
        # ESTE SE ESCRIBIÓ MAL LA PRIMERA VEZ. Contaba también el foco del
        # botón, y pulsar un botón le da el foco: el propio clic que desplegaba
        # la lista dejaba el freno puesto para siempre y no se replegaba nunca.
        self.assertIn("lista.contains(foco)", self.src)
        self.assertNotIn("boton.contains(foco)", self.src,
                         "el clic que la abre le da el foco al botón: con este "
                         "freno nunca se cierra")

    def test_freno_3_no_mientras_la_vista_del_centro_sea_memoria(self):
        self.assertRegex(self.src, r"dataset\.vista\s*===\s*'memoria'")

    def test_freno_4_una_ventana_abierta_se_detecta_por_su_CLASE(self):
        # ESTE TAMBIÉN SE ESCRIBIÓ MAL. Con `:not([hidden])` casaba con las
        # diez ventanas CERRADAS del HTML —en esta aplicación se abren y se
        # cierran con `.active`— y el freno estaba puesto siempre. Un freno que
        # nunca suelta es lo mismo que no haber escrito la función.
        self.assertIn(".modal-overlay.active", self.src)
        self.assertNotIn(".modal-overlay:not([hidden])", self.src)

    def test_se_cierra_por_el_mismo_camino_que_un_clic_de_alfa(self):
        # Para que quede recordado en localStorage igual que si lo cerrara él.
        # Dos caminos para cerrar lo mismo se separan en cuanto se toque uno.
        self.assertIn("boton.click()", self.src)

    def test_al_desplegarla_se_trae_a_la_vista(self):
        self.assertIn("scrollIntoView", self.src)


if __name__ == "__main__":
    unittest.main()

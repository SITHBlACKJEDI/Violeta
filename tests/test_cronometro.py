# -*- coding: utf-8 -*-
"""El tiempo de cada respuesta, escrito al lado de la respuesta.

Alfa, 15 de septiembre de 2026: «me gustaría que se anotara en cada respuesta
del agente una miniatura de número contando el tiempo en que dio la respuesta,
tiempo total, para tener esa referencia».

POR QUÉ NO BASTABA LO QUE YA HABÍA. La barra de indicadores lleva un reloj EN
VIVO desde hace días, y sirve para saber si está trabajando. Pero **se reinicia
con la siguiente respuesta**, así que no se puede comparar la de ahora con la
de hace dos preguntas — y eso es exactamente lo que Alfa necesita ahora mismo,
que está decidiendo entre dos modelos por percepción.

El mismo día se midió por qué esa referencia hace falta: el tiempo hasta la
primera palabra del MISMO modelo iba de 4,9 a 66,9 segundos según la pregunta.
Sin el número escrito al lado, una impresión se forma con la última respuesta
que uno recuerde.
"""
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

APP = (RAIZ / "ui" / "js" / "app.js").read_text(encoding="utf-8")
CSS = (RAIZ / "ui" / "css" / "style.css").read_text(encoding="utf-8")


class ElAgenteLoApunta(unittest.TestCase):

    def test_marca_cuando_empieza_la_tanda(self):
        i = APP.index("async function runAgentInstruction")
        self.assertIn("arrancoTanda", APP[i:i + 1200])

    def test_y_lo_escribe_al_terminar(self):
        i = APP.index("Terminado · ${pasos}")
        self.assertIn("arrancoTanda", APP[i - 200:i + 300])


class ElChatTambien(unittest.TestCase):
    """Es donde Alfa mira más, y donde está comparando modelos."""

    def test_marca_cuando_empieza_el_turno(self):
        self.assertIn("const arrancoTurno = Date.now()", APP)

    def test_y_lo_sella_al_acabar(self):
        self.assertIn("sellarTiempo(arrancoTurno)", APP)

    def test_lo_pone_en_la_ULTIMA_burbuja_de_violeta(self):
        # Se busca al final y no se guarda una referencia: entre el principio
        # y el final del turno puede haber pasado un aviso de adjuntos, una
        # confirmación o un error, y cualquiera habría dejado la referencia
        # apuntando a la burbuja equivocada.
        i = APP.index("function sellarTiempo")
        bloque = APP[i:i + 900]
        self.assertIn("message.assistant", bloque)
        self.assertIn("burbujas.length - 1", bloque)

    def test_no_sella_dos_veces_la_misma(self):
        i = APP.index("function sellarTiempo")
        self.assertIn("querySelector('.msg-tiempo')", APP[i:i + 900])


class SeLeeDeUnVistazo(unittest.TestCase):

    def test_segundos_por_debajo_del_minuto(self):
        # «161 s» hay que dividirlo mentalmente. Esto es una referencia para
        # comparar, no un dato que nadie vaya a sumar.
        i = APP.index("function relojCorto")
        bloque = APP[i:i + 400]
        self.assertIn("s < 60", bloque)
        self.assertIn("' s'", bloque)

    def test_y_minutos_por_encima(self):
        i = APP.index("function relojCorto")
        self.assertIn("padStart(2, '0')", APP[i:i + 400])

    def test_los_numeros_no_bailan_de_ancho(self):
        # Sin esto, «9 s» y «11 s» mueven el bloque entero cada vez.
        i = CSS.index(".msg-tiempo {")
        self.assertIn("tabular-nums", CSS[i:i + 600])

    def test_es_una_miniatura_y_no_le_quita_sitio_al_texto(self):
        i = CSS.index(".msg-tiempo {")
        bloque = CSS[i:i + 600]
        self.assertIn("font-size: 9.5px", bloque)
        self.assertIn("text-align: right", bloque)



class ElMarcadorDeVelocidad(unittest.TestCase):
    """Alfa, 16 de septiembre: los tok/s FUERA del avatar.

    Estaban DENTRO del canvas, y competían con la rejilla en movimiento: hubo
    que ponerles un fondo oscuro detrás para que no parpadearan cada vez que
    les pasaba una línea por debajo. Eso ya era la señal de que estaban en el
    sitio equivocado — una pieza que necesita defenderse del fondo es una pieza
    que no va en ese fondo.

    La BARRITA del velocímetro se queda dentro: ésa sí pertenece al dibujo, es
    el suelo-carretera y sólo tiene sentido sobre la rejilla.
    """

    def setUp(self):
        self.html = (RAIZ / "ui" / "index.html").read_text(encoding="utf-8")
        self.css = (RAIZ / "ui" / "css" / "style.css").read_text(encoding="utf-8")
        self.cuentas = (RAIZ / "ui" / "js" / "cuentas.js").read_text(encoding="utf-8")
        self.avatar = (RAIZ / "ui" / "js" / "avatar.js").read_text(encoding="utf-8")

    def test_esta_fuera_del_canvas(self):
        i = self.html.index('id="avatar-canvas"')
        j = self.html.index('id="marcador-velocidad"')
        self.assertLess(i, j, "sigue dentro del dibujo")
        self.assertIn("</div>", self.html[i:j], "no salió del contenedor")

    def test_el_avatar_ya_no_dibuja_la_cifra(self):
        self.assertNotIn("cifraDelSuelo", self.avatar)
        self.assertNotIn("' tok/s'", self.avatar)

    def test_pero_la_barrita_del_velocimetro_se_queda(self):
        # Ésa sí pertenece al dibujo: es el suelo-carretera.
        self.assertIn("barraDelSuelo", self.avatar)

    def test_los_digitos_no_bailan_de_ancho(self):
        # Sin esto el marcador se mueve solo al pasar de 9,9 a 10,1, y un
        # salpicadero que baila no se lee.
        i = self.css.index(".marcador-n {")
        self.assertIn("tabular-nums", self.css[i:i + 700])

    def test_tiene_pinta_de_display_y_no_de_numero_suelto(self):
        # «Formato numérico muy elegante tipo letra digital», dijo Alfa.
        i = self.css.index(".marcador-n {")
        bloque = self.css[i:i + 700]
        self.assertIn("text-shadow", bloque, "sin brillo no parece un display")
        self.assertIn("monospace", bloque)

    def test_SIN_DATO_no_enseña_un_cero(self):
        # Un marcador a cero dice «parada»; lo que pasa es que todavía no se
        # sabe. Son cosas distintas y enseñar la equivocada es peor que no
        # enseñar nada.
        i = self.cuentas.index("function marcador")
        bloque = self.cuentas[i:i + 1600]
        self.assertIn("caja.hidden = true", bloque)

    def test_el_dato_sale_de_las_cuentas_DEL_MOTOR(self):
        self.assertIn("VioletaCuentas.leer('chat')", self.cuentas)
        self.assertIn("alLlegar", self.cuentas)

if __name__ == "__main__":
    unittest.main()

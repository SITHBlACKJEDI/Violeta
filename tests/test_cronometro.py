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


if __name__ == "__main__":
    unittest.main()

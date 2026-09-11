"""El techo de tokens y lo que se espera por él.

Alfa, 11 de septiembre de 2026: «estás demorada en respuesta hoy». Lo dijo
antes que ningún número, y tenía razón: midiendo otra cosa salió que en 2 de
cada 3 mensajes el modelo se comía el presupuesto ENTERO razonando y devolvía
la respuesta vacía tras casi siete minutos.

    4096    v1  25s  resp  551 car   eval  323  stop
            v2 389s  resp    0 car   eval 4096  length
            v3 399s  resp    0 car   eval 4096  length

    8192    v1  49s  resp 1179 car   eval  602  stop
            v2 192s  resp 1136 car   eval 2131  stop
            v3  56s  resp  943 car   eval  678  stop

ES LA TERCERA VEZ QUE ESTE NÚMERO SE QUEDA CORTO, siempre por lo mismo: el
techo incluye el razonamiento, el razonamiento crece con el prompt, y el
prompt crece cada vez que Violeta aprende a hacer algo.

Y la primera vez que al subirlo se rompía otra cosa: `ESPERA_CHAT` eran 120
segundos, calculados cuando el techo era pequeño. Subir el techo sin tocarla
habría matado por timeout justo las respuestas de 192 y 389 segundos que el
techo nuevo venía a salvar — un fallo cambiado por otro.

Esto es lo que fija que las dos piezas no se vuelvan a separar.
"""
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

from backends import ollama_backend as ob  # noqa: E402


class LaEsperaSaleDelTecho(unittest.TestCase):
    """El comentario del módulo ya lo decía; ahora además se cumple."""

    def test_se_espera_lo_que_tarda_el_techo_en_generarse(self):
        # Si se espera menos de lo que el techo permite generar, el freno de
        # arriba y el de abajo se contradicen: uno deja escribir 8.192 tokens
        # y el otro corta antes de que acaben de llegar.
        for techo, espera in ((ob.TECHO_TOKENS, ob.ESPERA_CHAT),
                              (ob.TECHO_AGENTE, ob.ESPERA_AGENTE)):
            with self.subTest(techo=techo):
                minimo = techo / ob.TOK_S_LENTO
                self.assertGreaterEqual(
                    espera, minimo,
                    f"se espera {espera}s pero generar {techo} tokens a "
                    f"{ob.TOK_S_LENTO} tok/s son {minimo:.0f}s")

    def test_las_dos_esperas_se_calculan_igual(self):
        # Eran dos numeros a mano y se desincronizaron.
        self.assertEqual(ob.ESPERA_CHAT, ob._espera(ob.TECHO_TOKENS))
        self.assertEqual(ob.ESPERA_AGENTE, ob._espera(ob.TECHO_AGENTE))

    def test_al_subir_el_techo_sube_la_espera(self):
        # La prueba de que ya no hay que acordarse de mover la otra.
        self.assertGreater(ob._espera(16384), ob._espera(8192))


class ElTechoDejaSitioParaPENSAR_Y_CONTESTAR(unittest.TestCase):
    """Medido: el modelo a veces gasta 2.131 tokens antes de escribir nada."""

    # Lo peor observado razonando, con la respuesta que salio bien detras.
    RAZONAMIENTO_MEDIDO = 2131
    RESPUESTA_TIPICA = 500

    def test_cabe_el_peor_razonamiento_medido_y_una_respuesta(self):
        self.assertGreater(
            ob.TECHO_TOKENS, self.RAZONAMIENTO_MEDIDO + self.RESPUESTA_TIPICA,
            "el techo no deja sitio para el peor razonamiento medido mas una "
            "respuesta normal, y cuando no llega no devuelve media respuesta: "
            "devuelve NINGUNA")

    def test_el_chat_no_tiene_menos_aire_que_el_agente(self):
        # El chat es donde Alfa pasa el 90% del tiempo. Que el agente pudiera
        # pensar el doble que ella hablando era al reves de lo que hace falta.
        self.assertGreaterEqual(ob.TECHO_TOKENS, ob.TECHO_AGENTE // 2)


class LaVentanaSIGUE_MANDANDO(unittest.TestCase):
    """Subir el techo no puede pedir mas de lo que cabe en la ventana."""

    def test_el_techo_se_recorta_a_la_mitad_de_la_ventana(self):
        # Pedir mas tokens de salida de los que caben no es ambicioso: es
        # imposible, y el motor lo resuelve tirando el principio del prompt.
        o = ob.opciones(0.7, agente=False, modelo="")
        self.assertEqual(o["num_predict"], ob.TECHO_TOKENS)
        # Con una ventana declarada, manda la ventana.
        from unittest.mock import patch
        with patch("core.ficha.ventana", return_value=4096):
            o = ob.opciones(0.7, agente=False, modelo="loquesea")
        self.assertLessEqual(o["num_predict"], 2048)


if __name__ == "__main__":
    unittest.main()

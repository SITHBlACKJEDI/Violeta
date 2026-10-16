"""El hilo de sucesos: lo que pasa en Violeta se entera quien esté mirando.

PEDIDO POR ALFA — 16 de octubre de 2026: «sale el mensaje que escribo en
telegram en el chat de la aplicación pero sólo cuando recargo el navegador, no
sale instantáneamente, no veo trabajar a Violeta».

Y era exactamente eso. Violeta ya tenía streaming, pero TODO ERA POR PETICIÓN:
la página abre un stream *para el turno que ella misma lanza*. Un mensaje que
entra por Telegram escribe en la sesión y no se lo cuenta a nadie, así que la
pestaña abierta no se entera hasta que se recarga.

Esto es lo de en medio que faltaba: un sitio donde publicar lo que pasa, sin
que quien lo publica sepa quién mira. El canal no tiene que conocer la
interfaz, y la interfaz no tiene que preguntar cada segundo.

LAS DOS REGLAS QUE NO PUEDEN FALLAR:

1. **Publicar nunca puede romper el turno.** Si no hay nadie escuchando, o un
   oyente está muerto, o la cola está llena, da igual: el mensaje de Alfa se
   contesta. Un avisador que tumba lo que venía a avisar no vale nada.

2. **Nadie crece sin límite.** Una pestaña que se deja abierta en segundo
   plano, o un navegador que se cerró sin avisar, dejan una cola que nadie
   vacía. Se tira lo VIEJO, no lo nuevo: lo que acaba de pasar es justo lo que
   hay que enseñar cuando vuelva a mirar.
"""
import sys
import threading
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from core import sucesos  # noqa: E402


class Base(unittest.TestCase):

    def setUp(self):
        sucesos.vaciar()

    def tearDown(self):
        sucesos.vaciar()


class LO_QUE_SE_PUBLICA_LLEGA(Base):

    def test_un_oyente_recibe_lo_publicado(self):
        q = sucesos.suscribirse()

        sucesos.publicar("mensaje", texto="hola", de="telegram")

        e = q.get(timeout=1)
        self.assertEqual(e["tipo"], "mensaje")
        self.assertEqual(e["texto"], "hola")
        self.assertEqual(e["de"], "telegram")

    def test_les_llega_a_TODOS(self):
        """Dos pestañas abiertas son dos oyentes, y las dos tienen que pintar."""
        a, b = sucesos.suscribirse(), sucesos.suscribirse()

        sucesos.publicar("pensando")

        self.assertEqual(a.get(timeout=1)["tipo"], "pensando")
        self.assertEqual(b.get(timeout=1)["tipo"], "pensando")

    def test_el_que_se_va_deja_de_recibir(self):
        q = sucesos.suscribirse()
        sucesos.darse_de_baja(q)

        sucesos.publicar("mensaje", texto="hola")

        self.assertEqual(sucesos.cuantos(), 0)

    def test_cada_suceso_trae_CUANDO_paso(self):
        """Sin la hora, la interfaz no puede ordenar lo que llega tarde."""
        q = sucesos.suscribirse()

        sucesos.publicar("mensaje", texto="hola")

        self.assertIn("cuando", q.get(timeout=1))


class PUBLICAR_NUNCA_ROMPE_EL_TURNO(Base):
    """Un avisador que tumba lo que venía a avisar no vale nada."""

    def test_sin_nadie_escuchando_no_pasa_nada(self):
        sucesos.publicar("mensaje", texto="hola")   # no levanta

    def test_un_dato_que_no_se_puede_serializar_tampoco(self):
        """La interfaz lo recibe como JSON. Un objeto raro no puede tumbar el
        turno de Alfa: se publica lo que se pueda."""
        q = sucesos.suscribirse()

        sucesos.publicar("mensaje", texto="hola", bicho=object())

        self.assertEqual(q.get(timeout=1)["texto"], "hola")

    def test_un_oyente_atascado_no_frena_a_los_demas(self):
        lleno = sucesos.suscribirse()
        for i in range(sucesos.TOPE_COLA + 50):
            sucesos.publicar("relleno", n=i)
        sano = sucesos.suscribirse()

        sucesos.publicar("mensaje", texto="hola")

        # El sano lo recibe el primero: su cola estaba vacia.
        self.assertEqual(sano.get(timeout=1)["texto"], "hola")
        self.assertLessEqual(lleno.qsize(), sucesos.TOPE_COLA)


class NADIE_CRECE_SIN_LIMITE(Base):

    def test_la_cola_tiene_tope(self):
        q = sucesos.suscribirse()

        for i in range(sucesos.TOPE_COLA + 200):
            sucesos.publicar("relleno", n=i)

        self.assertLessEqual(q.qsize(), sucesos.TOPE_COLA)

    def test_y_se_tira_lo_VIEJO_no_lo_nuevo(self):
        """Lo que acaba de pasar es justo lo que hay que enseñar."""
        q = sucesos.suscribirse()

        for i in range(sucesos.TOPE_COLA + 200):
            sucesos.publicar("relleno", n=i)

        ultimo = None
        while not q.empty():
            ultimo = q.get_nowait()
        self.assertEqual(ultimo["n"], sucesos.TOPE_COLA + 199,
                         "ha tirado lo nuevo y ha guardado lo viejo")


class SE_PUEDE_USAR_DESDE_VARIOS_HILOS(Base):
    """El canal de Telegram publica desde SU hilo, no desde el de la web."""

    def test_publicar_desde_otro_hilo_llega_igual(self):
        q = sucesos.suscribirse()
        t = threading.Thread(target=lambda: sucesos.publicar("mensaje", texto="desde fuera"))
        t.start()
        t.join(2)

        self.assertEqual(q.get(timeout=1)["texto"], "desde fuera")


if __name__ == "__main__":
    unittest.main(verbosity=2)

# -*- coding: utf-8 -*-
"""«El martes», «la semana pasada», «ayer»: qué periodo es eso.

Alfa, 24 de septiembre de 2026, auditando la memoria: «ella debería poder
responder cualquier cosa de los días pasados o de lo que se ha hecho o de lo
que ha memorizado». Medido ese día, no podía. Los datos tenían su fecha —los
doce episodios, las veintiséis entradas del diario, los diez hechos— pero
`search("2026-09-21")` devolvía **cero resultados** aunque había entradas de
ese día, porque la búsqueda sólo miraba los textos y nunca la marca de tiempo.
La información estaba y la puerta no existía.

ESTE MÓDULO MIRA HACIA ATRÁS, Y ESO NO ES UN DETALLE. `alarmas.cuando()`
interpreta el futuro: «el martes» para una alarma es el martes que viene. Aquí
«el martes» es el martes que pasó, porque a la memoria se le pregunta por lo
que ya ocurrió. Son dos vocabularios distintos con las mismas palabras, y
mezclarlos en una función daría la respuesta correcta la mitad de las veces,
que es la peor proporción posible.

Y LA REGLA DE SIEMPRE: lo que no se entiende devuelve `None`. Contestar sobre
un periodo inventado es la forma más cara de equivocarse aquí, porque la
respuesta suena igual de segura tanto si el periodo era el que pedías como si
no.

EL RELOJ VA FIJADO EN TODAS LAS PRUEBAS. Hoy mismo, a las 22:33, una prueba
que medía contra `datetime.now()` falló por cruzar la medianoche después de
haber pasado toda la tarde en verde. Una prueba que acierta según la hora a la
que se corra no prueba el código: prueba el reloj.
"""
import sys
import unittest
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

from core.fechas import periodo

# Jueves 24 de septiembre de 2026, a las 15:00. Jueves a propósito: deja
# lunes, martes y miércoles detrás dentro de la misma semana, que es donde se
# rompen las cuentas de «esta semana» y «el martes».
JUEVES = datetime(2026, 9, 24, 15, 0, 0)


class LosDiasSueltos(unittest.TestCase):

    def test_hoy_es_el_dia_entero(self):
        desde, hasta = periodo("hoy", ahora=JUEVES)

        self.assertEqual(desde, datetime(2026, 9, 24, 0, 0, 0))
        self.assertEqual(hasta.date(), datetime(2026, 9, 24).date())
        self.assertEqual((hasta.hour, hasta.minute), (23, 59))

    def test_ayer(self):
        desde, hasta = periodo("ayer", ahora=JUEVES)

        self.assertEqual(desde.date(), datetime(2026, 9, 23).date())
        self.assertEqual(hasta.date(), datetime(2026, 9, 23).date())

    def test_anteayer(self):
        desde, _ = periodo("anteayer", ahora=JUEVES)

        self.assertEqual(desde.date(), datetime(2026, 9, 22).date())


class LosDiasPorSuNOMBRE(unittest.TestCase):
    """«El martes» mira ATRÁS, que es lo contrario de una alarma."""

    def test_el_martes_es_el_martes_que_PASO(self):
        desde, _ = periodo("el martes", ahora=JUEVES)

        self.assertEqual(desde.date(), datetime(2026, 9, 22).date())

    def test_el_lunes_tambien_es_de_esta_semana(self):
        desde, _ = periodo("lunes", ahora=JUEVES)

        self.assertEqual(desde.date(), datetime(2026, 9, 21).date())

    def test_un_dia_que_aun_no_ha_llegado_es_el_de_la_semana_PASADA(self):
        # Jueves preguntando por «el viernes»: el viernes de esta semana aún
        # no ha ocurrido, así que en memoria sólo puede ser el anterior.
        desde, _ = periodo("el viernes", ahora=JUEVES)

        self.assertEqual(desde.date(), datetime(2026, 9, 18).date())

    def test_hoy_mismo_por_su_nombre_es_hoy(self):
        desde, _ = periodo("el jueves", ahora=JUEVES)

        self.assertEqual(desde.date(), JUEVES.date())

    def test_con_acento_o_sin_el(self):
        a, _ = periodo("el miércoles", ahora=JUEVES)
        b, _ = periodo("miercoles", ahora=JUEVES)

        self.assertEqual(a, b)


class LasSemanasYLosMeses(unittest.TestCase):

    def test_esta_semana_empieza_el_LUNES(self):
        desde, hasta = periodo("esta semana", ahora=JUEVES)

        self.assertEqual(desde.date(), datetime(2026, 9, 21).date())
        self.assertEqual(desde.weekday(), 0)
        self.assertGreaterEqual(hasta.date(), JUEVES.date())

    def test_la_semana_pasada_es_la_anterior_entera(self):
        desde, hasta = periodo("la semana pasada", ahora=JUEVES)

        self.assertEqual(desde.date(), datetime(2026, 9, 14).date())
        self.assertEqual(hasta.date(), datetime(2026, 9, 20).date())

    def test_este_mes_empieza_el_dia_uno(self):
        desde, _ = periodo("este mes", ahora=JUEVES)

        self.assertEqual(desde.date(), datetime(2026, 9, 1).date())

    def test_el_mes_pasado_es_agosto_entero(self):
        desde, hasta = periodo("el mes pasado", ahora=JUEVES)

        self.assertEqual(desde.date(), datetime(2026, 8, 1).date())
        self.assertEqual(hasta.date(), datetime(2026, 8, 31).date())


class LosUltimosDias(unittest.TestCase):

    def test_los_ultimos_tres_dias(self):
        desde, hasta = periodo("los últimos 3 días", ahora=JUEVES)

        self.assertEqual(desde.date(), datetime(2026, 9, 22).date())
        self.assertEqual(hasta.date(), JUEVES.date())

    def test_tambien_sin_articulo_ni_acentos(self):
        desde, _ = periodo("ultimos 7 dias", ahora=JUEVES)

        self.assertEqual(desde.date(), datetime(2026, 9, 18).date())


class LasFechasEXACTAS(unittest.TestCase):

    def test_en_ISO(self):
        desde, hasta = periodo("2026-09-21", ahora=JUEVES)

        self.assertEqual(desde.date(), datetime(2026, 9, 21).date())
        self.assertEqual(hasta.date(), datetime(2026, 9, 21).date())

    def test_como_lo_escribe_una_persona(self):
        desde, _ = periodo("21 de septiembre", ahora=JUEVES)

        self.assertEqual(desde.date(), datetime(2026, 9, 21).date())

    def test_con_el_ano_dicho(self):
        desde, _ = periodo("3 de agosto de 2026", ahora=JUEVES)

        self.assertEqual(desde.date(), datetime(2026, 8, 3).date())

    def test_un_dia_del_mes_que_aun_no_ha_llegado_es_del_mes_PASADO(self):
        # Día 30 preguntado un 24: el 30 de este mes no ha ocurrido.
        desde, _ = periodo("el 30", ahora=JUEVES)

        self.assertEqual(desde.date(), datetime(2026, 8, 30).date())


class NoSeADIVINA(unittest.TestCase):
    """La regla que vale más que todas las de arriba juntas."""

    def test_lo_que_no_se_entiende_devuelve_None(self):
        for texto in ("cuando pueda", "hace tiempo", "el otro día", "pronto", ""):
            with self.subTest(texto):
                self.assertIsNone(periodo(texto, ahora=JUEVES))

    def test_un_numero_suelto_no_es_una_fecha(self):
        self.assertIsNone(periodo("42", ahora=JUEVES))

    def test_None_tampoco_revienta(self):
        self.assertIsNone(periodo(None, ahora=JUEVES))


class ElPeriodoSeDICE(unittest.TestCase):
    """Para que la respuesta diga SOBRE QUÉ contestó, no sólo qué encontró."""

    def test_un_dia_suelto_se_nombra_por_su_dia(self):
        dicho = __import__("core.fechas", fromlist=["legible"]).legible(
            *periodo("ayer", ahora=JUEVES))

        self.assertIn("23", dicho)
        self.assertIn("septiembre", dicho)

    def test_un_rango_dice_las_dos_puntas(self):
        from core.fechas import legible
        dicho = legible(*periodo("la semana pasada", ahora=JUEVES))

        self.assertIn("14", dicho)
        self.assertIn("20", dicho)


if __name__ == "__main__":
    unittest.main()

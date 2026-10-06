# -*- coding: utf-8 -*-
"""«¿Qué hicimos el martes?» — la pregunta que no tenía respuesta.

EL CASO — 24 de septiembre de 2026, auditando la memoria porque Alfa lo pidió:
«ella debería poder responder cualquier cosa de los días pasados o de lo que
se ha hecho o de lo que ha memorizado». Se midió, y el resultado fue exacto:

    search("2026-09-21")      ->  0 resultados
    search("martes")          ->  0 resultados
    search("21 de septiembre")->  0 resultados

Había entradas de ese día. Doce episodios, veintiséis del diario, diez hechos,
**todos con su marca de tiempo**. Lo que no existía era una sola función que
mirase esa marca: `search()` recorre `summary`, `key`, `value`, `name`,
`description` y `observation`, y nunca `timestamp`.

Es el mismo animal que el índice de memoria y que la elección de herramienta:
**la información estaba y no había forma de encontrarla.** Un dato que no se
puede consultar no está guardado, está enterrado.

LO QUE ESTE ARCHIVO FIJA, Y ES MÁS QUE «QUE FUNCIONE LA BÚSQUEDA»:

1. Se busca en TODAS las categorías con fecha, no sólo en el diario. Si el
   martes se guardó un hecho y se cerró una sesión, las dos cosas pasaron el
   martes y las dos tienen que salir.
2. La respuesta dice **sobre qué periodo** contestó. Sin eso, un «no hay nada»
   deja sin saber si el periodo entendido era el que se pedía, y un
   malentendido de fechas se disfraza de memoria vacía.
3. Un periodo sin nada dice que no hay nada **de ese periodo**, y no se
   inventa vecinos ni amplía el rango en silencio para tener algo que decir.
"""
import shutil
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

from tests.base import VioletaTestCase
from core.memory import Memory

JUEVES = datetime(2026, 9, 24, 15, 0, 0)
MARTES = datetime(2026, 9, 22, 11, 0, 0)
LUNES = datetime(2026, 9, 21, 9, 0, 0)


class ConHistoria(VioletaTestCase):
    """Una memoria con cosas de varios días, escritas con su fecha."""

    def setUp(self):
        super().setUp()
        self.m = Memory()
        self.m.set_user_name("Alfa")
        # Se escribe directo en el almacén con la fecha que toca: los métodos
        # de alta sellan con `datetime.now()`, y aquí hace falta el pasado.
        self.m._data["daily_log"] += [
            {"entry": "Cerrado el Gauntlet Zero", "category": "trabajo",
             "timestamp": MARTES.isoformat()},
            {"entry": "Repasada la lista de Operiva", "category": "trabajo",
             "timestamp": LUNES.isoformat()},
        ]
        self.m._data["facts"].append(
            {"key": "modelo_por_defecto", "value": "ornith-1.5-35b",
             "source": "chat", "user": "Alfa", "timestamp": MARTES.isoformat()})
        self.m._data["episodes"].append(
            {"summary": "Tema: medir el agente. 14 mensajes", "user": "Alfa",
             "timestamp": MARTES.isoformat()})
        self.m._data["learning"].append(
            {"observation": "Alfa prefiere que le diga lo que no puedo",
             "category": "estilo", "about_user": True, "user": "Alfa",
             "timestamp": JUEVES.isoformat()})
        self.m.save()


class ContestaPorFECHA(ConHistoria):

    def test_el_martes_devuelve_lo_del_martes(self):
        r = self.m.por_fecha("el martes", ahora=JUEVES)

        textos = str(r["resultados"])
        self.assertIn("Gauntlet Zero", textos)
        self.assertIn("ornith-1.5-35b", textos)

    def test_y_NO_devuelve_lo_de_otros_dias(self):
        r = self.m.por_fecha("el martes", ahora=JUEVES)

        self.assertNotIn("Operiva", str(r["resultados"]), "se coló lo del lunes")
        self.assertNotIn("lo que no puedo", str(r["resultados"]), "se coló lo de hoy")

    def test_mira_TODAS_las_categorias_con_fecha(self):
        # El martes hubo diario, un hecho y un episodio. Los tres cuentan.
        r = self.m.por_fecha("el martes", ahora=JUEVES)

        tipos = {x["type"] for x in r["resultados"]}
        self.assertIn("daily_log", tipos)
        self.assertIn("fact", tipos)
        self.assertIn("episode", tipos)

    def test_una_fecha_exacta_tambien_vale(self):
        r = self.m.por_fecha("2026-09-22", ahora=JUEVES)

        self.assertIn("Gauntlet Zero", str(r["resultados"]))

    def test_un_rango_junta_los_dias(self):
        r = self.m.por_fecha("esta semana", ahora=JUEVES)

        textos = str(r["resultados"])
        self.assertIn("Gauntlet Zero", textos)   # martes
        self.assertIn("Operiva", textos)          # lunes
        self.assertIn("lo que no puedo", textos)  # jueves

    def test_salen_ordenados_del_mas_viejo_al_mas_nuevo(self):
        r = self.m.por_fecha("esta semana", ahora=JUEVES)

        fechas = [x["cuando"] for x in r["resultados"]]
        self.assertEqual(fechas, sorted(fechas))


class DiceSOBRE_QUE_contesto(ConHistoria):
    """Sin esto, un «no hay nada» esconde un malentendido de fechas."""

    def test_la_respuesta_nombra_el_periodo(self):
        r = self.m.por_fecha("el martes", ahora=JUEVES)

        self.assertIn("22", r["periodo"])
        self.assertIn("septiembre", r["periodo"])

    def test_un_periodo_VACIO_lo_dice_y_no_inventa_vecinos(self):
        r = self.m.por_fecha("2026-01-05", ahora=JUEVES)

        self.assertEqual(r["total"], 0)
        self.assertEqual(r["resultados"], [])
        self.assertIn("5", r["periodo"])
        self.assertIn("enero", r["periodo"])

    def test_lo_que_no_se_entiende_se_dice_y_no_se_busca(self):
        r = self.m.por_fecha("cuando pueda", ahora=JUEVES)

        self.assertFalse(r["success"])
        self.assertIn("cuando pueda", r["error"])
        self.assertNotIn("resultados", r)


class ElTEXTO_y_la_FECHA_juntos(ConHistoria):
    """«¿Qué dijimos de Operiva la semana pasada?» es dos filtros, no uno."""

    def test_se_puede_filtrar_tambien_por_texto(self):
        r = self.m.por_fecha("esta semana", consulta="Operiva", ahora=JUEVES)

        self.assertEqual(r["total"], 1)
        self.assertIn("Operiva", str(r["resultados"]))

    def test_si_el_texto_no_esta_en_ese_periodo_da_cero(self):
        r = self.m.por_fecha("el martes", consulta="Operiva", ahora=JUEVES)

        self.assertEqual(r["total"], 0)


class LaHerramientaLoEXPONE(ConHistoria):
    """De nada sirve la puerta si Violeta no sabe que existe.

    Es el fallo que más se repite en este proyecto: la pieza construida y no
    enchufada. Esta clase es el seguro.
    """

    def test_memoria_buscar_acepta_cuando(self):
        from core.herramientas.memoria import MemoriaBuscar
        h = MemoriaBuscar()
        h.ahora = JUEVES   # el reloj clavado: si no, la prueba caduca el lunes

        r = h.ejecutar({"cuando": "el martes"}, ".")

        self.assertTrue(r["success"], r)
        self.assertIn("Gauntlet Zero", str(r))

    def test_lo_que_lee_el_modelo_dice_el_periodo(self):
        from core.herramientas.memoria import MemoriaBuscar
        h = MemoriaBuscar()
        h.ahora = JUEVES   # el reloj clavado: si no, la prueba caduca el lunes
        r = h.ejecutar({"cuando": "el martes"}, ".")

        visto = h.para_modelo({"result": r})

        self.assertIn("septiembre", visto)
        self.assertIn("Gauntlet Zero", visto)

    def test_y_un_periodo_vacio_se_lo_dice_sin_que_lo_invente(self):
        from core.herramientas.memoria import MemoriaBuscar
        h = MemoriaBuscar()
        h.ahora = JUEVES   # el reloj clavado: si no, la prueba caduca el lunes
        r = h.ejecutar({"cuando": "2026-01-05"}, ".")

        visto = h.para_modelo({"result": r})

        self.assertIn("No hay nada", visto)
        self.assertIn("enero", visto)

    def test_el_reloj_clavado_llega_HASTA_la_memoria(self):
        """El seguro del seguro: que `ahora` no se quede en el camino.

        `por_fecha` aceptaba `ahora` desde el 26 de septiembre y la herramienta
        no se lo pasaba. Nadie lo vio porque las pruebas que entraban por aquí
        usaban el reloj de verdad y esa semana coincidía. Si alguien vuelve a
        soltar el hilo, esto se pone rojo el mismo día y no el lunes siguiente.
        """
        from core.herramientas.memoria import MemoriaBuscar
        h = MemoriaBuscar()

        h.ahora = JUEVES                                   # jueves 24-sep
        con = h.ejecutar({"cuando": "el martes"}, ".")     # -> martes 22
        h.ahora = JUEVES + timedelta(days=7)               # jueves 1-oct
        sin = h.ejecutar({"cuando": "el martes"}, ".")     # -> martes 29, vacío

        self.assertIn("Gauntlet Zero", str(con))
        self.assertEqual(sin["total"], 0,
                         "el reloj no llega a la memoria: `ahora` se pierde")

    def test_la_descripcion_le_dice_que_puede_preguntar_por_dias(self):
        from core.herramientas.memoria import MemoriaBuscar
        d = MemoriaBuscar.descripcion.lower()

        self.assertIn("cuando", d)
        for palabra in ("ayer", "semana"):
            self.assertIn(palabra, d, f"falta «{palabra}»")


if __name__ == "__main__":
    unittest.main()


class SeLEE_COMO_SE_HABLA(ConHistoria):
    """Dos defectos que sólo se ven ejecutando, no leyendo el código.

    Al probar contra la memoria real del 24 de septiembre salió esto:

        2 de el 21 de septiembre
        daily_log · {'entry': 'Sesión finalizada: Tema: ...', 'category': ...}

    «de el» no es español —es «del»—, y un diccionario crudo en la respuesta
    es una fuga de implementación: el modelo lo lee y se lo puede enseñar a
    Alfa tal cual, con las llaves y las comillas incluidas.
    """

    def leer(self, cuando):
        from core.herramientas.memoria import MemoriaBuscar
        h = MemoriaBuscar()
        h.ahora = JUEVES   # el reloj clavado: si no, la prueba caduca el lunes
        return h, h.ejecutar({"cuando": cuando}, ".")

    def test_no_dice_DE_EL_sino_DEL(self):
        h, r = self.leer("el martes")

        visto = h.para_modelo({"result": r})

        self.assertNotIn("de el ", visto)
        self.assertNotIn("De el ", visto)
        self.assertIn("Del ", visto)

    def test_el_resumen_tampoco(self):
        h, r = self.leer("el martes")

        self.assertNotIn("de el ", h.resumen({"result": r}))

    def test_un_rango_tambien_se_lee_bien(self):
        h, r = self.leer("esta semana")

        visto = h.para_modelo({"result": r})

        self.assertNotIn("De del", visto)
        self.assertRegex(visto, r"Del \d+ al \d+")

    def test_el_DIARIO_se_lee_como_una_frase_no_como_un_diccionario(self):
        h, r = self.leer("el martes")

        visto = h.para_modelo({"result": r})

        self.assertIn("Cerrado el Gauntlet Zero", visto)
        self.assertNotIn("{'entry'", visto)
        self.assertNotIn("'category'", visto)

    def test_y_lleva_su_etiqueta_en_castellano(self):
        from core.herramientas.memoria import lineas_de_resultados
        lineas = lineas_de_resultados([
            {"type": "daily_log",
             "data": {"entry": "Cerrado el Gauntlet Zero", "category": "trabajo"}}])

        self.assertTrue(lineas[0].startswith("diario · "), lineas[0])

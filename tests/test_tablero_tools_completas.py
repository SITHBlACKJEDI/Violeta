# -*- coding: utf-8 -*-
"""Las cinco herramientas de tablero, y sobre todo cuándo NO tocan nada.

EL DÍA — 15 de septiembre de 2026. Violeta le dijo a Alfa: «para crear o
eliminar tareas necesito tu confirmación explícita». **Eliminar no existía.** De
33 herramientas sólo había dos de tablero, `tareas_ver` y `tareas_crear`, y las
funciones `mover`, `editar` y `borrar` llevaban en `core/tareas.py` desde
siempre, sin nadie que las llamara. El patrón de la semana, por sexta vez.

EL PROBLEMA DE DISEÑO, que no era obvio: las tareas tienen un `id` interno que
el modelo NUNCA VE —`tareas_ver` le da textos—. Si las herramientas pidieran el
id, se lo inventaría. Así que aceptan **un trozo del texto**, comparado en plano
(sin acentos, en minúsculas) porque el modelo escribe «boton» donde pone
«Botón».

Y de ahí sale la regla que más se prueba aquí: **si el trozo encaja con más de
una tarea, no se toca ninguna.** Un borrado que acierta el 90 % de las veces no
es una herramienta, es una trampa: el 10 % restante se lleva trabajo de Alfa y
nadie se entera hasta que lo busca.
"""
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

from core import tareas  # noqa: E402
from core.herramientas.varias import (  # noqa: E402
    TareasBorrar, TareasEditar, TareasMover)


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="viotab_"))
        p = patch.object(tareas, "ARCHIVO", self.dir / "tareas.json")
        p.start()
        self.addCleanup(p.stop)
        self.addCleanup(shutil.rmtree, self.dir, True)

    def estado_de(self, trozo):
        for t in tareas.listar("", "")["tareas"]:
            if trozo.lower() in t["texto"].lower():
                return t["estado"]
        return None


class NoTocarNadaCuandoNoSeEstaSeguro(Base):
    """Lo más importante del archivo."""

    def test_si_el_texto_encaja_con_DOS_no_mueve_ninguna(self):
        tareas.crear("Botón de parar el modo agente")
        tareas.crear("Botón de parar el chat")

        r = TareasMover().ejecutar({"tarea": "boton de parar",
                                    "estado": "hecha"}, ".")

        self.assertFalse(r["success"])
        self.assertIn("2 tareas", r["error"])
        self.assertEqual(self.estado_de("modo agente"), "por_hacer")
        self.assertEqual(self.estado_de("el chat"), "por_hacer")

    def test_y_enseña_las_candidatas_para_poder_elegir(self):
        # Un «no puedo» sin decir entre cuáles obliga a otra vuelta del modelo.
        tareas.crear("Revisar los logs del servidor")
        tareas.crear("Revisar los logs del agente")

        r = TareasMover().ejecutar({"tarea": "revisar los logs",
                                    "estado": "hecha"}, ".")

        self.assertIn("servidor", r["error"])
        self.assertIn("agente", r["error"])

    def test_BORRAR_ambiguo_tampoco_borra_nada(self):
        # El caso caro: aquí un acierto del 90 % pierde trabajo de Alfa.
        tareas.crear("Escribir el manual")
        tareas.crear("Escribir el diario")

        r = TareasBorrar().ejecutar({"tarea": "escribir el"}, ".")

        self.assertFalse(r["success"])
        self.assertEqual(len(tareas.listar("", "")["tareas"]), 2)

    def test_una_tarea_que_no_existe_lo_dice_y_ya(self):
        tareas.crear("Algo")
        r = TareasMover().ejecutar({"tarea": "comprar pan", "estado": "hecha"}, ".")
        self.assertFalse(r["success"])
        self.assertIn("comprar pan", r["error"])

    def test_sin_decir_que_tarea_no_hace_nada(self):
        tareas.crear("Algo")
        for h in (TareasMover(), TareasEditar(), TareasBorrar()):
            r = h.ejecutar({"tarea": "  "}, ".")
            self.assertFalse(r["success"], h.nombre)


class MoverDeColumna(Base):

    def test_mueve_la_que_es(self):
        tareas.crear("Escribir el diario de Violeta")
        r = TareasMover().ejecutar({"tarea": "diario de violeta",
                                    "estado": "en_curso"}, ".")
        self.assertTrue(r["success"])
        self.assertEqual(self.estado_de("diario"), "en_curso")

    def test_encuentra_aunque_el_modelo_escriba_sin_acentos(self):
        # El modelo escribe «boton»; la tarea dice «Botón».
        tareas.crear("Botón de parar el agente")
        r = TareasMover().ejecutar({"tarea": "boton de parar",
                                    "estado": "hecha"}, ".")
        self.assertTrue(r["success"])

    def test_acepta_como_dice_la_gente_que_algo_esta_terminado(self):
        # «terminada», «completada», «lista»… rechazar por no acertar la palabra
        # exacta cuesta una vuelta entera del modelo para una sinonimia.
        for palabra in ("terminada", "completada", "hecho", "lista"):
            tareas.crear(f"Tarea {palabra}")
            r = TareasMover().ejecutar({"tarea": f"tarea {palabra}",
                                        "estado": palabra}, ".")
            self.assertTrue(r["success"], palabra)
            self.assertEqual(self.estado_de(palabra), "hecha", palabra)

    def test_una_columna_inventada_se_rechaza_diciendo_cuales_hay(self):
        tareas.crear("Algo")
        r = TareasMover().ejecutar({"tarea": "algo", "estado": "en la nevera"}, ".")
        self.assertFalse(r["success"])
        self.assertIn("en_revision", r["error"])

    def test_el_resultado_le_dice_al_modelo_DONDE_quedo(self):
        tareas.crear("Algo pendiente")
        r = TareasMover().ejecutar({"tarea": "algo pendiente",
                                    "estado": "en_revision"}, ".")
        self.assertIn("revis", TareasMover().para_modelo(r))


class EditarYBorrar(Base):

    def test_editar_cambia_solo_lo_que_se_le_pasa(self):
        tareas.crear("El texto viejo", None, "normal", "")
        r = TareasEditar().ejecutar({"tarea": "texto viejo",
                                     "prioridad": "alta"}, ".")
        self.assertTrue(r["success"])
        t = tareas.listar("", "")["tareas"][0]
        self.assertEqual(t["prioridad"], "alta")
        self.assertEqual(t["texto"], "El texto viejo")

    def test_editar_sin_decir_QUE_cambiar_avisa_en_vez_de_callar(self):
        tareas.crear("Algo")
        r = TareasEditar().ejecutar({"tarea": "algo"}, ".")
        self.assertFalse(r["success"])
        self.assertIn("qué cambiar", r["error"])

    def test_borrar_dice_CUAL_se_fue(self):
        # «Borrada» a secas no le dice a Alfa cuál. El texto se guarda ANTES de
        # borrar, porque después ya no hay de dónde sacarlo.
        tareas.crear("La que sobra")
        r = TareasBorrar().ejecutar({"tarea": "la que sobra"}, ".")
        self.assertIn("La que sobra", TareasBorrar().para_modelo(r))
        self.assertEqual(len(tareas.listar("", "")["tareas"]), 0)


class LoQuePideConfirmacion(unittest.TestCase):

    def test_borrar_y_editar_piden_permiso_y_mover_no(self):
        from core.agent_mode import herramientas_todas
        por_nombre = {t["name"]: t for t in herramientas_todas()}
        self.assertTrue(por_nombre["tareas_borrar"]["requires_confirm"],
                        "borra sin preguntar")
        self.assertTrue(por_nombre["tareas_editar"]["requires_confirm"])
        # Mover es reversible y es lo que más se hace: pedir permiso cada vez
        # que Alfa dice «ya está» convierte la herramienta en un estorbo.
        self.assertFalse(por_nombre["tareas_mover"]["requires_confirm"])

    def test_las_CINCO_estan_registradas(self):
        from core.agent_mode import herramientas_todas
        hay = {t["name"] for t in herramientas_todas()}
        faltan = {"tareas_ver", "tareas_crear", "tareas_mover",
                  "tareas_editar", "tareas_borrar"} - hay
        self.assertFalse(faltan, f"sin registrar: {faltan}")


if __name__ == "__main__":
    unittest.main()

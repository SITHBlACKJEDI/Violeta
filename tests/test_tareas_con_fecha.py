# -*- coding: utf-8 -*-
"""Una tarea con fecha, que es lo que convierte el tablero en una agenda.

Alfa, 24 de septiembre de 2026: quiere que Violeta «no le deje olvidar
absolutamente nada de lo que tiene que hacer». Auditado ese mismo día, el
tablero tenía **160 tareas y CERO con fecha de vencimiento**: los campos eran
texto, estado, prioridad, etiquetas, nota y la fecha de creación. Eso no es una
agenda, es una lista. Una lista no te avisa.

LO QUE NO HAY QUE CONSTRUIR, Y ES LA MITAD DEL TRABAJO. El motor de avisos ya
existe entero en `core/alarmas.py`: entiende «en 20 minutos» y «a las 15:30»,
las marca al vencer, y el reloj de la interfaz las consulta solo. Aquí no se
escribe un segundo sistema de recordatorios —dos relojes que se pueden
contradecir es el fallo que ya cazamos en `_sincronizar`—: se **enchufa** el
que hay.

LAS DOS REGLAS QUE DAN FORMA A TODO ESTE ARCHIVO:

1. **La alarma sigue a la tarea.** Si la tarea se completa, se borra o cambia
   de fecha, su alarma hace lo mismo. Una alarma huérfana que suena por una
   tarea que hiciste ayer es peor que no tener alarmas: enseña a ignorarlas, y
   a las tres veces ya nadie mira ninguna.
2. **No se adivina la fecha.** Si no se entiende cuándo, se dice y no se pone
   nada. Es la misma regla que ya tiene `alarmas.cuando()` y por el mismo
   motivo: en un recordatorio se confía, así que uno puesto a una hora
   inventada hace más daño que la ausencia.
"""
import shutil
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

from core import alarmas, tareas


class BaseConFecha(unittest.TestCase):
    """Tablero y alarmas, los dos en carpeta propia: esto no toca los datos de Alfa."""

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="viofecha_"))
        p1 = patch.object(tareas, "ARCHIVO", self.dir / "tareas.json")
        p1.start()
        self.addCleanup(p1.stop)
        p2 = patch.object(alarmas, "_ruta", lambda: self.dir / "alarmas.json")
        p2.start()
        self.addCleanup(p2.stop)
        self.addCleanup(shutil.rmtree, self.dir, True)

    def alarmas_de(self, tid):
        return [a for a in alarmas.listar(incluir_sonadas=True)["alarmas"]
                if a.get("tarea") == tid]


class UnaTareaPuedeTenerFecha(BaseConFecha):

    def test_nace_con_vencimiento_y_lo_guarda_en_ISO(self):
        r = tareas.crear("llamar al gestor", vence="mañana a las 9")

        self.assertTrue(r["success"], r)
        vence = r["tarea"]["vence"]
        self.assertTrue(vence, "la tarea no guardó el vencimiento")
        # ISO y no el texto: lo que se guarda tiene que poder compararse.
        d = datetime.fromisoformat(vence)
        self.assertEqual(d.hour, 9)
        self.assertEqual(d.date(), (datetime.now() + timedelta(days=1)).date())

    def test_tambien_acepta_una_fecha_ya_hecha(self):
        cuando = (datetime.now() + timedelta(days=3)).replace(microsecond=0)

        r = tareas.crear("renovar el dominio", vence=cuando.isoformat())

        self.assertEqual(datetime.fromisoformat(r["tarea"]["vence"]), cuando)

    def test_una_tarea_SIN_fecha_sigue_naciendo_igual(self):
        # Hay 160 tareas sin fecha en el tablero real. Ninguna puede romperse.
        r = tareas.crear("mirar el repo de Karpathy")

        self.assertTrue(r["success"])
        self.assertIsNone(r["tarea"]["vence"])
        self.assertEqual(self.alarmas_de(r["tarea"]["id"]), [])

    def test_se_le_puede_poner_la_fecha_despues(self):
        t = tareas.crear("pagar la luz")["tarea"]

        r = tareas.editar(t["id"], vence="en 2 horas")

        self.assertTrue(r["success"], r)
        self.assertTrue(r["tarea"]["vence"])

    def test_y_se_le_puede_QUITAR(self):
        t = tareas.crear("pagar la luz", vence="en 2 horas")["tarea"]

        r = tareas.editar(t["id"], vence="")

        self.assertIsNone(r["tarea"]["vence"])
        self.assertEqual(self.alarmas_de(t["id"]), [], "quedó la alarma huérfana")


class NoSeAdivinaLaFecha(BaseConFecha):

    def test_lo_que_no_se_entiende_NO_se_inventa(self):
        r = tareas.crear("algo importante", vence="cuando pueda")

        self.assertFalse(r["success"])
        self.assertIn("cuando pueda", r["error"])

    def test_y_la_tarea_NO_se_crea_a_medias(self):
        # Crear la tarea sin la fecha que pidió es peor que no crearla: cree
        # que le va a avisar y no le va a avisar.
        tareas.crear("algo importante", vence="cuando pueda")

        self.assertEqual(tareas.listar()["tareas"], [])

    def test_el_error_dice_COMO_se_escribe(self):
        r = tareas.crear("algo", vence="ni idea")

        self.assertTrue(any(p in r["error"].lower()
                            for p in ("mañana", "a las", "en 20 minutos")),
                        r["error"])


class LaAlarmaSigueALaTarea(BaseConFecha):
    """La regla que hace que los recordatorios se sigan mirando."""

    def test_poner_fecha_pone_alarma_con_el_texto_de_la_tarea(self):
        t = tareas.crear("llamar a Marc", vence="en 30 minutos")["tarea"]

        ms = self.alarmas_de(t["id"])

        self.assertEqual(len(ms), 1)
        self.assertIn("llamar a Marc", ms[0]["texto"])

    def test_completar_la_tarea_QUITA_su_alarma(self):
        t = tareas.crear("llamar a Marc", vence="en 30 minutos")["tarea"]

        tareas.marcar(t["id"], hecha=True)

        self.assertEqual(self.alarmas_de(t["id"]), [],
                         "sonaría por algo ya hecho")

    def test_borrar_la_tarea_QUITA_su_alarma(self):
        t = tareas.crear("llamar a Marc", vence="en 30 minutos")["tarea"]

        tareas.borrar(t["id"])

        self.assertEqual(self.alarmas_de(t["id"]), [])

    def test_cambiar_la_fecha_NO_deja_dos_alarmas(self):
        t = tareas.crear("llamar a Marc", vence="en 30 minutos")["tarea"]

        tareas.editar(t["id"], vence="en 3 horas")

        ms = self.alarmas_de(t["id"])
        self.assertEqual(len(ms), 1, f"quedaron {len(ms)} alarmas")

    def test_y_la_alarma_que_queda_es_la_NUEVA(self):
        t = tareas.crear("llamar a Marc", vence="en 30 minutos")["tarea"]

        tareas.editar(t["id"], vence="en 3 horas")

        falta = datetime.fromisoformat(self.alarmas_de(t["id"])[0]["vence"]) - datetime.now()
        self.assertGreater(falta, timedelta(hours=2))

    def test_desmarcar_una_tarea_hecha_le_devuelve_la_alarma(self):
        # Si la vuelve a poner en marcha, el recordatorio vuelve con ella.
        t = tareas.crear("llamar a Marc", vence="en 30 minutos")["tarea"]
        tareas.marcar(t["id"], hecha=True)

        tareas.marcar(t["id"], hecha=False)

        self.assertEqual(len(self.alarmas_de(t["id"])), 1)

    def test_una_alarma_suya_no_se_lleva_por_delante_las_de_Alfa(self):
        alarmas.poner("sacar la pizza", segundos=600)
        t = tareas.crear("llamar a Marc", vence="en 30 minutos")["tarea"]

        tareas.borrar(t["id"])

        quedan = [a["texto"] for a in alarmas.listar()["alarmas"]]
        self.assertIn("sacar la pizza", quedan)


class QueVENCE(BaseConFecha):
    """Lo que hace que el tablero conteste «¿qué tengo hoy?» en vez de volcar 160."""

    # EL RELOJ SE FIJA, Y NO ES UN CAPRICHO. La primera versión de estas
    # pruebas medía contra `datetime.now()` y creaba una tarea a «+3 horas».
    # Pasaba por la mañana y fallaba a las once de la noche, porque a esa hora
    # tres horas después ya es mañana. Una prueba que acierta según la hora a
    # la que se corra no prueba nada: prueba el reloj.
    AHORA = datetime(2026, 9, 24, 10, 0, 0)

    def setUp(self):
        super().setUp()
        self.hoy = tareas.crear("entregar el informe",
                                vence=(self.AHORA + timedelta(hours=3)).isoformat())["tarea"]
        self.manana = tareas.crear("comprar el regalo",
                                   vence=(self.AHORA + timedelta(days=1)).isoformat())["tarea"]
        self.lejos = tareas.crear("renovar el dominio",
                                  vence=(self.AHORA + timedelta(days=20)).isoformat())["tarea"]
        self.sin = tareas.crear("mirar un repo")["tarea"]

    def test_lo_que_vence_hoy_es_solo_lo_de_hoy(self):
        ids = [t["id"] for t in tareas.por_vencer(dias=0, ahora=self.AHORA)["tareas"]]

        self.assertEqual(ids, [self.hoy["id"]])

    def test_lo_de_esta_madrugada_YA_ES_MANANA(self):
        # A las diez de la noche, «dentro de tres horas» no es hoy. Que la
        # respuesta sea incómoda no la hace incorrecta.
        noche = datetime(2026, 9, 24, 22, 0, 0)
        t = tareas.crear("cerrar el servidor",
                         vence=(noche + timedelta(hours=3)).isoformat())["tarea"]

        ids = [x["id"] for x in tareas.por_vencer(dias=0, ahora=noche)["tareas"]]

        self.assertNotIn(t["id"], ids)
        self.assertIn(t["id"], [x["id"] for x in tareas.por_vencer(dias=1, ahora=noche)["tareas"]])

    def test_en_siete_dias_entra_lo_de_manana_y_no_lo_de_dentro_de_veinte(self):
        ids = [t["id"] for t in tareas.por_vencer(dias=7, ahora=self.AHORA)["tareas"]]

        self.assertIn(self.manana["id"], ids)
        self.assertNotIn(self.lejos["id"], ids)

    def test_las_que_no_tienen_fecha_NO_aparecen(self):
        ids = [t["id"] for t in tareas.por_vencer(dias=30, ahora=self.AHORA)["tareas"]]

        self.assertNotIn(self.sin["id"], ids)

    def test_salen_ordenadas_por_cuando_vencen(self):
        ts = tareas.por_vencer(dias=30, ahora=self.AHORA)["tareas"]

        self.assertEqual([t["id"] for t in ts],
                         [self.hoy["id"], self.manana["id"], self.lejos["id"]])

    def test_una_tarea_HECHA_ya_no_vence(self):
        tareas.marcar(self.hoy["id"], hecha=True)

        self.assertEqual(tareas.por_vencer(dias=0, ahora=self.AHORA)["tareas"], [])


class LoQueSEPASO(BaseConFecha):
    """«Se te pasó esto» es la frase que justifica todo el mecanismo."""

    AHORA = datetime(2026, 9, 24, 10, 0, 0)

    def setUp(self):
        super().setUp()
        self.tarde = tareas.crear(
            "mandar la factura",
            vence=(self.AHORA - timedelta(days=3)).isoformat())["tarea"]
        self.aTiempo = tareas.crear(
            "entregar el informe",
            vence=(self.AHORA + timedelta(days=2)).isoformat())["tarea"]

    def test_lo_vencido_y_sin_hacer_se_puede_pedir(self):
        ids = [t["id"] for t in tareas.vencidas(ahora=self.AHORA)["tareas"]]

        self.assertEqual(ids, [self.tarde["id"]])

    def test_lo_vencido_pero_HECHO_no_cuenta(self):
        tareas.marcar(self.tarde["id"], hecha=True)

        self.assertEqual(tareas.vencidas(ahora=self.AHORA)["tareas"], [])

    def test_dice_cuantos_dias_lleva_esperando(self):
        t = tareas.vencidas(ahora=self.AHORA)["tareas"][0]

        self.assertEqual(t["dias_de_retraso"], 3)


if __name__ == "__main__":
    unittest.main()


class LaFechaSeDICE_COMO_SE_HABLA(unittest.TestCase):
    """Un ISO en una respuesta de chat es una fuga de implementación.

    Alfa no piensa en `2026-09-26T09:00:00`, piensa en «el viernes». Y el
    artículo va dentro del ayudante y no fuera: la primera versión lo ponía
    fuera y salió **«Le avisaré el mañana a las 09:00»**, que no es español.
    Lo cazó ejercitar la herramienta de verdad, no leer el código.
    """

    def setUp(self):
        from core.herramientas.varias import _cuando_legible
        self.legible = _cuando_legible
        self.hoy = datetime.now().replace(hour=9, minute=0, second=0, microsecond=0)

    def test_hoy_y_manana_van_SIN_articulo(self):
        self.assertEqual(self.legible(self.hoy.isoformat()), "hoy a las 09:00")
        self.assertEqual(self.legible((self.hoy + timedelta(days=1)).isoformat()),
                         "mañana a las 09:00")

    def test_dentro_de_la_semana_se_dice_por_su_dia(self):
        d = self.hoy + timedelta(days=3)
        dicho = self.legible(d.isoformat())

        self.assertTrue(dicho.startswith("el "), dicho)
        self.assertIn("a las 09:00", dicho)

    def test_mas_lejos_se_dice_con_el_dia_del_mes(self):
        d = self.hoy + timedelta(days=40)
        dicho = self.legible(d.isoformat())

        self.assertIn(str(d.day), dicho)
        self.assertNotIn("T", dicho, "se coló el ISO")

    def test_lo_que_no_es_una_fecha_no_revienta(self):
        self.assertEqual(self.legible("cualquier cosa"), "cualquier cosa")
        self.assertEqual(self.legible(None), "None")

    def test_el_mensaje_al_modelo_esta_en_castellano_correcto(self):
        from core.herramientas.varias import TareasCrear
        r = {"success": True, "tarea": {"texto": "llamar al gestor",
                                        "vence": (self.hoy + timedelta(days=1)).isoformat()}}

        dicho = TareasCrear().para_modelo({"result": r})

        self.assertIn("mañana a las 09:00", dicho)
        self.assertNotIn("el mañana", dicho)

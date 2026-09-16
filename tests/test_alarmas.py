# -*- coding: utf-8 -*-
"""Reloj, cronómetro y alarmas, y avisos en el escritorio de Windows.

Alfa, 16 de septiembre de 2026, mientras trabajaba en otro proyecto.

SON TRES COSAS Y SÓLO UNA TIENE SERVIDOR. El reloj es la hora del sistema y el
navegador ya la sabe. El cronómetro cuenta mientras Alfa mira, y si cierra la
pestaña se acabó la medición igual. Una **alarma** se pone ahora para que suene
luego: si viviera sólo en el navegador, cerrar la pestaña la borraría — y una
alarma que se pierde al cerrar una ventana no es una alarma, es un recordatorio
que hay que recordar.

LO QUE MÁS SE PRUEBA AQUÍ es entender **cuándo**. «Avísame en 20 minutos» tiene
que crear una alarma de verdad; si Violeta contesta «vale» y no pasa nada, eso
es exactamente un asistente que no sirve. Y lo que NO se entiende se dice, no
se adivina: una alarma puesta a una hora inventada es peor que no ponerla,
porque se confía en ella.
"""
import os
import shutil
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="vioalarm_")
        self._antes = os.environ.get("VIOLETA_DATA_DIR")
        os.environ["VIOLETA_DATA_DIR"] = self.dir
        self.addCleanup(self._restaurar)

    def _restaurar(self):
        if self._antes is None:
            os.environ.pop("VIOLETA_DATA_DIR", None)
        else:
            os.environ["VIOLETA_DATA_DIR"] = self._antes
        shutil.rmtree(self.dir, ignore_errors=True)


class EntenderCuando(unittest.TestCase):
    """Como lo dice la gente, no como le conviene a un parser."""

    AHORA = datetime(2026, 9, 16, 11, 0, 0)

    def _c(self, texto):
        from core.alarmas import cuando
        return cuando(texto, self.AHORA)

    def test_en_20_minutos(self):
        self.assertEqual(self._c("avísame en 20 minutos").strftime("%H:%M"), "11:20")

    def test_dentro_de_2_horas(self):
        self.assertEqual(self._c("dentro de 2 horas").strftime("%H:%M"), "13:00")

    def test_media_hora_y_hora_y_media(self):
        self.assertEqual(self._c("en media hora").strftime("%H:%M"), "11:30")
        self.assertEqual(self._c("en hora y media").strftime("%H:%M"), "12:30")

    def test_a_las_y_media(self):
        self.assertEqual(self._c("a las 15:30").strftime("%H:%M"), "15:30")

    def test_una_hora_YA_PASADA_es_mañana(self):
        # «a las 9» dicho a las once significa mañana. Poner una alarma en el
        # pasado no significa nada.
        r = self._c("recuérdame a las 9")
        self.assertEqual(r.day, 17)
        self.assertEqual(r.strftime("%H:%M"), "09:00")

    def test_mañana_a_las_8(self):
        r = self._c("mañana a las 8")
        self.assertEqual(r.day, 17)
        self.assertEqual(r.strftime("%H:%M"), "08:00")

    def test_lo_que_no_se_entiende_NO_se_adivina(self):
        # Una alarma puesta a una hora inventada es peor que no ponerla:
        # se confía en ella.
        for t in ("cuando salga la luna", "más tarde", "pronto", ""):
            self.assertIsNone(self._c(t), t)

    def test_una_hora_imposible_no_cuela(self):
        self.assertIsNone(self._c("a las 47:99"))


class PonerYQuitar(Base):

    def test_poner_con_lenguaje_natural(self):
        from core.alarmas import listar, poner
        r = poner("sacar la pizza en 20 minutos")
        self.assertTrue(r["success"])
        self.assertEqual(listar()["total"], 1)

    def test_sin_texto_no_se_pone(self):
        from core.alarmas import poner
        self.assertFalse(poner("")["success"])

    def test_sin_entender_cuando_lo_DICE_y_explica_como_decirlo(self):
        from core.alarmas import poner
        r = poner("avísame cuando sea el momento")
        self.assertFalse(r["success"])
        self.assertIn("20 minutos", r["error"], "dice que no y no dice cómo sí")

    def test_quitar_por_un_trozo_del_texto(self):
        from core.alarmas import listar, poner, quitar
        poner("sacar la pizza en 20 minutos")
        self.assertTrue(quitar("pizza")["success"])
        self.assertEqual(listar()["total"], 0)

    def test_quitar_lo_que_no_existe_lo_dice(self):
        from core.alarmas import quitar
        self.assertFalse(quitar("una que no puse")["success"])


class SonarYNoSonarDosVeces(Base):

    def _pasada(self, texto, minutos=5):
        from core.alarmas import poner
        return poner(texto, para=(datetime.now()
                                  - timedelta(minutes=minutos)).isoformat())

    def test_una_alarma_vencida_suena(self):
        from core.alarmas import vencidas
        self._pasada("sacar la pizza")
        v = vencidas()
        self.assertEqual(v["hay"], 1)
        self.assertEqual(v["vencidas"][0]["texto"], "sacar la pizza")

    def test_y_NO_suena_dos_veces(self):
        from core.alarmas import vencidas
        self._pasada("sacar la pizza")
        vencidas()
        self.assertEqual(vencidas()["hay"], 0)

    def test_se_puede_mirar_SIN_consumirla(self):
        from core.alarmas import vencidas
        self._pasada("sacar la pizza")
        self.assertEqual(vencidas(marcar=False)["hay"], 1)
        self.assertEqual(vencidas(marcar=False)["hay"], 1)

    def test_la_que_no_ha_vencido_no_suena(self):
        from core.alarmas import poner, vencidas
        poner("mañana", segundos=3600)
        self.assertEqual(vencidas()["hay"], 0)

    def test_una_de_hace_TRES_DIAS_se_calla_sola(self):
        # Con Violeta cerrada tres días, una alarma de hace tres días ya no es
        # un aviso: es ruido arqueológico.
        from core.alarmas import listar, vencidas
        self._pasada("de hace mucho", minutos=60 * 24 * 3)
        self.assertEqual(vencidas()["hay"], 0)
        self.assertEqual(listar()["total"], 0, "se queda pendiente para siempre")

    def test_pero_una_de_hace_DOS_HORAS_si_salta_y_dice_cuanto_tarde(self):
        # Es el caso de Violeta cerrada un rato: tarde, pero salta. Eso es más
        # de lo que hace un setTimeout, que simplemente desaparece.
        from core.alarmas import vencidas
        self._pasada("la de antes", minutos=120)
        v = vencidas()
        self.assertEqual(v["hay"], 1)
        self.assertGreater(v["vencidas"][0]["tarde_horas"], 1.5)

    def test_sobrevive_a_un_reinicio(self):
        # Lo que justifica que esto viva en disco y no en el navegador.
        from core.alarmas import listar, poner
        poner("importante", segundos=3600)
        import importlib
        from core import alarmas
        importlib.reload(alarmas)
        self.assertEqual(alarmas.listar()["total"], 1)


class LasHerramientas(unittest.TestCase):

    def test_estan_las_cuatro(self):
        from core.agent_mode import herramientas_todas
        hay = {t["name"] for t in herramientas_todas()}
        for n in ("reloj", "alarma_poner", "alarma_ver", "alarma_quitar"):
            self.assertIn(n, hay, n)

    def test_poner_y_ver_NO_piden_permiso_y_quitar_SI(self):
        from core.agent_mode import herramientas_todas
        por = {t["name"]: t for t in herramientas_todas()}
        self.assertFalse(por["reloj"]["requires_confirm"])
        self.assertFalse(por["alarma_ver"]["requires_confirm"])
        self.assertTrue(por["alarma_quitar"]["requires_confirm"],
                        "borra algo de Alfa sin preguntar")

    def test_la_descripcion_le_PROHIBE_prometer_sin_poner(self):
        # El fallo que esto existe para evitar: contestar «vale, te aviso» sin
        # crear nada. Es exactamente un asistente que no sirve.
        from core.agent_mode import herramientas_todas
        por = {t["name"]: t for t in herramientas_todas()}
        d = por["alarma_poner"]["description"].lower()
        self.assertIn("sin alarma no hay aviso", d)


class LosAvisosDelEscritorio(unittest.TestCase):

    def setUp(self):
        self.js = (RAIZ / "ui" / "js" / "avisar.js").read_text(encoding="utf-8")

    def test_el_script_se_carga(self):
        html = (RAIZ / "ui" / "index.html").read_text(encoding="utf-8")
        self.assertIn("/js/avisar.js", html)

    def test_NO_avisa_de_lo_que_alfa_esta_mirando(self):
        # Un aviso encima de lo que estás leyendo es ruido puro.
        self.assertIn("!o.forzar && !document.hidden", self.js)

    def test_pero_una_ALARMA_si_fuerza(self):
        # Una alarma que no suena porque estabas mirando la pantalla no es una
        # alarma.
        reloj = (RAIZ / "ui" / "js" / "reloj.js").read_text(encoding="utf-8")
        self.assertIn("forzar: true", reloj)

    def test_NO_pide_permiso_al_cargar(self):
        # Pedirlo al abrir es lo que hace que todo el mundo pulse «bloquear»
        # sin leer.
        i = self.js.index("DOMContentLoaded")
        self.assertNotIn("pedirPermiso()", self.js[i:i + 1200])

    def test_lo_pide_la_primera_vez_que_hay_algo_que_decir(self):
        reloj = (RAIZ / "ui" / "js" / "reloj.js").read_text(encoding="utf-8")
        i = reloj.index("async function poner")
        self.assertIn("pedirPermiso", reloj[i:i + 1200])

    def test_un_aviso_repetido_NO_se_apila(self):
        # Doce avisos idénticos son cero avisos: se aprende a barrerlos sin
        # mirar, y entonces el que importaba tampoco se lee.
        self.assertIn("tag:", self.js)

    def test_el_agente_avisa_al_TERMINAR_una_tanda(self):
        app = (RAIZ / "ui" / "js" / "app.js").read_text(encoding="utf-8")
        self.assertIn("violeta:agente-fin", app)
        self.assertIn("violeta:agente-fin", self.js)

    def test_y_cuando_para_a_PEDIR_PERMISO(self):
        # Si Alfa no está delante, la tanda se queda congelada esperando un
        # clic que nadie va a dar.
        app = (RAIZ / "ui" / "js" / "app.js").read_text(encoding="utf-8")
        self.assertIn("violeta:agente-pregunta", app)
        self.assertIn("violeta:agente-pregunta", self.js)


if __name__ == "__main__":
    unittest.main()

"""Si hace falta permiso, NADA de lo de arriba ha pasado. Y hay que decirlo.

EL CASO — 16 de octubre de 2026, leyendo la conversacion de Alfa con Violeta
por Telegram. Alfa le paso los mensajes de Marc para organizarlos y Violeta
contesto esto, con tabla y todo:

    «Tareas creadas (las he lanzado al sistema de tareas):
     Lista para la reunion de hoy -- que trabajar la semana que viene...»

Y debajo, puesto por el sistema:

    «Necesito tu aprobacion para ejecutar esta accion.»

LAS TAREAS NO SE CREARON. `tareas_crear` pide permiso, el bucle del agente se
detuvo en ese paso, y el texto del modelo --escrito antes de saberlo-- quedo
arriba afirmando en PASADO que ya estaba hecho. Alfa se fue a descansar
creyendo que su semana estaba en el tablero.

Paso DOS VECES en la misma conversacion: la segunda fue «vuelvo en un momento
con el mapa», y tampoco volvio.

La regla ya existia en este proyecto y estaba escrita en la rama de ERROR:

    «Si algo de lo de arriba da a entender que ya esta hecho, ignoralo: no lo
     esta.»

A `needs_confirm` no se le aplico. Era la UNICA de las cuatro ramas sin el
aviso, y justo la que mas lo necesita: en un error el modelo suele quedarse a
medias, pero cuando se para por permiso ya ha escrito su parrafo triunfal.
"""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

from core.agent import VioletaAgent  # noqa: E402


class CUANDO_SE_PARA_POR_PERMISO(unittest.TestCase):

    def responder(self, dice_el_modelo, estado="needs_confirm"):
        a = VioletaAgent()
        a.current_session = {"id": "x"}
        with patch.object(a, "_build_context", return_value=""), \
             patch.object(a.sessions, "add_message"), \
             patch.object(a.router, "generate", return_value={
                 "success": True,
                 "content": dice_el_modelo + " [AGENTE] crea las tareas [/AGENTE]"}), \
             patch("core.agent.run_agent_loop", return_value={
                 "status": estado, "pending_step": {"action": "tareas_crear"},
                 "history": [], "success": False}):
            return a.chat("organiza esto")["content"]

    def test_se_dice_que_lo_de_arriba_NO_ha_pasado(self):
        r = self.responder("Tareas creadas: las he lanzado al sistema.")

        self.assertIn("no lo está", r.lower().replace("no lo esta", "no lo está"),
                      "el parrafo triunfal del modelo queda en pie y Alfa se "
                      "va a dormir creyendo que su semana esta en el tablero")

    def test_y_se_sigue_pidiendo_el_permiso(self):
        """El aviso no puede comerse la peticion: sin ella, Alfa no sabe que
        hay algo esperandole."""
        r = self.responder("Tareas creadas.").lower()

        self.assertTrue("permiso" in r or "aprob" in r,
                        "el aviso se ha comido la peticion")

    def test_se_dice_QUE_estaba_esperando(self):
        """«Necesito tu aprobacion» a secas no dice para que. Con veinte
        herramientas detras, saber cual cambia la respuesta."""
        r = self.responder("Tareas creadas.")

        self.assertIn("tareas_crear", r)

    def test_la_rama_de_ERROR_sigue_avisando(self):
        """Lo que ya funcionaba no se toca."""
        r = self.responder("Ya esta hecho.", estado="error").lower()

        self.assertIn("no lo est", r)


if __name__ == "__main__":
    unittest.main(verbosity=2)

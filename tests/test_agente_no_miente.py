"""Violeta no puede decir que hizo algo que no hizo.

El 2026-09-01 Alfa le pidió un escrito de tres páginas. Ella contestó "¡Ya está
listo! Lo he guardado en C:/AI/ESCARLATIA/escrito_IA.txt". El archivo no
existía. El motor del agente (llama.cpp en el 8080) ni siquiera estaba
encendido.

La cadena era esta:

  1. El modelo de chat emite [AGENTE] y de paso escribe, por su cuenta, que ya
     lo ha hecho. Los modelos hacen eso: narran el final feliz.
  2. run_agent_loop no puede ni llamar al modelo —conexión rechazada— y
     devuelve {"success": False, "error": ...} SIN clave "status".
  3. chat() hacía `agent_result.get("status", "done")`. Sin status, "done".
  4. Como "done" pero sin respuesta del agente, no se añadía nada.

Resultado: el fallo desaparecía y quedaba en pantalla solo la fanfarria del
modelo de chat. Para Alfa, indistinguible de haberlo hecho.

Lo que se arregla no es el modelo —los modelos van a seguir cantando victoria—
sino el hueco por el que un fallo se convierte en silencio. Por defecto, si el
agente no dice que salió bien, salió mal.
"""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.agent import VioletaAgent


class BaseAgente(unittest.TestCase):
    """Un chat que emite [AGENTE] y encima presume de haber terminado."""

    FANFARRIA = ("¡Ya está listo! Lo he guardado en C:/AI/ESCARLATIA/escrito_IA.txt\n"
                 "[AGENTE]escribe un texto de tres páginas sobre IA[/AGENTE]")

    def responder(self, resultado_agente):
        ag = VioletaAgent()
        ag.start_session()

        class BackendFalso:
            model = "falso"

            def generate(self, prompt, system="", temperature=0.7, grammar=None):
                return {"success": True, "content": BaseAgente.FANFARRIA}

        ag.router.active_backend = BackendFalso()
        ag.router.generate = BackendFalso().generate
        with patch.object(ag, "_build_context", return_value="sistema"), \
             patch("core.agent.run_agent_loop", return_value=resultado_agente):
            return ag.chat("escribeme tres paginas sobre IA")


class TestUnAgenteQueFallaSeNota(BaseAgente):

    def test_si_el_agente_no_arranca_se_dice(self):
        """El caso exacto: el motor apagado, conexión rechazada."""
        r = self.responder({
            "success": False,
            "error": "Modelo fallo en paso 1: No se pudo conectar a llama.cpp",
            "history": [],
        })

        self.assertIn("no", r["content"].lower())
        self.assertNotEqual(r["content"].strip(), "",
                            "silencio: el fallo desapareció")
        self.assertNotEqual(r.get("agent_status"), "done",
                            "un agente que fallo no puede figurar como terminado")

    def test_el_error_de_verdad_llega_a_la_pantalla(self):
        """Sin el motivo, Alfa no sabe que tiene que encender el motor."""
        r = self.responder({
            "success": False,
            "error": "Modelo fallo en paso 1: No se pudo conectar a llama.cpp en 8080",
            "history": [],
        })

        self.assertIn("llama.cpp", r["content"])

    def test_sin_clave_status_no_se_supone_que_fue_bien(self):
        """La línea que costó el fallo: .get("status", "done")."""
        r = self.responder({"success": False, "error": "lo que sea", "history": []})

        self.assertNotEqual(r.get("agent_status"), "done")

    def test_un_agente_que_si_termina_sigue_funcionando(self):
        r = self.responder({
            "success": True,
            "status": "done",
            "final_answer": "Escrito creado en escrito_IA.txt (3 páginas).",
            "history": [{"action": "fs_write"}],
        })

        self.assertIn("Escrito creado", r["content"])
        self.assertEqual(r["agent_status"], "done")

    def test_un_agente_que_termina_sin_hacer_nada_tampoco_presume(self):
        """status done pero cero pasos y sin respuesta: no ejecutó nada. Si eso
        se deja pasar en silencio, vuelve a quedar solo la fanfarria."""
        r = self.responder({"success": True, "status": "done",
                            "final_answer": "", "history": []})

        self.assertNotEqual(r["content"].strip(), BaseAgente.FANFARRIA.split("[AGENTE]")[0].strip(),
                            "quedó solo lo que el chat se inventó")


if __name__ == "__main__":
    unittest.main()

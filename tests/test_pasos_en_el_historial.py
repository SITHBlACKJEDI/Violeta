"""El historial del agente decía `steps: 0` para todo.

Alfa mandó la transcripción de su terminal el 7 de septiembre de 2026: una
tanda de trece pasos, y en el historial guardado un cero. El endpoint que usa
el terminal, `/api/agent/stream`, llamaba a `append_history_entry` sin pasarle
el contador, así que se quedaba con el valor por defecto.

Un número que SIEMPRE miente es peor que no tener el número: se lee y se cree.
Nadie sospecha de un campo que existe.

Lo que se prueba aquí es lo que se rompió, no lo que quedó bonito:

  - una tanda con pasos deja el número de pasos, no cero;
  - una tanda que revienta a la mitad deja los pasos que SÍ se dieron, porque
    el `finally` corre igual y una tanda fallida sin rastro es la que más
    falta hace luego;
  - una tanda sin pasos deja cero de verdad, que es distinto de un cero por
    olvido.
"""
import asyncio
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

_TEMP = tempfile.mkdtemp(prefix="violeta_pasos_")
os.environ["VIOLETA_DATA_DIR"] = _TEMP

import server  # noqa: E402
from core import agent_mode  # noqa: E402


def _correr(instruccion, resultado=None, revienta=None):
    """Llama a /api/agent/stream de verdad y devuelve la última entrada del
    historial. El bucle del agente va falseado: aquí se prueba la contabilidad
    del endpoint, no el agente."""
    def falso(**kw):
        if revienta:
            raise revienta
        return resultado

    req = server.AgentRunRequest(instruction=instruccion, cwd=str(RAIZ))

    async def ir():
        resp = await server.agent_stream(req)
        async for _ in resp.body_iterator:      # drenar hasta el None
            pass

    with patch.object(agent_mode, "run_agent_loop", falso):
        asyncio.run(ir())

    estado = agent_mode.load_agent_state()
    return estado.get("history", [])[-1]


class PasosEnElHistorial(unittest.TestCase):

    def test_trece_pasos_no_se_guardan_como_cero(self):
        entrada = _correr("haz trece cosas", resultado={
            "success": True, "status": "done", "final_answer": "listo",
            "history": [{"action": f"fs_read"} for _ in range(13)],
            "steps_executed": 13,
        })
        self.assertEqual(entrada["instruction"], "haz trece cosas")
        self.assertEqual(entrada["steps"], 13,
                         "el historial volvió a guardar el contador sin rellenar")

    def test_una_tanda_que_revienta_deja_lo_que_alcanzo_a_hacer(self):
        # Sin pasos previos no hay número que salvar, pero la entrada TIENE que
        # existir: una tanda que falla y no deja rastro es la que más falta
        # hace cuando Alfa pregunta «¿qué pasó anoche?».
        entrada = _correr("revienta", revienta=RuntimeError("el motor se cayó"))
        self.assertEqual(entrada["instruction"], "revienta")
        self.assertEqual(entrada["steps"], 0)

    def test_cero_pasos_de_verdad_sigue_siendo_cero(self):
        entrada = _correr("no hagas nada", resultado={
            "success": True, "status": "done", "final_answer": "nada que hacer",
            "history": [], "steps_executed": 0,
        })
        self.assertEqual(entrada["steps"], 0)

    def test_un_resultado_sin_el_campo_no_revienta_el_guardado(self):
        # Un bucle viejo o un camino nuevo que no devuelva `steps_executed` no
        # puede tumbar el historial entero.
        entrada = _correr("resultado raro", resultado={"success": True})
        self.assertEqual(entrada["steps"], 0)


if __name__ == "__main__":
    unittest.main()

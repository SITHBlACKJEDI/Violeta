"""Que el agente no se pierda inventando herramientas ni repitiendo pasos.

Del registro real de Alfa del 2026-09-01, preguntando el precio del dólar:
catorce pasos para no contestar nada. Lo que pasó, en orden:

  - Buscó lo mismo TRES veces seguidas, con la misma consulta y el mismo
    resultado inútil.
  - Al no encontrar herramienta para hablar, se inventó cinco: `respuesta`,
    `herramienta_web`, `busqueda_en_linea`, `buscar_externo`, `informar`. Y
    repitió las inventadas una y otra vez, porque el error solo decía
    "Herramienta desconocida: X" sin decirle cuáles existen.
  - Seis de los catorce pasos fueron intentos de DECIR algo. El contrato tiene
    un campo `respuesta` pero ella quería una ACCIÓN para hablar.

Tres agujeros distintos, y ninguno es culpa del modelo: son huecos del contrato
y del bucle.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.agent_mode import AGENT_TOOLS, execute_step, run_agent_loop


class RouterFalso:
    def __init__(self, respuestas):
        self.respuestas = list(respuestas)
        self.active_model = "falso"
        self.active_backend = self
        self.prompts = []

    def generate(self, prompt, system="", temperature=0.7, **kw):
        self.prompts.append(prompt)
        if not self.respuestas:
            return {"success": True, "content": '{"thinking":"ya","respuesta":"fin","steps":[]}'}
        return {"success": True, "content": self.respuestas.pop(0)}


class TestSiSeInventaUnaHerramientaSeLeDiceCuailesHay(unittest.TestCase):

    def test_el_error_lista_las_herramientas_de_verdad(self):
        """Decir solo "desconocida" la deja adivinando, y adivinó cinco veces."""
        r = execute_step({"action": "buscar_externo", "args": {}}, ".", auto_confirm=True)

        self.assertFalse(r["success"])
        self.assertIn("web_buscar", r["error"])
        self.assertIn("fs_read", r["error"])

    def test_no_se_le_sueltan_las_dieciseis_de_golpe(self):
        """Una lista enorme en cada error se come el contexto. Lo justo."""
        r = execute_step({"action": "inventada", "args": {}}, ".", auto_confirm=True)

        self.assertLess(len(r["error"]), 700)


class TestPuedeHablarSinInventarseUnaHerramienta(unittest.TestCase):
    """Seis de los catorce pasos fueron intentos de decir algo: `respuesta`,
    `informar`. El contrato tenía un CAMPO para responder, pero ella buscaba
    una ACCIÓN. Se le da la acción, que es lo que pide."""

    def test_responder_es_una_accion_valida_y_termina(self):
        r = run_agent_loop(
            instruction="puedes buscar en la web?",
            router=RouterFalso([
                '{"thinking":"le contesto","plan":"responder","steps":'
                '[{"action":"responder","args":{"mensaje":"Si, puedo buscar en la web."},'
                '"reason":"contestar"}]}',
            ]),
            cwd=".", max_steps=4, auto_confirm=True)

        self.assertIn("puedo buscar en la web", r.get("final_answer", ""))

    def test_los_nombres_que_se_invento_valen_igual(self):
        """`informar` y `respuesta` los intentó ella sola. Si es lo que le sale
        natural, que funcione, en vez de pelearse con el nombre."""
        for nombre in ("responder", "informar", "respuesta",
                       # En ingles tambien: salio `respond` en el
                       # registro real, con el contrato en español.
                       "respond", "answer", "reply"):
            with self.subTest(nombre=nombre):
                r = run_agent_loop(
                    instruction="di algo",
                    router=RouterFalso([
                        '{"thinking":"x","plan":"y","steps":[{"action":"' + nombre + '",'
                        '"args":{"mensaje":"listo"},"reason":"z"}]}',
                    ]),
                    cwd=".", max_steps=3, auto_confirm=True)

                self.assertIn("listo", r.get("final_answer", ""))


class TestNoRepiteElMismoPaso(unittest.TestCase):

    def test_el_mismo_paso_dos_veces_se_corta(self):
        """Buscó lo mismo tres veces seguidas. A la segunda ya se sabe que el
        resultado va a ser el mismo: lo que falta es contestar, no repetir."""
        mismo = ('{"thinking":"busco","plan":"buscar","steps":[{"action":"fs_cwd",'
                 '"args":{},"reason":"ver"}]}')
        router = RouterFalso([mismo] * 6)

        r = run_agent_loop(instruction="donde estoy?", router=router,
                           cwd=".", max_steps=6, auto_confirm=True)

        # Las entradas marcadas `repetido` son el aviso, no una ejecucion.
        ejecutados = [h for h in r.get("history", [])
                      if h.get("action") == "fs_cwd" and not h.get("repetido")]
        self.assertEqual(len(ejecutados), 1,
                         "ejecuto el mismo paso mas de una vez")

    def test_el_mismo_paso_con_otros_argumentos_si_pasa(self):
        """Leer dos archivos distintos no es repetirse."""
        router = RouterFalso([
            '{"thinking":"a","plan":"a","steps":[{"action":"fs_list","args":'
            '{"path":"core"},"reason":"x"}]}',
            '{"thinking":"b","plan":"b","steps":[{"action":"fs_list","args":'
            '{"path":"tests"},"reason":"x"}]}',
            '{"thinking":"ya","respuesta":"listo","steps":[]}',
        ])

        r = run_agent_loop(instruction="lista dos carpetas", router=router,
                           cwd=".", max_steps=5, auto_confirm=True)

        self.assertEqual(len([h for h in r.get("history", [])
                              if h.get("action") == "fs_list"]), 2)


if __name__ == "__main__":
    unittest.main()

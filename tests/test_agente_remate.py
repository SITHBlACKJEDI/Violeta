"""Que el agente cuente lo que hizo, y que cuente una respuesta y no su cabeza.

De la batería del 2026-09-01 contra qwen3-coder:30b (14/15 · 12/15 · 12/15)
salieron dos fallos, los dos en el remate final:

  1. `buscar` y `buscar en la biblioteca`: EJECUTÓ bien y devolvió la respuesta
     VACÍA. Desde fuera es indistinguible de no haber hecho nada, que es el
     peor sitio donde dejar a Alfa.

     La causa: `if final_answer and len(history) >= 1` — la redacción solo
     corría si YA había una respuesta. Cuando el agente ejecuta pasos y se
     queda sin ella (agotó los pasos, o el modelo siguió planificando),
     `final_answer` era None y no se redactaba nada.

  2. `saber NO usar tools`: a "cuánto es 17 por 3" contestó "El usuario quiere
     una respuesta rápida a una operación matemática...". El contrato JSON
     tiene un campo `thinking` que es el RAZONAMIENTO del modelo, y cuando no
     había pasos se enseñaba tal cual como si fuera la respuesta.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.agent_mode import run_agent_loop


class RouterFalso:
    """Devuelve las respuestas que se le den, en orden."""

    def __init__(self, respuestas):
        self.respuestas = list(respuestas)
        self.active_model = "modelo-falso"
        self.active_backend = self
        self.prompts = []

    def generate(self, prompt, system="", temperature=0.7, **kw):
        self.prompts.append(prompt)
        if not self.respuestas:
            return {"success": True, "content": "(sin mas)"}
        return {"success": True, "content": self.respuestas.pop(0)}


class TestCuentaLoQueHizo(unittest.TestCase):

    def test_tras_ejecutar_pasos_siempre_hay_respuesta(self):
        """El caso de `buscar`: lista un directorio y luego el modelo no da
        una respuesta final. Antes salia vacio."""
        r = run_agent_loop(
            instruction="que archivos hay en core?",
            router=RouterFalso([
                # Las dos vueltas devuelven pasos: se agotan los pasos sin
                # que el modelo llegue nunca a "ya esta". Ahi es donde
                # final_answer se quedaba en None y la respuesta salia vacia.
                '{"thinking":"voy a listar","plan":"listar core",'
                '"steps":[{"action":"fs_list","args":{"path":"core"},"reason":"ver"}]}',
                '{"thinking":"y ahora otra vez","plan":"listar de nuevo",'
                '"steps":[{"action":"fs_list","args":{"path":"core"},"reason":"ver"}]}',
                "En core hay agent.py, agent_mode.py y prompts.py.",
            ]),
            cwd="C:/AI/ESCARLATIA", max_steps=2, auto_confirm=True)

        respuesta = r.get("final_answer") or ""
        # No basta con que no este vacia: el relleno "Pasos ejecutados sin
        # respuesta final explicita" tapaba el hueco, y a la UI le llegaba
        # `respuesta: None` igualmente.
        self.assertNotIn("sin respuesta final", respuesta)
        self.assertTrue(respuesta.strip(), "respuesta vacia tras ejecutar pasos")

    def test_la_respuesta_se_redacta_con_los_resultados_reales(self):
        """La redaccion tiene que ver lo que devolvieron los pasos, o se lo
        inventa."""
        router = RouterFalso([
            '{"thinking":"listo","plan":"listar","steps":'
            '[{"action":"fs_list","args":{"path":"core"},"reason":"ver"}]}',
            '{"thinking":"otra vez","plan":"listar","steps":'
            '[{"action":"fs_list","args":{"path":"core"},"reason":"ver"}]}',
            "Ahi va lo que encontre.",
        ])
        run_agent_loop(instruction="lista core", router=router,
                       cwd="C:/AI/ESCARLATIA", max_steps=2, auto_confirm=True)

        cierre = router.prompts[-1]
        self.assertIn("Resultado", cierre,
                      "el remate no vio los resultados de los pasos")


class TestNoEnseñaSuRazonamiento(unittest.TestCase):

    def test_sin_pasos_no_devuelve_el_campo_thinking(self):
        """El caso de "cuanto es 17 por 3": el modelo pone su razonamiento en
        `thinking` y antes se enseñaba como si fuera la respuesta."""
        r = run_agent_loop(
            instruction="cuanto es 17 por 3?",
            router=RouterFalso([
                '{"thinking":"El usuario quiere una respuesta rapida a una '
                'operacion matematica, no necesito herramientas",'
                '"plan":"","steps":[]}',
                "17 por 3 son 51.",
            ]),
            cwd="C:/AI/ESCARLATIA", max_steps=2, auto_confirm=True)

        respuesta = r.get("final_answer") or ""
        self.assertNotIn("El usuario quiere", respuesta)
        self.assertIn("51", respuesta)

    def test_si_no_puede_redactar_no_se_queda_muda(self):
        """Si el segundo tiro falla, mejor algo que nada."""
        r = run_agent_loop(
            instruction="cuanto es 17 por 3?",
            router=RouterFalso(['{"thinking":"pensando","plan":"","steps":[]}']),
            cwd="C:/AI/ESCARLATIA", max_steps=2, auto_confirm=True)

        self.assertTrue((r.get("final_answer") or "").strip())


class TestNoEnseñaElContratoEnCrudo(unittest.TestCase):
    """En la batería del 2026-09-01, a "en qué directorio trabajas" contestó
    `{"thinking": "El usuario me preguntó en qué directorio est...`.

    El remate se pide en modo conversacional, pero el modelo viene de dar
    varias vueltas devolviendo JSON y a veces sigue en ese molde. Enseñarle a
    Alfa el contrato en crudo es tan malo como enseñarle el razonamiento.
    """

    def _respuesta(self, cierre):
        return run_agent_loop(
            instruction="en que directorio trabajas?",
            router=RouterFalso(['{"thinking":"pienso","plan":"","steps":[]}', cierre]),
            cwd="C:/AI/ESCARLATIA", max_steps=2, auto_confirm=True).get("final_answer") or ""

    def test_si_el_remate_vuelve_en_json_se_saca_la_respuesta(self):
        texto = self._respuesta(
            '{"thinking":"me pregunta el directorio","respuesta":'
            '"Trabajo en C:/AI/ESCARLATIA.","steps":[]}')

        self.assertEqual(texto, "Trabajo en C:/AI/ESCARLATIA.")

    def test_si_el_json_solo_trae_thinking_se_usa_eso_antes_que_el_crudo(self):
        texto = self._respuesta('{"thinking":"Trabajo en C:/AI/ESCARLATIA","steps":[]}')

        self.assertNotIn("thinking", texto)
        self.assertIn("ESCARLATIA", texto)


    def test_si_el_json_viene_en_un_bloque_de_codigo_tambien_se_desenvuelve(self):
        """El caso del 2026-09-02: a "que noticias hay hoy" le llego en pantalla
        ```json { "thinking": "El usuario quiere conocer las noticias..." }```

        El desenvolvedor solo miraba si el texto EMPEZABA por llave, y con la
        valla de markdown delante no la veia."""
        texto = self._respuesta(
            '```json\n{"thinking":"pienso","respuesta":"Hay tres noticias hoy."}\n```')

        self.assertEqual(texto, "Hay tres noticias hoy.")

    def test_una_valla_con_texto_normal_dentro_no_se_toca(self):
        """Un bloque de codigo de verdad es contenido, no un contrato."""
        texto = self._respuesta('```python\nprint("hola")\n```')

        self.assertIn("print", texto)


    def test_saca_el_mensaje_de_un_json_a_medias(self):
        """El caso del 2026-09-02: el remate devolvio el contrato entero y el
        techo de tokens lo corto a mitad de palabra, asi que no parseaba y a
        Alfa le llego el JSON crudo en pantalla. De un JSON roto tambien se
        puede sacar el mensaje."""
        texto = self._respuesta(
            '```json\n{\n "thinking": "pienso cosas",\n "plan": "contestar",\n'
            ' "steps": [{"action": "responder", "args": {"mensaje": "Hay tres '
            'noticias hoy en Colombia."}, "reason": "cont')

        self.assertIn("tres noticias", texto)
        self.assertNotIn("thinking", texto)

    def test_el_plan_es_el_ultimo_recurso_no_el_primero(self):
        """`plan` describe lo que VA A HACER, no la respuesta. El 2026-09-02 a
        "busca en github" le llego "Resumir los proyectos encontrados,
        incluyendo su enlace..." como si fuera una contestacion.

        Se usa solo si no hay nada mejor: primero respuesta, luego mensaje,
        luego thinking —que al menos suele traer contenido— y al final plan."""
        con_thinking = self._respuesta(
            '{"thinking": "Encontre tres proyectos", "plan": "Resumir los proyectos", '
            '"steps": [{"act')
        self.assertIn("tres proyectos", con_thinking)

        solo_plan = self._respuesta('{"plan": "Te cuento lo que encontre", "steps": [{"act')
        self.assertIn("Te cuento", solo_plan)

    def test_una_respuesta_normal_no_se_toca(self):
        texto = self._respuesta("Trabajo en C:/AI/ESCARLATIA, tu proyecto.")

        self.assertEqual(texto, "Trabajo en C:/AI/ESCARLATIA, tu proyecto.")


if __name__ == "__main__":
    unittest.main()

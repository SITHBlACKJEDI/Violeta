# -*- coding: utf-8 -*-
"""El terminal no anuncia una herramienta y ejecuta otra, ni calla lo que se salta.

EL CASO — 21 de septiembre de 2026, probándola Alfa. Su terminal enseñó esto:

    🧠 Ejecutar memoria_buscar
    ⚙️ 🧠 Buscar en la memoria: comida favorita
       ✓ 0 resultados para «comida favorita»
    🧠 Ejecutar memoria_buscar
    🧠 Ejecutar memoria_buscar
    🧠 Ejecutar memoria_buscar
    ⚙️ 🧠 Buscar en la memoria: comida
       ✓ 0 resultados para «comida»

y, en otra tanda:

    🧠 Ejecutar biblio_buscar
    ⚙️ 🧠 Buscar en la memoria: lasagna hamburguesas pizza wafles comida

Se lee como «lo hizo cuatro veces» y como «dijo biblio y buscó en memoria».
Ninguna de las dos cosas pasó. Son DOS fallos de la traza, los dos en cinco
líneas de `run_agent_loop`, y los dos de la familia que más daño hace aquí:
**el registro cuenta algo que no ocurrió.**

1. EL PLAN NOMBRA LA ÚLTIMA Y SE EJECUTA LA PRIMERA. Cuando el modelo pide
   varias herramientas en un turno, el bucle ejecuta `steps[0]` —de una en
   una, a propósito— pero el evento `plan` se construía con `action`, que al
   salir del bucle de conversión vale la ÚLTIMA. De ahí el `biblio_buscar`
   anunciado sobre una búsqueda en memoria.

2. EL GUARDIÁN DE REPETIDOS NO DEJA RASTRO. Hace bien su trabajo —no repite el
   paso— pero hace `continue` sin emitir nada, así que en pantalla queda la
   línea del plan y ningún resultado debajo. Es el mismo fallo que las cuatro
   salidas del bucle sin `fin` del 2 de septiembre: una rama que cumple y no
   deja huella. Un paso saltado tiene que decir que se salta.
"""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.agent_mode import run_agent_loop


def paso(accion, args, plan="hago algo"):
    return json.dumps({"thinking": "", "plan": plan,
                       "steps": [{"action": accion, "args": args, "reason": plan}]},
                      ensure_ascii=False)


RESPONDER = json.dumps({"thinking": "", "plan": "contesto",
                        "steps": [{"action": "responder",
                                   "args": {"mensaje": "listo"}, "reason": "fin"}]})


class RouterFalso:
    """El camino JSON+parser: `generate`."""

    def __init__(self, respuestas):
        self.respuestas = list(respuestas)
        self.active_model = "falso"
        self.active_backend = self

    def generate(self, prompt, system="", temperature=0.7, **kw):
        if not self.respuestas:
            return {"success": True, "content": RESPONDER}
        return {"success": True, "content": self.respuestas.pop(0)}


class LlamacppBackend:
    """El camino de function calling NATIVO.

    Se llama así porque `run_agent_loop` elige el camino nativo mirando
    `type(router.active_backend).__name__ == 'LlamacppBackend'`. La prueba usa
    el mismo interruptor que la producción: si mañana se decide de otra
    manera, esto tiene que romperse y avisar.
    """

    def __init__(self, tandas):
        self.tandas = list(tandas)

    def generate_with_tools(self, prompt, system="", tools=None, temperature=0.4, **kw):
        if not self.tandas:
            return {"success": True, "content": "ya está", "tool_calls": []}
        return {"success": True, "content": "", "tool_calls": self.tandas.pop(0)}


class RouterNativo:
    def __init__(self, tandas):
        self.active_model = "falso-nativo"
        self.active_backend = LlamacppBackend(tandas)

    def generate(self, prompt, system="", temperature=0.7, **kw):
        # El remate final, que se pide fuera del camino de herramientas.
        return {"success": True, "content": "listo"}


def recoger(**kw):
    """Corre el bucle y devuelve (resultado, eventos)."""
    eventos = []
    r = run_agent_loop(on_evento=lambda tipo, datos: eventos.append((tipo, datos)), **kw)
    return r, eventos


class TestUnPasoSaltadoLoDICE(unittest.TestCase):

    def test_el_repetido_emite_un_evento_y_no_se_queda_mudo(self):
        # El mismo paso exacto dos veces: el segundo no se ejecuta, y eso
        # tiene que verse.
        mismo = paso("fs_cwd", {})
        _, eventos = recoger(
            instruction="dime el directorio dos veces",
            router=RouterFalso([mismo, mismo, RESPONDER]),
            cwd=".", max_steps=5, auto_confirm=True)

        repetidos = [d for t, d in eventos if t == "repetido"]
        self.assertEqual(len(repetidos), 1,
                         f"tipos emitidos: {[t for t, _ in eventos]}")
        self.assertEqual(repetidos[0]["accion"], "fs_cwd")
        # `humano` es la línea legible de la herramienta, no su nombre: es lo
        # que el terminal pinta, y tiene que venir para que la línea del paso
        # saltado se lea igual que la del paso hecho.
        self.assertTrue(repetidos[0]["humano"].strip())
        self.assertIn("directorio", repetidos[0]["humano"])

    def test_y_solo_se_ejecuta_UNA_vez(self):
        mismo = paso("fs_cwd", {})
        r, eventos = recoger(
            instruction="dime el directorio dos veces",
            router=RouterFalso([mismo, mismo, RESPONDER]),
            cwd=".", max_steps=5, auto_confirm=True)

        ejecutados = [d for t, d in eventos if t == "ejecutando"]
        self.assertEqual(len(ejecutados), 1)
        self.assertTrue(r["success"])

    def test_un_paso_distinto_no_se_marca_como_repetido(self):
        _, eventos = recoger(
            instruction="dos cosas distintas",
            router=RouterFalso([paso("fs_cwd", {}),
                                paso("reloj", {}), RESPONDER]),
            cwd=".", max_steps=5, auto_confirm=True)

        self.assertEqual([d for t, d in eventos if t == "repetido"], [])


class TestElPlanNombraLaQueSeEjecuta(unittest.TestCase):

    def tanda(self, *nombres):
        return [{"function": {"name": n, "arguments": "{}"}} for n in nombres]

    def test_con_varias_a_la_vez_nombra_la_PRIMERA(self):
        # El caso de Alfa: pidió memoria_buscar y biblio_buscar en un turno, el
        # plan dijo `biblio_buscar` (la última) y ejecutó la primera.
        _, eventos = recoger(
            instruction="busca en memoria y en la biblioteca",
            router=RouterNativo([self.tanda("fs_cwd", "reloj")]),
            cwd=".", max_steps=2, auto_confirm=True)

        planes = [d["texto"] for t, d in eventos if t == "plan"]
        ejecutadas = [d["accion"] for t, d in eventos if t == "ejecutando"]
        self.assertTrue(planes, "no emitió plan")
        self.assertIn("fs_cwd", planes[0])
        self.assertNotIn("reloj", planes[0], "anuncia una y ejecuta otra")
        self.assertEqual(ejecutadas[0], "fs_cwd")

    def test_y_avisa_de_que_habia_mas_en_la_misma_tanda(self):
        # Callar que pidió tres y se hace una deja a Alfa creyendo que se
        # perdieron dos.
        _, eventos = recoger(
            instruction="tres cosas",
            router=RouterNativo([self.tanda("fs_cwd", "reloj", "alarma_ver")]),
            cwd=".", max_steps=2, auto_confirm=True)

        plan = [d["texto"] for t, d in eventos if t == "plan"][0]
        self.assertIn("2", plan, f"no dice cuántas más pidió: {plan!r}")

    def test_con_una_sola_el_plan_no_anade_ruido(self):
        _, eventos = recoger(
            instruction="una cosa",
            router=RouterNativo([self.tanda("fs_cwd")]),
            cwd=".", max_steps=2, auto_confirm=True)

        plan = [d["texto"] for t, d in eventos if t == "plan"][0]
        self.assertIn("fs_cwd", plan)
        self.assertNotIn("más", plan)


class TestSinIconoDuplicado(unittest.TestCase):
    """`⚙️ 🧠 Buscar en la memoria` llevaba dos iconos: el del terminal y el
    de la herramienta. Uno de los dos sobra, y el que dice algo es el suyo."""

    def test_ninguna_herramienta_repite_el_icono_del_terminal(self):
        from core.herramientas import propias, todas  # noqa: F401
        for h in todas():
            with self.subTest(h.nombre):
                linea = h.para_humano({"path": "C:/AI", "texto": "x", "consulta": "x"})
                self.assertFalse(linea.strip().startswith("⚙️"),
                                 f"{h.nombre} empieza con el icono del terminal")


if __name__ == "__main__":
    unittest.main()

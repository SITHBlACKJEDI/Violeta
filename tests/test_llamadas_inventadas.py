# -*- coding: utf-8 -*-
"""Violeta no enseña llamadas a herramienta que se ha inventado.

EL CASO — 15 de septiembre de 2026. Alfa le preguntó qué modelos tenía. Antes
de contestar le enseñó esto:

    {"tool": "violeta_que_tengo", "command": "list_models",
     "parameters": {"ollama": true, "llama_cpp": true}}

**Esa llamada no existe.** `violeta_que_tengo` sólo acepta `{"tema": "modelos"}`
— no hay `command` ni `parameters`. Y el detalle que lo hace grave: **el
contenido de la respuesta sí era correcto**, así que la herramienta se ejecutó
de verdad. Lo de arriba era decorado: el modelo imitando cómo cree que se invoca
a sí mismo, porque lo ha visto mil veces en otros sistemas.

Un error visible se arregla. Esto **parece un registro real**, y Alfa no tiene
forma de saber que no lo es.

Se corta en el código y no sólo en el prompt por lo mismo que `[MEMORY:*]` y
`[AGENTE]`: pedirlo es un consejo, cortarlo es lo único que se cumple.

Y la mitad más importante de estas pruebas es la de abajo: **lo que NO se
toca**. Una regla que se come el JSON legítimo que Alfa pidió sería peor que
el problema.
"""
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

from core.agent import quitar_llamadas_inventadas as quitar  # noqa: E402


class LoQueSeQuita(unittest.TestCase):

    def test_la_de_alfa_tal_cual_la_vio(self):
        texto = ('Voy a consultar el detalle.\n\n```json\n'
                 '{"tool": "violeta_que_tengo", "command": "list_models", '
                 '"parameters": {"ollama": true}}\n```\n\n'
                 'Según la configuración, estos son los modelos:')
        limpio, n = quitar(texto)
        self.assertEqual(n, 1)
        self.assertNotIn("violeta_que_tengo", limpio)
        self.assertIn("Según la configuración", limpio,
                      "se llevó por delante la respuesta de verdad")

    def test_sin_valla_de_codigo_tambien(self):
        limpio, n = quitar('Ahora:\n{"action": "fs_read", "args": {"path": "C:/x"}}\nListo.')
        self.assertEqual(n, 1)
        self.assertIn("Listo.", limpio)

    def test_las_cuatro_claves_que_usan_los_modelos(self):
        for clave in ("tool", "action", "name", "function"):
            _, n = quitar('{"%s": "fs_list", "args": {}}' % clave)
            self.assertEqual(n, 1, clave)

    def test_no_deja_la_valla_vacia_detras(self):
        limpio, _ = quitar('Mira:\n```json\n{"tool": "fs_cwd"}\n```\nYa está.')
        self.assertNotIn("```", limpio)

    def test_cuenta_cuantas_quito(self):
        # El número importa: saber cada cuánto pasa es la mitad de arreglarlo.
        _, n = quitar('{"tool": "fs_read"} y luego {"tool": "fs_write"}')
        self.assertEqual(n, 2)


class LoQueNOSeToca(unittest.TestCase):
    """Cortar de más sería peor que el problema."""

    def test_un_json_normal_se_queda(self):
        texto = ('Tu configuración es:\n```json\n'
                 '{"modelo": "ornith", "contexto": 16384}\n```')
        limpio, n = quitar(texto)
        self.assertEqual(n, 0)
        self.assertEqual(limpio, texto)

    def test_una_lista_no_es_una_llamada(self):
        texto = "Los primeros son [1, 2, 3] y el resto da igual."
        self.assertEqual(quitar(texto), (texto, 0))

    def test_un_json_que_NOMBRA_una_herramienta_en_otra_clave_se_queda(self):
        # «la herramienta que usé fue fs_read» dentro de un JSON de datos no es
        # una llamada: es información.
        texto = '{"usada": "fs_read", "veces": 3}'
        self.assertEqual(quitar(texto), (texto, 0))

    def test_un_nombre_que_no_es_herramienta_nuestra_se_queda(self):
        texto = '{"tool": "search_the_web", "args": {}}'
        self.assertEqual(quitar(texto), (texto, 0))

    def test_texto_sin_llaves_ni_se_mira(self):
        texto = "Tienes 7 modelos descargados, 65,9 GB en total."
        self.assertEqual(quitar(texto), (texto, 0))

    def test_texto_vacio_no_rompe(self):
        self.assertEqual(quitar(""), ("", 0))
        self.assertEqual(quitar(None), (None, 0))


class EstaEnchufado(unittest.TestCase):

    def test_se_aplica_a_la_respuesta_del_chat(self):
        src = (RAIZ / "core" / "agent.py").read_text(encoding="utf-8")
        i = src.index("raw_content = limpiar_pensamiento")
        self.assertIn("quitar_llamadas_inventadas", src[i:i + 600],
                      "la función existe y nadie la llama")

    def test_queda_anotado_en_la_bitacora(self):
        # Sin la anotación no se puede medir cada cuánto pasa, y sin medirlo
        # no se sabe si el prompt sirvió de algo.
        src = (RAIZ / "core" / "agent.py").read_text(encoding="utf-8")
        i = src.index("quitar_llamadas_inventadas(raw_content)")
        self.assertIn("bitacora", src[i:i + 500])

    def test_el_prompt_tambien_lo_pide(self):
        # Cortar es la red; pedirlo es lo que hace que no haga falta la red.
        from core.prompts import AGENTE_BLOCK
        self.assertIn("NUNCA escribas una llamada a herramienta", AGENTE_BLOCK)


if __name__ == "__main__":
    unittest.main()

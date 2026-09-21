# -*- coding: utf-8 -*-
"""El dialecto nativo del modelo no se le enseña a Alfa, y si pide memoria, se le da.

EL CASO — 21 de septiembre de 2026, probándola Alfa. Dos veces, en el chat y
en el modo agente, le llegó a la pantalla esto tal cual:

    <tool_call>
    <function=memory_search>
    <function_description>
    MEMORY:search
    </function_description>
    <parameters>
    {"query": "Marc"}
    </parameters>
    </function_description>
    </tool_call>

y al final de una tanda del agente, esto otro:

    <tool_call>
    <function=Alpha_Everything>
    <parameter=action>
    read_file
    </parameter>
    ...

SON DOS FALLOS, Y EL SEGUNDO ES EL CARO.

**El visible:** `quitar_llamadas_inventadas` (core/agent.py) sólo caza el
dialecto JSON —`{"tool": "fs_read", ...}`— porque ese fue el que se midió el
15 de septiembre. Ornith emite el dialecto XML de Qwen, que pasaba entero.
Alfa lee algo con pinta de registro real y no tiene forma de saber que es
decorado; es la misma razón por la que existe la otra función.

**El caro:** ese bloque ERA una petición de buscar en memoria, y se perdió. La
segunda pasada del chat (escrita esa misma mañana) escucha
`[MEMORY:search] {...} [/MEMORY]`, y el modelo pidió lo mismo en su propio
idioma. Resultado: Violeta dijo «no lo tengo a mano», pidió buscar, nadie la
escuchó, y la respuesta se quedó en el bloque crudo. **Exigirle al modelo un
dialecto que no habla es dejar de escucharle.** Así que el bloque no sólo se
quita: se ENTIENDE. Da igual que llame a la herramienta `memory_search`,
`memoria_buscar` o `search_memory`; lo que cuenta es que pide memoria y trae
una consulta.

LA REGLA ES ESTRECHA A PROPÓSITO, como la de al lado: sólo se quita un
`<tool_call>` que además lleve dentro `<function` o `<parameter`. Violeta habla
de su propio código a menudo, y un `<tool_call>` mencionado en una frase no es
una llamada.
"""
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

from tests.base import VioletaTestCase
from core.agent import VioletaAgent, quitar_tool_calls_nativas, consultas_de_memoria_nativas

# Verbatim de la pantalla de Alfa, 21-sep-2026. Las etiquetas mal cerradas
# —abre `<function_description>` y cierra con ella el bloque de parámetros— son
# las que escribió el modelo: si la prueba las arregla, no prueba nada.
CHAT_MARC = """No lo tengo a mano.

<tool_call>
<function=memory_search>
<function_description>
MEMORY:search
</function_description>
<parameters>
{"query": "Marc"}
</parameters>
</function_description>
</tool_call>"""

AGENTE_ALPHA = """Voy a verificar el comentario y la función en `core/agent.py`.

<tool_call>
<function=Alpha_Everything>
<parameter=action>
read_file
</parameter>
<parameter=path>
C:/AI/ESCARLATIA/core/agent.py
</parameter>
</function>
</tool_call>
<tool_call>
<function=Alpha_Everything>
<parameter=action>
read_file
</parameter>
</function>
</tool_call>"""


class TestNoLlegaALaPantalla(unittest.TestCase):

    def test_el_bloque_de_memoria_se_va_entero(self):
        limpio, n = quitar_tool_calls_nativas(CHAT_MARC)

        self.assertEqual(n, 1)
        self.assertNotIn("tool_call", limpio)
        self.assertNotIn("memory_search", limpio)
        self.assertNotIn("function=", limpio)

    def test_lo_que_dijo_ANTES_se_conserva(self):
        limpio, _ = quitar_tool_calls_nativas(CHAT_MARC)

        self.assertEqual(limpio.strip(), "No lo tengo a mano.")

    def test_los_dos_bloques_del_agente_se_van(self):
        limpio, n = quitar_tool_calls_nativas(AGENTE_ALPHA)

        self.assertEqual(n, 2)
        self.assertNotIn("Alpha_Everything", limpio)
        self.assertNotIn("parameter=", limpio)
        self.assertIn("Voy a verificar", limpio)

    def test_un_bloque_CORTADO_por_el_techo_tambien(self):
        # El techo de tokens corta a mitad de palabra: sin cierre, un patrón
        # que exija `</tool_call>` lo deja entero en pantalla.
        cortado = 'Ya voy.\n<tool_call>\n<function=fs_read>\n<parameter=path>\nC:/AI/algo'

        limpio, n = quitar_tool_calls_nativas(cortado)

        self.assertEqual(n, 1)
        self.assertNotIn("tool_call", limpio)
        self.assertEqual(limpio.strip(), "Ya voy.")

    def test_tambien_el_dialecto_con_nombre_en_atributo(self):
        otro = 'Listo.\n<tool_call>\n{"name": "fs_list", "arguments": {}}\n</tool_call>'

        limpio, n = quitar_tool_calls_nativas(otro)

        self.assertEqual(n, 1)
        self.assertEqual(limpio.strip(), "Listo.")


class TestNoSeComeElTextoDeVerdad(unittest.TestCase):

    def test_una_MENCION_en_una_frase_no_se_toca(self):
        # Violeta explica su propio código a menudo. Esto es prosa.
        frase = ("El modelo emite un <tool_call> cuando quiere una herramienta, "
                 "y eso no se le enseña a nadie.")

        limpio, n = quitar_tool_calls_nativas(frase)

        self.assertEqual(n, 0)
        self.assertEqual(limpio, frase)

    def test_una_etiqueta_html_cualquiera_no_se_toca(self):
        texto = "Usa <div> y <span> con cuidado."

        self.assertEqual(quitar_tool_calls_nativas(texto), (texto, 0))

    def test_sin_etiquetas_devuelve_lo_mismo_sin_trabajar(self):
        self.assertEqual(quitar_tool_calls_nativas("hola"), ("hola", 0))
        self.assertEqual(quitar_tool_calls_nativas(""), ("", 0))


class TestSeEntiendeLaPeticionDeMemoria(unittest.TestCase):

    def test_saca_la_consulta_del_bloque_de_alfa(self):
        self.assertEqual(consultas_de_memoria_nativas(CHAT_MARC), ["Marc"])

    def test_da_igual_como_llame_a_la_herramienta(self):
        for nombre in ("memory_search", "memoria_buscar", "search_memory",
                       "buscar_en_memoria", "MemorySearch"):
            with self.subTest(nombre):
                t = ('<tool_call>\n<function=' + nombre + '>\n<parameters>\n'
                     '{"query": "cumpleaños"}\n</parameters>\n</tool_call>')
                self.assertEqual(consultas_de_memoria_nativas(t), ["cumpleaños"])

    def test_acepta_consulta_y_texto_como_clave(self):
        for clave in ("query", "consulta", "texto", "clave"):
            with self.subTest(clave):
                t = ('<tool_call>\n<function=memory_search>\n'
                     '{"' + clave + '": "arepa"}\n</tool_call>')
                self.assertEqual(consultas_de_memoria_nativas(t), ["arepa"])

    def test_una_llamada_que_NO_es_de_memoria_no_cuenta(self):
        self.assertEqual(consultas_de_memoria_nativas(AGENTE_ALPHA), [])

    def test_sin_consulta_dentro_no_inventa_una(self):
        t = "<tool_call>\n<function=memory_search>\n<parameters>\n{}\n</parameters>\n</tool_call>"

        self.assertEqual(consultas_de_memoria_nativas(t), [])


class RouterPorTurnos:
    def __init__(self, respuestas):
        self.respuestas = list(respuestas)
        self.llamadas = []
        self.active_model = "modelo-falso"
        self.active_backend = self

    def _siguiente(self, prompt, system):
        self.llamadas.append({"prompt": prompt, "system": system})
        return self.respuestas.pop(0) if self.respuestas else ""

    def generate(self, prompt, system="", temperature=0.7, **kw):
        return {"success": True, "content": self._siguiente(prompt, system),
                "model_used": self.active_model, "backend_used": "falso"}

    def generate_stream(self, prompt, system="", temperature=0.7):
        texto = self._siguiente(prompt, system)
        for i in range(0, len(texto), 9):
            yield texto[i:i + 9]


class TestElChatCompletoConElCasoDeAlfa(VioletaTestCase):
    """De punta a punta: su pregunta sobre Marc, con el dialecto que salió."""

    def setUp(self):
        super().setUp()
        self.ag = VioletaAgent()
        self.ag.memory.set_user_name("Alfa")
        self.ag.memory.add_fact("Marc", "colaborador de Violeta desde el 7 de septiembre",
                                user="Alfa")

    def test_contesta_con_el_dato_en_vez_de_ensenar_el_bloque(self):
        self.ag.router = RouterPorTurnos(
            [CHAT_MARC, "Marc es tu colaborador desde el 7 de septiembre."])

        r = self.ag.chat("Busca en tu memoria qué sabes de Marc")

        self.assertNotIn("tool_call", r["content"])
        self.assertIn("colaborador", r["content"])
        self.assertEqual(len(self.ag.router.llamadas), 2, "no hizo la segunda pasada")

    def test_la_segunda_vuelta_recibe_el_dato_real(self):
        self.ag.router = RouterPorTurnos([CHAT_MARC, "Es tu colaborador."])

        self.ag.chat("¿qué sabes de Marc?")

        segunda = self.ag.router.llamadas[1]["system"]
        self.assertIn("RESULTADO DE TU BÚSQUEDA EN MEMORIA", segunda)
        self.assertIn("7 de septiembre", segunda)

    def test_si_no_hay_nada_guardado_NO_deja_la_burbuja_vacia(self):
        # El caso real de la comida favorita: buscó y no había. Lo peor que
        # puede pasar aquí es una burbuja en blanco, que para Alfa es «no
        # funciona».
        self.ag.router = RouterPorTurnos([
            '<tool_call>\n<function=memory_search>\n{"query": "zzzz"}\n</tool_call>'])

        r = self.ag.chat("¿qué sabes de zzzz?")

        self.assertTrue(r["content"].strip(), "burbuja vacía")
        self.assertNotIn("tool_call", r["content"])
        self.assertIn("no tengo nada guardado", r["content"])

    def test_un_bloque_que_NO_es_de_memoria_no_deja_la_burbuja_vacia(self):
        self.ag.router = RouterPorTurnos([AGENTE_ALPHA.split("Voy a verificar")[0]
                                          + AGENTE_ALPHA[AGENTE_ALPHA.index("<tool_call>"):]])

        r = self.ag.chat("lee un archivo")

        self.assertNotIn("tool_call", r["content"])
        self.assertTrue(r["content"].strip(), "burbuja vacía")


if __name__ == "__main__":
    unittest.main()

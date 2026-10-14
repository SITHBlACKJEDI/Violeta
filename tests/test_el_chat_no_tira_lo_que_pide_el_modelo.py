"""Si el modelo pide una herramienta desde el chat, se hace. No se tira.

EL CASO — 13 de octubre de 2026. Alfa, en el chat:

    muéstrame el INDICE.md de C:/AI/ESCARLATIA

Y Violeta, tras pensar cuatro minutos y medio:

    «Iba a usar una herramienta desde el chat, que no es donde se usan.
     Pídemelo otra vez y lo hago en modo agente.»

Lo pidió otra vez. Misma respuesta. Dos veces seguidas.

LO QUE PASABA POR DENTRO. Ornith no habla el dialecto de Violeta: cuando
quiere leer un fichero emite `<tool_call>` con el nombre de la herramienta,
que es como lo hace él. El chat ya sabía de eso desde el 21 de septiembre y lo
resolvió bien... **para la mitad del problema**:

    _consultas_nativas = consultas_de_memoria_nativas(raw_content)   # se rescatan
    raw_content, _nativas = quitar_tool_calls_nativas(raw_content)   # se tiran

Las peticiones de MEMORIA se entienden y se vuelven a ejecutar. Las de
cualquier otra herramienta --leer un fichero, listar una carpeta, buscar en la
web-- se tiran a la basura y se le pide a Alfa que repita.

Y el chat SÍ sabe ejecutar herramientas: para eso existe el bloque `[AGENTE]`,
que el propio prompt le enseña al modelo. El problema no era que no se pudiera:
era que lo pedido en el dialecto de Ornith no se traducía.

«Primero se ENTIENDE y luego se quita» --la regla del 21 de septiembre-- estaba
aplicada a una sola familia de herramientas.

LO QUE NO SE HACE: ejecutar a ciegas. La traducción produce una INSTRUCCIÓN
para el modo agente, que es quien pide confirmación antes de tocar nada. Leer
no rompe nada; escribir y borrar siguen pasando por donde ya pasaban.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.agent import instruccion_de_tool_calls_nativas

LEER = ('Voy a mirarlo.\n'
        '<tool_call>{"name": "fs_read", "arguments": '
        '{"path": "C:/AI/ESCARLATIA/INDICE.md"}}</tool_call>')


class SE_TRADUCE_A_UNA_INSTRUCCION(unittest.TestCase):

    def test_una_lectura_se_convierte_en_algo_ejecutable(self):
        i = instruccion_de_tool_calls_nativas(LEER)

        self.assertTrue(i, "la peticion se sigue tirando a la basura")

    def test_lleva_la_herramienta_que_pidio(self):
        self.assertIn("fs_read", instruccion_de_tool_calls_nativas(LEER))

    def test_y_lleva_sus_argumentos(self):
        """Sin la ruta, el agente tendria que adivinar de que archivo habla."""
        self.assertIn("INDICE.md", instruccion_de_tool_calls_nativas(LEER))

    def test_vale_para_cualquier_herramienta_no_solo_leer(self):
        i = instruccion_de_tool_calls_nativas(
            '<tool_call>{"name": "fs_list", "arguments": {"path": "C:/AI"}}</tool_call>')

        self.assertIn("fs_list", i)
        self.assertIn("C:/AI", i)

    def test_varias_peticiones_caben_en_una_instruccion(self):
        i = instruccion_de_tool_calls_nativas(
            '<tool_call>{"name": "fs_read", "arguments": {"path": "a.md"}}</tool_call>'
            '<tool_call>{"name": "fs_list", "arguments": {"path": "C:/AI"}}</tool_call>')

        self.assertIn("fs_read", i)
        self.assertIn("fs_list", i)


class LO_QUE_NO_SE_TOCA(unittest.TestCase):

    def test_la_memoria_sigue_siendo_de_la_memoria(self):
        """Las de memoria ya se resolvian bien y por otro camino --la segunda
        pasada del chat--. Mandarlas tambien al agente las haria dos veces."""
        i = instruccion_de_tool_calls_nativas(
            '<tool_call>{"name": "memoria_buscar", '
            '{"consulta": "cumpleaños"}}</tool_call>')

        self.assertFalse(i, "una busqueda en memoria no tiene que ir al agente")

    def test_un_texto_normal_no_produce_nada(self):
        self.assertFalse(instruccion_de_tool_calls_nativas(
            "Hola Alfa, el INDICE.md tiene 67 lineas."))

    def test_ni_el_vacio(self):
        self.assertFalse(instruccion_de_tool_calls_nativas(""))
        self.assertFalse(instruccion_de_tool_calls_nativas(None))


class EL_CHAT_LA_USA(unittest.TestCase):
    """Que este enchufado, no solo escrito. Van doce veces.

    Se mira el fuente porque levantar el chat entero aqui pediria un modelo
    cargado. Lo que se vigila es que la rama del callejon sin salida ya no
    exista tal cual estaba.
    """

    def fuente(self):
        return (Path(__file__).parent.parent / "core" / "agent.py").read_text(
            encoding="utf-8")

    def test_la_rama_que_mandaba_a_repetir_consulta_la_traduccion(self):
        """Con `rfind`, no con `find`.

        La primera version usaba `find` y pasaba en verde sin que yo hubiera
        tocado la rama: encontraba la frase en el DOCSTRING de la funcion
        nueva, donde la cito, y el nombre estaba justo al lado. Una prueba que
        se verificaba a si misma. Van dos en dos dias.
        """
        s = self.fuente()
        i = s.rfind("Iba a usar una herramienta desde el chat")

        self.assertGreater(i, 0, "ha cambiado el mensaje; revisar esta prueba")
        # Y que sea la del codigo, no la del docstring de mas arriba.
        self.assertGreater(i, s.find("def instruccion_de_tool_calls_nativas"))
        self.assertIn("instruccion_de_tool_calls_nativas", s[max(0, i - 2500):i],
                      "se sigue mandando a Alfa a repetir sin intentar hacerlo")


if __name__ == "__main__":
    unittest.main(verbosity=2)


class LA_INSTRUCCION_LLEVA_LO_QUE_PIDIO_ALFA(unittest.TestCase):
    """No se le dicta al agente la herramienta: se le dice el ENCARGO.

    EL CASO — 13 de octubre de 2026. Alfa pidio «muestrame el INDICE.md» y
    recibio una parafrasis, no el fichero. ¿Por que, si `fs_mostrar` existe?

    Porque el modelo del CHAT no la conoce: en el prompt del chat no hay lista
    de herramientas, asi que Ornith pidio `fs_read`, que es la que le sale de
    memoria. Y esta traduccion repetia ese nombre al pie de la letra, asi que
    el agente ejecutaba `fs_read` aunque TUVIERA `fs_mostrar` delante con su
    descripcion.

    El chat adivinaba la herramienta y se la imponia a quien si sabe elegirla.

    LA REGLA: la instruccion lleva LAS PALABRAS DE ALFA. El agente tiene la
    lista entera y la descripcion de cada una; que elija el que puede.
    """

    def test_las_palabras_de_alfa_van_en_la_instruccion(self):
        i = instruccion_de_tool_calls_nativas(LEER, "muestrame el INDICE.md")

        self.assertIn("muestrame el INDICE.md", i,
                      "el agente no sabe que pidio Alfa: solo que herramienta "
                      "adivino el modelo del chat")

    def test_sigue_llevando_la_pista_del_fichero(self):
        """Lo que el modelo ya averiguo --la ruta-- no se tira: ahorra un paso."""
        i = instruccion_de_tool_calls_nativas(LEER, "muestrame el INDICE.md")

        self.assertIn("INDICE.md", i)

    def test_y_NO_le_ordena_usar_esa_herramienta(self):
        """«Haz lo que ya habias decidido» era una orden. Ahora es una pista."""
        i = instruccion_de_tool_calls_nativas(LEER, "muestrame el INDICE.md").lower()

        self.assertNotIn("haz lo que ya habias decidido", i)

    def test_sin_mensaje_sigue_funcionando_como_antes(self):
        """No puede romperse si quien llama no pasa el mensaje."""
        self.assertTrue(instruccion_de_tool_calls_nativas(LEER))

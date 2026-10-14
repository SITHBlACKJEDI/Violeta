"""Cuando `fs_read` corta, dice CÓMO seguir. Si no, el modelo da vueltas.

EL CASO — 13 de octubre de 2026. Alfa pidió algo trivial: «muéstrame el .md en
buen formato, ROADMAP_20.md». Violeta lo intentó diez veces:

    📄 Leer: ROADMAP_20.md   ✓ 464 líneas, 26121 bytes
    🧠 Leer el archivo completo usando fs_read con un límite alto de líneas
    📄 Leer: ROADMAP_20.md   ✓ 464 líneas, 26121 bytes
    🧠 Leer el archivo con un max_lines suficientemente alto...
    📄 Leer: ROADMAP_20.md   ✓ 464 líneas, 26121 bytes
    ... hasta que el presupuesto de repeticiones cortó la tanda

Y en el chat lo dijo con sus palabras, que eran EXACTAS: «está cortado a
medias: salen 464 líneas y solo me dejó ver el principio».

LA CAUSA, y el bucle estaba programado:

    def para_modelo(self, resultado, tope=800):

El fichero se lee entero, pero al modelo se le enseñan **800 caracteres** --unas
doce líneas-- con el mensaje «... (truncado, 464 líneas total)».

El modelo hace lo único razonable: ve que hay 464 líneas, ve doce, y deduce que
le falta subir el límite. Sube `max_lines`... que no es lo que corta. `tope` no
se mueve. Mismo resultado, otra vuelta. **El mensaje le decía que había más y
no le decía cómo llegar a ello.**

LAS DOS MITADES DEL ARREGLO:

1. Un recorte tiene que ser **accionable**: «te doy las líneas 1-80 de 464;
   para seguir, `start_line=81`». Un callejón sin salida convierte a cualquier
   modelo en un bucle, y eso no es culpa del modelo.
2. `fs_read` necesita más presupuesto que 800. Las demás herramientas devuelven
   un resumen y 800 les sobra; la de leer un archivo tiene por ÚNICO trabajo
   entregar contenido. Doce líneas no es leer un archivo.

Lo que NO se hace: quitar el tope. Volcar 26 KB en cada paso del agente llena
la ventana y el problema vuelve disfrazado de otra cosa.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.herramientas.archivos import FsRead


def leido(total_lineas, desde=0, dadas=None, texto=None):
    """Lo que `read_file` devuelve, en su forma real."""
    dadas = total_lineas - desde if dadas is None else dadas
    cuerpo = texto if texto is not None else "\n".join(
        f"linea {i + 1} con algo de texto para ocupar sitio" for i in range(desde, desde + dadas))
    return {"result": {"success": True, "binary": False, "path": "X.md",
                       "size": len(cuerpo), "total_lines": total_lineas,
                       "start_line": desde, "truncated": desde + dadas < total_lineas,
                       "content": cuerpo}}


class UN_ARCHIVO_NORMAL_LLEGA_ENTERO(unittest.TestCase):

    def test_un_md_de_tamaño_corriente_no_se_corta(self):
        """El ROADMAP son 26 KB y es grande; un .md de notas son 2 o 3 KB y
        tiene que caber de una vez. Con 800 no cabia ni uno."""
        visto = FsRead().para_modelo(leido(60))

        self.assertNotIn("truncado", visto.lower())
        self.assertIn("linea 60", visto)

    def test_uno_pequeño_sale_tal_cual(self):
        visto = FsRead().para_modelo(leido(3, texto="# Titulo\n\nhola\n"))

        self.assertEqual(visto.strip(), "# Titulo\n\nhola")


class SI_CORTA_DICE_COMO_SEGUIR(unittest.TestCase):
    """El corazon del fallo: el callejon sin salida."""

    def visto(self):
        return FsRead().para_modelo(leido(464))

    def test_avisa_de_que_hay_mas(self):
        self.assertIn("464", self.visto())

    def test_y_NOMBRA_el_argumento_con_el_que_se_sigue(self):
        """Sin esto el modelo solo puede adivinar, y adivino `max_lines`, que
        no es lo que corta. Diez vueltas por un mensaje incompleto."""
        self.assertIn("start_line", self.visto())

    def test_y_DA_EL_NUMERO_exacto(self):
        """«Usa start_line» no basta: tiene que decir cual, o vuelve a
        adivinar. El numero sale de lo que se le acaba de entregar."""
        import re
        v = self.visto()
        m = re.search(r"start_line[=: ]+(\d+)", v)

        self.assertIsNotNone(m, f"no dice con que numero seguir: {v[-200:]}")
        self.assertGreater(int(m.group(1)), 1)

    def test_el_numero_es_LA_SIGUIENTE_linea_no_vale_cualquiera(self):
        """Si se equivoca, el modelo relee lo mismo o se salta un trozo."""
        import re
        # Se le entregan 40 lineas desde la 100: la siguiente es la 140.
        v = FsRead().para_modelo(leido(464, desde=100, dadas=40), tope=10**6)
        m = re.search(r"start_line[=: ]+(\d+)", v)

        self.assertIsNotNone(m)
        self.assertEqual(int(m.group(1)), 140)


class POR_EL_CAMINO_DE_VERDAD(unittest.TestCase):
    """El bucle del agente, no la herramienta suelta.

    Casi me la cuelo: las pruebas de arriba pasaban y por el camino real el
    arreglo no se aplicaba. `result_for_model()` pasa `max_chars=800` a mano a
    todas las herramientas, asi que pisaba el tope propio de `fs_read` y al
    modelo le seguian llegando doce lineas. La pieza construida y no
    enchufada, otra vez, y esta vez en la misma hora en que la construi.
    """

    def visto(self):
        from core.agent_mode import result_for_model
        cuerpo = "\n".join(f"linea {i + 1} con texto suficiente para ocupar"
                           for i in range(464))
        r = {"success": True,
             "result": {"success": True, "binary": False, "total_lines": 464,
                        "start_line": 0, "content": cuerpo}}
        return result_for_model("fs_read", r)

    def test_un_md_entero_llega_en_UNA_vuelta_o_en_pocas(self):
        """Con 800 caracteres, un archivo de 464 lineas son SEIS llamadas, y
        el presupuesto de repeticiones corta antes de terminar. Leer un fichero
        no puede costar una tanda entera."""
        self.assertGreater(len(self.visto()), 4000,
                           "el bucle del agente sigue pisando el tope de fs_read")

    def test_y_si_aun_asi_corta_sigue_diciendo_como_seguir(self):
        self.assertIn("start_line=", self.visto())


class LA_DESCRIPCION_SE_LO_CUENTA(unittest.TestCase):
    """Que el modelo sepa que existe antes de chocarse con el recorte."""

    def test_los_argumentos_explican_para_que_sirve_start_line(self):
        a = " ".join(str(v) for v in FsRead.args.values()).lower()

        self.assertIn("seguir", a + FsRead.descripcion.lower(),
                      "nada le dice que `start_line` es como se continua")


class LO_BINARIO_NO_CAMBIA(unittest.TestCase):

    def test_sigue_diciendo_que_es_binario(self):
        r = {"result": {"success": True, "binary": True, "size": 4096}}

        self.assertIn("binario", FsRead().para_modelo(r).lower())


if __name__ == "__main__":
    unittest.main(verbosity=2)

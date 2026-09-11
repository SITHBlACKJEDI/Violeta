"""Que Violeta escriba la habilidad y Alfa sólo la revise.

Alfa, 11 de septiembre de 2026: «si el usuario la sabe crear solo que la cree,
pero si es un usuario que quiere que ella misma cree la skill que tenga esa
opción».

LO QUE SE PRUEBA AQUÍ es lo único que puede fallar de verdad: **leer lo que
devuelve un modelo pequeño**. Un 9B no contesta JSON limpio: lo envuelve en
```json, le pone «Aquí tienes tu habilidad» delante, o las dos cosas. Rechazar
eso sería rechazar una respuesta correcta por cómo viene empaquetada, y el
usuario vería «no pudo escribirla» cuando sí pudo.

Y la otra mitad: que NO GUARDE. Una habilidad se le inyecta al modelo en cada
mensaje que la dispare, así que guardarla sin que Alfa la lea sería dejarle
editar su propio prompt sin supervisión.
"""
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

from core import skillkreator as sk  # noqa: E402

BUENA = ('{"nombre": "revisar-textos", "descripcion": "Busca repeticiones", '
         '"disparadores": "revisa, repeticiones", '
         '"instrucciones": "1. Lee el texto entero\\n2. Señala lo repetido"}')


class ModeloFalso:
    """Devuelve lo que se le diga, con la forma de `generate`."""

    def __init__(self, contenido, exito=True):
        self.contenido = contenido
        self.exito = exito
        self.veces = 0
        self.temperatura = None

    def generate(self, prompt, system="", temperature=0.7, **kw):
        self.veces += 1
        self.temperatura = temperature
        self.prompt = prompt
        return {"success": self.exito, "content": self.contenido,
                "model_used": "modelo-falso"}


class AgenteFalso:
    def __init__(self, backend):
        class R:
            pass
        self.router = R()
        self.router.active_backend = backend


def pedir(contenido, exito=True):
    b = ModeloFalso(contenido, exito)
    return sk.proponer("que revise mis textos", AgenteFalso(b)), b


class LeerLoQueDevuelveUnModeloPEQUENO(unittest.TestCase):
    """Un 9B no contesta JSON limpio, y eso no es culpa suya."""

    def test_json_a_secas(self):
        r, _ = pedir(BUENA)
        self.assertTrue(r["ok"], r.get("error"))
        self.assertEqual(r["campos"]["nombre"], "revisar-textos")

    def test_envuelto_en_bloque_de_codigo(self):
        r, _ = pedir("```json\n" + BUENA + "\n```")
        self.assertTrue(r["ok"], r.get("error"))

    def test_bloque_sin_etiqueta_de_lenguaje(self):
        r, _ = pedir("```\n" + BUENA + "\n```")
        self.assertTrue(r["ok"], r.get("error"))

    def test_con_cortesia_delante(self):
        r, _ = pedir("¡Claro, Alfa! Aquí tienes tu habilidad:\n\n" + BUENA)
        self.assertTrue(r["ok"], r.get("error"))

    def test_con_cortesia_delante_Y_bloque(self):
        # El caso mas comun de todos.
        r, _ = pedir("Aquí la tienes:\n```json\n" + BUENA + "\n```\n¿Te sirve?")
        self.assertTrue(r["ok"], r.get("error"))
        self.assertEqual(r["campos"]["disparadores"], "revisa, repeticiones")


class ElNombreEsUnIdentificador(unittest.TestCase):
    """No un título: va en una ruta y se escribe para invocarla."""

    def test_espacios_y_mayusculas_se_arreglan(self):
        r, _ = pedir(BUENA.replace('"revisar-textos"', '"Revisar Mis Textos"'))
        self.assertEqual(r["campos"]["nombre"], "revisar-mis-textos")

    def test_y_se_DICE_que_se_arreglo(self):
        # Un campo corregido en silencio es un campo que Alfa no revisa.
        r, _ = pedir(BUENA.replace('"revisar-textos"', '"Revisar Mis Textos"'))
        self.assertTrue(any("nombre" in a for a in r["avisos"]))

    def test_los_acentos_y_signos_no_rompen_la_ruta(self):
        r, _ = pedir(BUENA.replace('"revisar-textos"', '"revisión: ¡textos!"'))
        n = r["campos"]["nombre"]
        self.assertNotIn(":", n)
        self.assertNotIn("¡", n)
        self.assertNotIn(" ", n)
        self.assertTrue(n)


class LoQueNoPuedeFALTAR(unittest.TestCase):

    def test_sin_instrucciones_no_hay_habilidad(self):
        # Es la unica parte que no puede faltar: una habilidad SIN pasos es un
        # titulo, y guardarla dejaria una entrada muerta en la lista.
        r, _ = pedir(BUENA.replace('"1. Lee el texto entero\\n2. Señala lo repetido"', '""'))
        self.assertFalse(r["ok"])
        self.assertIn("instrucciones", r["error"].lower())

    def test_sin_disparadores_SI_vale_pero_se_avisa(self):
        # Sin ellos solo se activa si la pides por su nombre, que es util pero
        # NO es lo que el usuario espera al crearla.
        r, _ = pedir(BUENA.replace('"revisa, repeticiones"', '""'))
        self.assertTrue(r["ok"])
        self.assertTrue(any("disparador" in a for a in r["avisos"]))


class CuandoElModeloNoAYUDA(unittest.TestCase):

    def test_texto_que_no_es_json(self):
        r, _ = pedir("Pues mira, una habilidad es algo que te enseña a hacer cosas.")
        self.assertFalse(r["ok"])
        # Se enseña lo que dijo: es lo que permite saber si no entendio o
        # si divago.
        self.assertIn("dijo", r)

    def test_el_motor_falla(self):
        r, _ = pedir("", exito=False)
        self.assertFalse(r["ok"])
        self.assertTrue(r["error"])

    def test_sin_motor_no_revienta(self):
        class SinNada:
            def __init__(self):
                class R:
                    active_backend = None
                self.router = R()
        r = sk.proponer("algo", SinNada())
        self.assertFalse(r["ok"])
        self.assertIn("motor", r["error"].lower())

    def test_peticion_vacia(self):
        r = sk.proponer("   ", AgenteFalso(ModeloFalso(BUENA)))
        self.assertFalse(r["ok"])

    def test_una_peticion_vacia_NO_llama_al_modelo(self):
        # Un minuto del modelo del agente para decir «dime que quieres».
        b = ModeloFalso(BUENA)
        sk.proponer("", AgenteFalso(b))
        self.assertEqual(b.veces, 0)


class NO_GUARDA_NADA(unittest.TestCase):
    """La mitad importante de la decision."""

    def test_devuelve_los_campos_y_ya(self):
        r, _ = pedir(BUENA)
        self.assertIn("campos", r)
        # Si algun dia alguien le añade el guardado, esto salta.
        fuente = (RAIZ / "core" / "skillkreator.py").read_text(encoding="utf-8")
        self.assertNotIn("from .skills import guardar", fuente)
        self.assertNotIn("skills.guardar", fuente)

    def test_pide_poca_temperatura(self):
        # Escribir un procedimiento no es escribir un poema: aqui la
        # creatividad es ruido.
        _, b = pedir(BUENA)
        self.assertLessEqual(b.temperatura, 0.4)


if __name__ == "__main__":
    unittest.main()

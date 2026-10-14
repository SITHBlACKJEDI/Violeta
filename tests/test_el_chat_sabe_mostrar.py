"""El chat sabe que «muéstrame» no es «lee». Porque tiene un ejemplo.

EL CASO — 14 de octubre de 2026. La MISMA peticion, en los dos modos:

    modo agente:  fs_mostrar · 1 paso · 464 lineas, byte a byte      BIEN
    modo chat:    fs_read    · «tengo solo las lineas 1 a 179»       MAL

En agente funciona porque alli el modelo TIENE la lista de herramientas, con
`fs_mostrar` y su descripcion. En el chat no hay lista: lo unico que el modelo
ve del modo agente es el bloque `AGENTE_BLOCK`, con DOS EJEMPLOS:

    - "lee run.py"        -> [AGENTE] lee el archivo ... [/AGENTE]
    - "ejecuta los tests" -> [AGENTE] ejecuta python -m unittest ... [/AGENTE]

Alfa dice «muestrame» y el modelo lo mapea al ejemplo mas parecido que tiene:
**«lee»**. Y el agente obedece «lee» correctamente, con `fs_read`. Nadie se
equivoco: le faltaba el ejemplo.

Y ESTO YA ESTABA DIAGNOSTICADO EN SU PROPIO ROADMAP, punto C6a, desde el 7 de
septiembre: «el bloque [AGENTE] da dos ejemplos y los dos son de archivos, asi
que el modelo generaliza de lo que ve». Lo escribimos, lo dejamos ahi, y nos
volvio a morder cinco semanas despues con otra herramienta.

LA REGLA: lo que el chat puede pedirle al agente se enseña con EJEMPLOS, no
con una lista. Una capacidad que no tiene su ejemplo, para el chat no existe.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.prompts import AGENTE_BLOCK


class EL_BLOQUE_ENSEÑA_LAS_TRES_COSAS(unittest.TestCase):

    def test_leer_un_archivo(self):
        self.assertIn("lee el archivo", AGENTE_BLOCK)

    def test_ejecutar_algo(self):
        self.assertIn("ejecuta", AGENTE_BLOCK)

    def test_Y_MOSTRAR_UN_ARCHIVO(self):
        """El que faltaba. Sin el, «muestrame» acaba siendo `fs_read`."""
        b = AGENTE_BLOCK.lower()

        self.assertIn("muestrame", b.replace("é", "e").replace("á", "a"),
                      "el chat no tiene con que distinguir «muestrame» de «lee»")


class EL_EJEMPLO_USA_LA_PALABRA_QUE_EL_AGENTE_RECONOCE(unittest.TestCase):
    """El agente elige por la descripcion de sus herramientas. Si el ejemplo
    dice «lee», el agente hara `fs_read` aunque Alfa dijera «muestrame»: lo
    que llega al agente es la instruccion, no la frase original."""

    def instruccion_de_mostrar(self):
        for linea in AGENTE_BLOCK.splitlines():
            l = linea.lower().replace("é", "e").replace("á", "a")
            if "muestrame" in l and "[agente]" in l:
                return linea
        self.fail("no hay ejemplo de mostrar en el bloque")

    def test_la_instruccion_NO_dice_leer(self):
        i = self.instruccion_de_mostrar().lower()
        # Lo que va DENTRO del bloque, que es lo que recibe el agente.
        dentro = i.split("[agente]")[1] if "[agente]" in i else i

        self.assertNotIn("lee ", dentro,
                         "el ejemplo manda al agente a LEER: volveria a fs_read")

    def test_y_SI_dice_mostrar_o_enseñar(self):
        dentro = self.instruccion_de_mostrar().lower()

        self.assertTrue("muestra" in dentro or "enseña" in dentro
                        or "ensena" in dentro,
                        "la instruccion no usa el verbo que `fs_mostrar` reconoce")

    def test_y_lleva_ruta_absoluta_como_los_otros(self):
        """La regla del propio bloque: «como para alguien que NO ha leido esta
        conversacion»."""
        self.assertIn("C:/AI/ESCARLATIA", self.instruccion_de_mostrar())


if __name__ == "__main__":
    unittest.main(verbosity=2)

"""Violeta no abre ventanas de consola mientras trabaja.

EL CASO — 13 de octubre de 2026, primera corrida del Gauntlet. Alfa:

    «cada vez que iniciaba alguna de las tareas empezaban a salir ventanas
    emergentes en una de mis pantallas, parpadea rápidamente, no se fijan las
    pantallas y luego desaparece. Si estaba trabajando en Claude Code en otra
    pantalla estos parpadeos tomaban la atención y además se interrumpía lo que
    estuviera escribiendo.»

En Windows, `subprocess.run` sin `CREATE_NO_WINDOW` abre una consola aunque la
salida se capture. El Gauntlet llama a **pytest y a git en cada tarea** --para
medir la suite antes y después, y para el checkpoint--, así que parpadeaba
varias veces por tarea, durante toda la corrida.

Y le robaba el foco mientras escribía en otra pantalla, que es lo peor: no es
un detalle estético, le interrumpe el trabajo.

LO QUE DUELE: la bandera ya estaba puesta en ONCE sitios del código
--`arranque.py`, `codigo.py`, `ficha.py`...--. El patrón existía, estaba
aprendido y escrito. Estos se quedaron fuera.

Por eso esta prueba no mira un fichero concreto: **recorre todo el código y
exige la bandera en cada llamada a subprocess.** Si mañana alguien añade otra,
se pone roja el mismo día.
"""
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

RAIZ = Path(__file__).parent.parent

# Lo que se mira: el codigo que corre cuando Violeta trabaja. Las pruebas y los
# scripts sueltos no: los lanza Alfa a mano desde una consola que ya esta
# abierta.
CARPETAS = ["core", "backends"]
SUELTOS = ["server.py", "run.py"]

LLAMADA = re.compile(r"subprocess\.(run|Popen|call|check_output|check_call)\s*\(")


def fuentes():
    for c in CARPETAS:
        yield from sorted((RAIZ / c).rglob("*.py"))
    for f in SUELTOS:
        p = RAIZ / f
        if p.is_file():
            yield p


class NINGUNA_VENTANA_AL_TRABAJAR(unittest.TestCase):

    def test_toda_llamada_a_subprocess_oculta_la_consola(self):
        culpables = []
        for p in fuentes():
            texto = p.read_text(encoding="utf-8", errors="replace")
            lineas = texto.splitlines()
            for m in LLAMADA.finditer(texto):
                n = texto[:m.start()].count("\n")
                # La bandera puede ir unas lineas mas abajo, en los argumentos.
                # La bandera puede ir mas abajo (entre los argumentos) o mas
                # arriba (asignada a una variable, como hace motores.py).
                ventana = "\n".join(lineas[max(0, n - 8):n + 24])
                # Vale la bandera literal, una constante que la lleve, o `startupinfo`.
                if ("creationflags" in ventana or "startupinfo" in ventana
                        or "VENTANA A PROPOSITO" in ventana):
                    continue
                # Una anotacion de tipo no lanza nada.
                if ":" in lineas[n] and "=" not in lineas[n].split("subprocess")[0][-3:]:
                    if re.search(r":\s*subprocess\.", lineas[n]):
                        continue
                culpables.append(f"{p.relative_to(RAIZ)}:{n + 1}  {lineas[n].strip()[:60]}")

        self.assertEqual(culpables, [],
                         "estas abren una consola en Windows y le roban el "
                         "foco a Alfa mientras escribe:\n  " + "\n  ".join(culpables))


class LA_BANDERA_ES_SOLO_DE_WINDOWS(unittest.TestCase):
    """`CREATE_NO_WINDOW` no existe en Linux ni en Mac: usarla a secas
    reventaria Violeta ahi. Siempre con la guarda de `os.name`."""

    def test_siempre_va_con_su_guarda(self):
        sueltas = []
        for p in fuentes():
            texto = p.read_text(encoding="utf-8", errors="replace")
            lineas = texto.splitlines()
            for n, l in enumerate(lineas):
                if "CREATE_NO_WINDOW" not in l:
                    continue
                ventana = "\n".join(lineas[max(0, n - 6):n + 4])
                if 'os.name' not in ventana and 'sys.platform' not in ventana:
                    sueltas.append(f"{p.relative_to(RAIZ)}:{n + 1}")

        self.assertEqual(sueltas, [],
                         "CREATE_NO_WINDOW sin guarda de os.name: "
                         "revienta fuera de Windows\n  " + "\n  ".join(sueltas))


if __name__ == "__main__":
    unittest.main(verbosity=2)

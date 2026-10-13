"""Lo variable va al final del prompt. Las habilidades también.

EL HALLAZGO — 13 de octubre de 2026. Vino del chat REPOS, analizando un paper
sobre cachés KV que no se adopta: *¿estamos reutilizando la caché de prefijo
que llama.cpp ya nos da gratis?*

`build_system_prompt()` tenía nueve bloques y el **segundo** era
`skills.bloque_prompt(conversation[-1500:])`, que depende del último mensaje.
Y devuelve **cadena vacía** si ninguna de las tres habilidades dispara, así que
no sólo cambia de contenido: **aparece y desaparece** turno a turno.

Medido antes de tocar nada, con la memoria y la personalidad reales:

    prompt completo                     10.325 caracteres
    primer byte que difiere                  497
    prefijo conservado                         4 %
    prefijo REPROCESADO                       96 %

El bloque mide 573 caracteres cuando dispara. **Costaba 573 y tiraba 9.828.**

LA IRONÍA, ESCRITA EN EL PROPIO ARCHIVO. El comentario del bloque de la ficha
decía ya, siete líneas más abajo del fallo:

> «todo lo estático va delante de lo variable para que llama.cpp lo cachee con
> el resto del prefijo»

Y el del reloj:

> «EL RELOJ VA EL ÚLTIMO, y no es descuido. Cambia cada minuto: puesto delante,
> invalidaría la caché de prefijo de llama.cpp en cada mensaje»

La regla estaba escrita dos veces. Quien puso el reloj al final sabía
exactamente por qué; nadie miró lo que ya había arriba.

POR QUÉ ESTA PRUEBA MIDE Y NO LEE. Comprobar «que la llamada a skills esté
después de tal línea» se rompe en cuanto alguien reordena, y además no prueba
nada: lo que importa no es el orden en el fichero, es **dónde diverge el
prefijo**. Esto construye los dos prompts de verdad y compara byte a byte. Es
determinista: no depende de la máquina ni del día.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.prompts import build_system_prompt
from core.skills import carpeta

QUE_DISPARA = "Alfa: revisa el codigo de core/prompts.py y dime que ves"
CONV = "Alfa: hola\nVioleta: hola, Alfa\n" * 10

# LA HABILIDAD SE SIEMBRA AQUI, no se usa la de `data/skills/`.
#
# La primera version de esta prueba daba por hecho que `revisar-codigo` estaria
# en disco, y paso en VERDE por el motivo equivocado: `tests/base.py` apunta
# VIOLETA_DATA_DIR a un temporal para toda la suite, asi que no habia ninguna
# habilidad, el bloque salia vacio, los dos prompts eran casi iguales y la
# divergencia daba estupenda. Una prueba que mide la ausencia de lo que
# pretende medir.
SEMILLA = """---
descripcion: Revisa un archivo y dice solo lo que esta mal
disparadores: revisa, revisar, echale un ojo
activa: true
---
Cuando te pidan revisar codigo, leelo entero antes de opinar y señala solo lo
que esta MAL, con la linea exacta. Lo que tu harias distinto no es un error.
"""


def prompt(conversacion):
    return build_system_prompt(
        personality_context="TU PERSONALIDAD: directa, mide antes de creer.",
        memory_context="SOBRE ALFA: " + ("dato cualquiera. " * 120),
        conversation=conversacion, include_agent=True)


def divergencia():
    """(byte en que difieren, longitud del mas corto)."""
    a, b = prompt(CONV), prompt(CONV + QUE_DISPARA)
    n = min(len(a), len(b))
    return next((k for k in range(n) if a[k] != b[k]), n), n


class BaseConHabilidad(unittest.TestCase):
    """Siembra la habilidad en el directorio de datos de la prueba."""

    def setUp(self):
        self.ruta = carpeta() / "revisar-codigo.md"
        self.ruta.parent.mkdir(parents=True, exist_ok=True)
        self.ruta.write_text(SEMILLA, encoding="utf-8")
        # El seguro del seguro: si esto no dispara, la prueba de abajo mediria
        # dos prompts identicos y saldria verde sin probar nada.
        from core.skills import bloque_prompt
        assert bloque_prompt(QUE_DISPARA), "la habilidad sembrada no dispara"

    def tearDown(self):
        try:
            self.ruta.unlink()
        except Exception:
            pass


class EL_PREFIJO_SE_CONSERVA(BaseConHabilidad):

    def test_la_habilidad_no_rompe_el_prompt_por_la_mitad(self):
        """La medida que lo motiva todo. Antes: byte 497 de 10.325."""
        i, n = divergencia()
        conservado = i * 100 // n

        self.assertGreater(conservado, 90,
                           f"el prefijo diverge en el byte {i:,} de {n:,}: se "
                           f"reprocesa el {100 - conservado}% en cada mensaje")

    def test_la_habilidad_SIGUE_llegando_al_modelo(self):
        """Lo que no puede pasar por arreglar la cache: perderla. Las
        habilidades son procedimientos que Alfa le enseño; si dejan de
        inyectarse, el arreglo cuesta mas de lo que ahorra."""
        con = prompt(CONV + QUE_DISPARA)

        self.assertIn("HABILIDADES QUE APLICAN", con)

    def test_y_NO_aparece_cuando_ninguna_dispara(self):
        self.assertNotIn("HABILIDADES QUE APLICAN", prompt(CONV))

    def test_el_reloj_sigue_siendo_lo_ultimo(self):
        """Cambia cada minuto: es lo mas variable que hay. Si el bloque de
        habilidades se pusiera DESPUES, el reloj dejaria de ser el ultimo y
        volveriamos a romper el prefijo cada sesenta segundos."""
        p = prompt(CONV + QUE_DISPARA)
        i_hab = p.rfind("HABILIDADES QUE APLICAN")
        i_rel = p.rfind("Hoy es")

        self.assertGreater(i_hab, 0)
        self.assertGreater(i_rel, i_hab,
                           "el reloj ha dejado de ser el ultimo bloque")


class LO_ESTATICO_SIGUE_DELANTE(BaseConHabilidad):
    """Que el arreglo no haya movido lo que ya estaba bien."""

    def test_el_modelo_y_las_reglas_van_antes_que_la_conversacion(self):
        p = prompt(CONV)

        self.assertLess(p.find("REGLAS BASE"), p.find("CONVERSACIÓN YA EMPEZADA"))

    def test_dos_conversaciones_distintas_comparten_todo_lo_de_antes(self):
        """Lo estatico es identico aunque cambie la charla: eso es lo que la
        cache reutiliza."""
        a = prompt("Alfa: una cosa\n")
        b = prompt("Alfa: otra cosa completamente distinta\n")
        i = next((k for k in range(min(len(a), len(b))) if a[k] != b[k]), 0)

        self.assertGreater(i, 3000,
                           "lo estatico ya no es comun a las dos: algo variable "
                           "se ha colado delante otra vez")


if __name__ == "__main__":
    unittest.main(verbosity=2)

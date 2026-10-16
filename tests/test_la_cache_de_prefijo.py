"""Lo que cambia va al FINAL del prompt, o se reprocesa todo cada vez.

MEDIDO EL 16 DE OCTUBRE DE 2026 contra el llama-server de Alfa, con un
prefijo de ~2.700 tokens y Ornith cargado:

    prefijo nuevo .................. 4,8 s
    mismo prefijo .................. 0,4 s
    mismo prefijo .................. 0,3 s
    una palabra al PRINCIPIO ....... 6,3 s

La caché de prefijo funciona. Lo que no funcionaba era dónde poníamos las
cosas: el prompt de Violeta **empezaba** por el bloque del cerebro, que es lo
más volátil de todo el sistema. Lo escribe `describir()` con lo que conteste
llama-server en ese momento: nombre del modelo, motor, parámetros y tamaño
del contexto. Medido el mismo día, ese bloque son 432 caracteres con el motor
apagado y 558 con Ornith cargado.

O sea que bastaba con que el motor cargara el modelo --o que Alfa tocara el
contexto, o cambiara de modelo-- para que el primer bloque cambiara y hubiera
que reprocesar el prompt ENTERO desde el token cero.

Lo que costaba, medido en vivo mientras le pasaba a Alfa por Telegram:

    11:48:39  llega el mensaje
    11:53:3x  termina de LEER el prompt: 5.684 tokens, 295 segundos

Casi cinco minutos antes de escribir la primera letra.

La regla ya estaba escrita en este proyecto y aplicada a otras dos piezas: el
bloque de habilidades se movió al final, y el reloj va el último «para no
romper la caché de prefijo cada minuto». Al bloque del cerebro no se le
aplicó, y encima su comentario decía «va lo PRIMERO» --por un motivo que era
cierto (que sepa qué modelo es) y que no exige estar al principio: está en el
mismo system prompt o esté donde esté--.
"""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

from core import prompts  # noqa: E402

# Los dos estados de verdad del bloque, medidos: apagado y cargado.
APAGADO = ("TU CEREBRO AHORA MISMO:\n  En el chat: ornith-1.5-35b por "
           "llama.cpp\n  En modo agente: ornith-1.5-35b por llama.cpp")
CARGADO = ("TU CEREBRO AHORA MISMO:\n  En el chat: ornith-1.5-35b por "
           "llama.cpp · 36B · 16.384 tokens de contexto · sabe usar "
           "herramientas, razonar antes de contestar\n  En modo agente: "
           "ornith-1.5-35b por llama.cpp · 36B · 16.384 tokens de contexto · "
           "sabe usar herramientas, razonar antes de contestar")


def _prefijo_comun(a: str, b: str) -> int:
    n = 0
    for x, y in zip(a, b):
        if x != y:
            break
        n += 1
    return n


class LO_VOLATIL_NO_PUEDE_IR_PRIMERO(unittest.TestCase):

    def construir(self, bloque):
        from core import cerebro
        with patch.object(cerebro, "bloque_prompt", return_value=bloque):
            return prompts.build_system_prompt(
                personality_context="soy Violeta",
                memory_context="Alfa programa",
                conversation="Usuario: hola\nVioleta: hola",
                include_tools=True)

    def test_el_prompt_NO_empieza_por_el_bloque_del_cerebro(self):
        p = self.construir(CARGADO)

        self.assertFalse(p.lstrip().startswith("TU CEREBRO"),
                         "lo que cambia con el motor vuelve a estar en el "
                         "byte cero: cada cambio reprocesa el prompt entero")

    def test_cambiar_de_estado_conserva_CASI_TODO_el_prefijo(self):
        """La prueba de verdad, y la que mide lo que cuesta.

        Dos prompts que sólo se diferencian en el bloque del cerebro tienen
        que compartir casi todo por delante. Antes compartían 23 caracteres
        --lo que hay hasta la primera diferencia dentro del bloque-- y eso es
        reprocesar los 5.684 tokens desde el principio.
        """
        a = self.construir(APAGADO)
        b = self.construir(CARGADO)
        comun = _prefijo_comun(a, b)

        self.assertGreater(comun, int(min(len(a), len(b)) * 0.8),
                           f"sólo comparten {comun} de {min(len(a), len(b))} "
                           f"caracteres: la caché se rompe casi al principio")

    def test_pero_SIGUE_ESTANDO(self):
        """Moverlo no puede ser perderlo. Alfa le preguntó qué modelo era y
        contestó que no podía saberlo; por eso se puso. Al final sirve igual:
        está en el mismo system prompt."""
        p = self.construir(CARGADO)

        self.assertIn("TU CEREBRO", p)
        self.assertIn("16.384 tokens de contexto", p)


class Y_LAS_REGLAS_SI_VAN_DELANTE(unittest.TestCase):
    """Lo estable primero. Es la mitad que hace útil a la otra."""

    def test_el_prompt_empieza_por_algo_que_no_cambia(self):
        from core import cerebro
        with patch.object(cerebro, "bloque_prompt", return_value=CARGADO):
            p = prompts.build_system_prompt(conversation="", include_tools=True)

        self.assertTrue(p.lstrip().startswith("REGLAS BASE"),
                        "lo primero del prompt tiene que ser lo mas estable")


if __name__ == "__main__":
    unittest.main(verbosity=2)

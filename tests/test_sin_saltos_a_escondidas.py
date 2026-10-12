"""Quedarse sin créditos NO le cambia el cerebro a Violeta por la espalda.

EL CASO — 11 de octubre de 2026. Alfa tenía el chat apuntado a la nube, le
escribió, y recibió una respuesta normal... de `qwen3.5:9b`, un modelo cinco
veces más pequeño que el que había elegido. El servidor probó su backend,
falló, y siguió bajando por la lista hasta que algo contestó. Lo único que lo
delataba era un `fallback_notice` que la interfaz no enseñaba.

Tardó 59 segundos y contestó peor, y él no tenía forma de saber por qué.

LA DISTINCIÓN QUE HACE FALTA. El respaldo no está mal: si `llama-server` se ha
caído, seguir hablando por Ollama es lo útil, y la alternativa es quedarse sin
chat. Pero hay fallos que el respaldo **tapa** en vez de resolver:

    402  la cuenta de Ollama Cloud se quedó sin créditos
    410  ese modelo ya no existe
    401  ese camino pide una llave

Los tres los arregla Alfa en diez segundos —cambia de cuenta en la app de
Ollama, o elige otro modelo— y los tres son invisibles si otro backend
contesta en su lugar. Saltar ahí es gastarle un cerebro distinto sin decírselo
y dejarle el problema escondido para mañana.

LA REGLA: si el fallo lo tiene que resolver él, se para y se le dice. Si es que
un motor no está, se salta como siempre. Es la misma regla del 15 de
septiembre, escrita entonces para el agente: «un motor declarado es una
elección legítima; lo que falta es arrancarlo, no cambiar de modelo a espaldas
del usuario».
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from backends.ollama_backend import lo_arregla_alfa


class LoQueNoSeTAPA_CON_OTRO_MOTOR(unittest.TestCase):

    def test_sin_creditos(self):
        self.assertTrue(lo_arregla_alfa(
            "402 Client Error: Payment Required for url: ..."))

    def test_modelo_retirado(self):
        self.assertTrue(lo_arregla_alfa("410 Client Error: Gone for url: ..."))

    def test_pide_llave(self):
        self.assertTrue(lo_arregla_alfa(
            "401 Client Error: Unauthorized for url: ..."))

    def test_tambien_si_ya_viene_traducido(self):
        """El servidor ve el mensaje ya en castellano, no el volcado crudo:
        `explicar_fallo()` traduce dentro del backend. Si esto sólo mirara los
        números, la guarda no saltaría nunca donde importa."""
        self.assertTrue(lo_arregla_alfa(
            "La cuenta de Ollama Cloud se ha quedado sin créditos, así que "
            "'glm-5.2:cloud' no va a contestar."))


class LoQueSI_SE_SALTA(unittest.TestCase):
    """El respaldo sigue vivo: sin esto, un motor caído deja a Alfa sin chat."""

    def test_un_motor_apagado(self):
        self.assertFalse(lo_arregla_alfa(
            "No encuentro a Ollama en localhost:11434. Comprueba que está "
            "arrancado: `ollama serve`."))

    def test_un_tiempo_de_espera(self):
        self.assertFalse(lo_arregla_alfa("Me quedé sin tiempo esperando a ornith"))

    def test_un_fallo_que_no_conocemos(self):
        """Ante la duda, se salta: dejarle sin chat por un fallo que no
        entendemos es peor que contestarle con otro motor y decirlo."""
        self.assertFalse(lo_arregla_alfa("algo rarísimo que nunca habíamos visto"))

    def test_sin_error_no_hay_nada_que_decidir(self):
        self.assertFalse(lo_arregla_alfa(""))
        self.assertFalse(lo_arregla_alfa(None))


class ElServidorLA_CONSULTA(unittest.TestCase):
    """Que la guarda esté enchufada, no sólo escrita.

    Se mira el código fuente por lo mismo que `test_reposo.py` mira los tres
    endpoints: lo que falla una y otra vez en este proyecto no es escribir la
    pieza, es acordarse de llamarla. Van diez veces.
    """

    def fuente(self):
        return (Path(__file__).parent.parent / "server.py").read_text(encoding="utf-8")

    def test_el_bucle_de_respaldo_del_chat_la_llama(self):
        s = self.fuente()
        i = s.find("for backend_name in fallback_order:")

        self.assertGreater(i, 0, "ha cambiado el bucle de respaldo")
        self.assertIn("lo_arregla_alfa", s[i:i + 2000],
                      "el chat vuelve a saltar de motor sin mirar por qué fallo")


if __name__ == "__main__":
    unittest.main(verbosity=2)

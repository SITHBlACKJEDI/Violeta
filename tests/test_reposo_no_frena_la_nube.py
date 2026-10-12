"""Dormida tampoco bloquea la nube EN LA PUERTA, no sólo en el backend.

EL MISMO FALLO DE ALCANCE, UN PISO MÁS ARRIBA.

El 26 de septiembre de 2026 se arregló que `OllamaBackend._en_reposo()` no
bloqueara un modelo que corre en los servidores de Ollama: el reposo existe
para liberar RAM y GPU, y un modelo de nube no gasta un byte de esta máquina.
La regla estaba bien y el alcance estaba mal: preguntaba «¿está dormida?»
cuando la pregunta es «¿esto va a gastar memoria de ESTA máquina?».

Se arregló el backend. **Los endpoints cortan antes de llegar al backend.**

    server.py:401   if _dormida():  -> devuelve el aviso y no mira el modelo

Así que el arreglo de septiembre no se notaba por la puerta principal. Lo
encontré el 12 de octubre probando la nube: Alfa la había dejado dormida la
noche anterior y un `glm-5.2:cloud` recibió «Estoy en reposo: he soltado los
modelos para dejarte libre la RAM».

Y ESTO IMPORTA MÁS DE LO QUE PARECE. Dormida es EXACTAMENTE cuando Alfa quiere
la nube: con 6 GB libres de 31,9 porque está programando en Operiva por SSH,
con dos brokers y TradingView abiertos. Pedir nube con la máquina llena es el
caso de uso, no la excepción. Bloquearlo deja a Violeta sin servir para nada
justo cuando más falta hace.

LO QUE NO PUEDE ROMPERSE: dormida tiene que seguir bloqueando lo local a
cal y canto. Ese candado costó un susto —el modo agente cargó 7,1 GB con ella
supuestamente dormida, en mitad de un experimento— y la razón de que esté en
el backend Y en los endpoints es que bloquear puerta por puerta es jugar al
topo.
"""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from core import reposo


class LaPreguntaCorrecta(unittest.TestCase):
    """`frena(modelo)`: ¿hay que parar ESTO que me piden?"""

    def dormida(self, si=True):
        return patch.object(reposo, "dormida", return_value=si)

    def test_despierta_no_frena_nada(self):
        with self.dormida(False):
            self.assertFalse(reposo.frena("ornith-1.5:35b"))
            self.assertFalse(reposo.frena("glm-5.2:cloud"))

    def test_dormida_SIGUE_frenando_lo_local(self):
        with self.dormida():
            self.assertTrue(reposo.frena("ornith-1.5:35b"))

    def test_pero_NO_frena_un_modelo_de_nube(self):
        with self.dormida():
            self.assertFalse(reposo.frena("glm-5.2:cloud"))

    def test_ni_con_el_guion_delante(self):
        with self.dormida():
            self.assertFalse(reposo.frena("qwen3-coder:480b-cloud"))

    def test_un_nombre_que_solo_MENCIONA_la_palabra_no_cuela(self):
        """Si colara, el reposo se saltaría solo y Alfa se quedaría sin RAM
        sin entender por qué. El sufijo va al FINAL."""
        with self.dormida():
            self.assertTrue(reposo.frena("cloudy-llama:7b"))
            self.assertTrue(reposo.frena("nubecloud:3b"))

    def test_sin_saber_que_modelo_es_SE_FRENA(self):
        """Ante la duda, el lado seguro es no cargar nada: equivocarse hacia
        el otro lado le revienta un experimento y le llena la memoria."""
        with self.dormida():
            self.assertTrue(reposo.frena(None))
            self.assertTrue(reposo.frena(""))


# Que las cuatro puertas usen esta pregunta y no `dormida()` lo vigila
# `test_reposo.TestLasPuertasDelServidor`, que es donde vive esa guardia desde
# septiembre. Aquí sólo se fija QUÉ tiene que contestar la pregunta.


if __name__ == "__main__":
    unittest.main(verbosity=2)

"""La sonda de puerto: rapida, muda y sin sorpresas.

Existe porque preguntarle a un servidor apagado con `requests` costaba
4 segundos, y eso se pregunta al abrir la aplicacion, al construir cada
prompt y al listar modelos. El 2026-09-03 la pagina tardaba 15,3 s en cargar
y 13,4 de esos eran sondas a servidores que no estaban.

Lo que se prueba aqui no es que funcione: es que NO TARDE y que NO LANCE.
"""
import sys
import time
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from core import red


class TestPuertoAbierto(unittest.TestCase):

    def setUp(self):
        red.olvidar()

    def test_puerto_cero_es_no(self):
        """Sin puerto no hay nada que sondear, y no se toca la red."""
        with patch("socket.create_connection") as conectar:
            self.assertFalse(red.puerto_abierto(puerto=0))
        conectar.assert_not_called()

    def test_puerto_muerto_no_lanza_y_es_rapido(self):
        t = time.perf_counter()
        vivo = red.puerto_abierto("127.0.0.1", 9)   # discard, nadie escucha
        tardo = time.perf_counter() - t
        self.assertFalse(vivo)
        self.assertLess(tardo, 1.0, "una sonda a un puerto muerto no puede tardar")

    def test_puerto_vivo_es_si(self):
        import socket
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        s.listen(1)
        try:
            self.assertTrue(red.puerto_abierto("127.0.0.1", s.getsockname()[1]))
        finally:
            s.close()


class TestDeUrl(unittest.TestCase):

    def setUp(self):
        red.olvidar()

    def test_url_rota_es_no(self):
        self.assertFalse(red.de_url(""))

    def test_lo_de_fuera_no_se_sondea(self):
        """api.ollama.com y demas: True sin preguntar.

        Una sonda de socket a internet tarda lo que tarde la red, que es justo
        lo que estamos evitando. Lo remoto se comprueba al usarlo.
        """
        with patch("socket.create_connection") as conectar:
            self.assertTrue(red.de_url("https://api.ollama.com"))
        conectar.assert_not_called()

    def test_localhost_y_127_son_el_mismo_sitio(self):
        """`localhost` resuelve a IPv6 primero en Windows y eso costaba 700 ms.

        Se sondea siempre 127.0.0.1, venga la URL como venga.
        """
        with patch.object(red, "puerto_abierto", return_value=True) as sonda:
            red.de_url("http://localhost:8080")
        sonda.assert_called_once()
        self.assertEqual(sonda.call_args[0][0], "127.0.0.1")

    def test_puerto_por_defecto_segun_esquema(self):
        with patch.object(red, "puerto_abierto", return_value=False) as sonda:
            red.de_url("https://127.0.0.1")
        self.assertEqual(sonda.call_args[0][1], 443)


class TestMemoriaCorta(unittest.TestCase):
    """Una cache de segundo y medio. Lo justo para no repetir la misma
    pregunta tres veces al abrir la pagina, y lo bastante corta para que
    arrancar un motor se note enseguida."""

    def setUp(self):
        red.olvidar()

    def test_la_segunda_pregunta_no_toca_la_red(self):
        with patch("socket.create_connection", side_effect=OSError):
            self.assertFalse(red.puerto_abierto("127.0.0.1", 9))
        with patch("socket.create_connection") as conectar:
            self.assertFalse(red.puerto_abierto("127.0.0.1", 9))
        conectar.assert_not_called()

    def test_olvidar_vuelve_a_preguntar(self):
        with patch("socket.create_connection", side_effect=OSError):
            red.puerto_abierto("127.0.0.1", 9)
        red.olvidar()
        with patch("socket.create_connection", side_effect=OSError) as conectar:
            red.puerto_abierto("127.0.0.1", 9)
        conectar.assert_called_once()

    def test_puertos_distintos_no_se_confunden(self):
        with patch("socket.create_connection", side_effect=OSError):
            red.puerto_abierto("127.0.0.1", 9)
        with patch("socket.create_connection") as conectar:
            red.puerto_abierto("127.0.0.1", 11434)
        conectar.assert_called_once()


class TestBackendsUsanLaSonda(unittest.TestCase):
    """El motivo de todo esto: que los backends no cuesten segundos."""

    def setUp(self):
        red.olvidar()

    def test_ollama_apagado_falla_rapido(self):
        from backends.ollama_backend import OllamaBackend
        b = OllamaBackend(base_url="http://127.0.0.1:9")
        with patch("requests.get") as pedir:
            self.assertFalse(b.health_check())
        pedir.assert_not_called()

    def test_llamacpp_apagado_falla_rapido(self):
        from backends.llamacpp_backend import LlamacppBackend
        b = LlamacppBackend(base_url="http://127.0.0.1:9")
        with patch("requests.get") as pedir:
            self.assertFalse(b.health_check())
            self.assertEqual(b.list_models(), [])
        pedir.assert_not_called()

    def test_la_nube_NUNCA_sale_a_internet(self):
        """Lo mismo que protegia antes, en una forma mas fuerte.

        Hasta el 12 de octubre de 2026 este backend apuntaba a
        api.ollama.com, y la guarda era: sin llave no preguntes, que cuesta un
        viaje por internet al abrir la aplicacion. Ahora la nube entra por el
        demonio de casa --que es quien hace de puente cuando Alfa tiene sesion
        abierta en la app de Ollama-- asi que ya no PUEDE salir a internet.

        La propiedad que se vigila es la misma: abrir Violeta no cuesta una
        vuelta a un servidor remoto. Y ademas, con el demonio apagado falla
        por la sonda de puerto, sin hablar HTTP.
        """
        from backends.ollama_backend import OllamaBackend

        self.assertNotIn("api.ollama.com", OllamaBackend(cloud=True).base_url)

        b = OllamaBackend(cloud=True, base_url="http://127.0.0.1:9")
        with patch("requests.get") as pedir:
            self.assertFalse(b.health_check())
            self.assertEqual(b.list_models(), [])
        pedir.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)

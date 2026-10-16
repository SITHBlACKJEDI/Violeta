"""Un mensaje de Telegram se ve en la aplicación MIENTRAS pasa.

ALFA, 16 de octubre de 2026, con las capturas delante: «sale el mensaje que
escribo en telegram en el chat de la aplicación pero sólo cuando recargo el
navegador, no sale instantáneamente, no veo trabajar a Violeta».

Lo que faltaba son tres piezas, y aquí se prueban las dos de servidor:

  1. `core/sucesos.py` -- dónde publicar. Ya tiene sus pruebas aparte.
  2. `/api/sucesos` -- un stream SIEMPRE ABIERTO al que la página se engancha
     al arrancar, no uno por petición.
  3. El puente de los canales, que publica lo que pasa.

Y la tercera es `ui/js/sucesos.js`, que pinta. De esa se comprueba aquí que
está enchufada: van catorce veces la pieza construida y sin conectar.

POR QUÉ UN STREAM SIEMPRE ABIERTO Y NO PREGUNTAR CADA SEGUNDO. Preguntar
gasta una petición por segundo por pestaña para decir «no hay nada» el 99 %
de las veces, y aun así llega tarde. Y «pensando» no se puede preguntar: es
un estado que empieza y termina, no algo que esté escrito en ningún lado.
"""
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

from core import sucesos  # noqa: E402


class HAY_UN_STREAM_SIEMPRE_ABIERTO(unittest.TestCase):

    def fuente(self):
        return (RAIZ / "server.py").read_text(encoding="utf-8")

    def test_existe_el_endpoint(self):
        s = self.fuente()

        self.assertIn('"/api/sucesos"', s,
                      "sin un stream permanente la pagina solo se entera de "
                      "los turnos que lanza ella misma")

    def test_es_un_stream_de_sucesos(self):
        s = self.fuente()
        i = s.find('"/api/sucesos"')

        self.assertIn("text/event-stream", s[i:i + 2600])

    def test_y_se_da_de_baja_al_cerrarse(self):
        """Una pestaña cerrada que sigue suscrita es una cola que nadie vacia,
        creciendo hasta el tope, para siempre."""
        s = self.fuente()
        i = s.find('"/api/sucesos"')

        self.assertIn("darse_de_baja", s[i:i + 2600],
                      "cada pestaña cerrada deja un oyente muerto detras")


class EL_CANAL_CUENTA_LO_QUE_HACE(unittest.TestCase):
    """El puente de Telegram publica. Si no, no hay nada que enseñar."""

    def setUp(self):
        sucesos.vaciar()
        self.q = sucesos.suscribirse()

    def tearDown(self):
        sucesos.vaciar()

    def recibidos(self):
        fuera = []
        while not self.q.empty():
            fuera.append(self.q.get_nowait())
        return fuera

    def contestar(self, texto="hola", respuesta="qué tal"):
        import server
        with patch.object(server.agent, "chat",
                          return_value={"success": True, "content": respuesta}):
            return server._contestar_desde_canal(123, texto)

    def test_avisa_de_que_LLEGO_un_mensaje(self):
        self.contestar(texto="dame la lista")
        tipos = [e["tipo"] for e in self.recibidos()]

        self.assertIn("mensaje", tipos)

    def test_con_el_texto_y_de_donde_viene(self):
        self.contestar(texto="dame la lista")
        m = [e for e in self.recibidos() if e["tipo"] == "mensaje"][0]

        self.assertEqual(m["texto"], "dame la lista")
        self.assertEqual(m["de"], "telegram")

    def test_avisa_de_que_esta_PENSANDO(self):
        """Es el estado que Alfa decia no ver. No esta escrito en ningun
        sitio: empieza y termina, asi que o se publica o no existe."""
        self.contestar()
        tipos = [e["tipo"] for e in self.recibidos()]

        self.assertIn("pensando", tipos)

    def test_y_de_lo_que_CONTESTO(self):
        self.contestar(respuesta="pues mira")
        r = [e for e in self.recibidos() if e["tipo"] == "respuesta"][0]

        self.assertEqual(r["texto"], "pues mira")

    def test_en_ORDEN(self):
        """Pintar la respuesta antes que la pregunta seria peor que no
        pintar nada."""
        self.contestar()
        tipos = [e["tipo"] for e in self.recibidos()]

        self.assertLess(tipos.index("mensaje"), tipos.index("pensando"))
        self.assertLess(tipos.index("pensando"), tipos.index("respuesta"))

    def test_UN_COMANDO_no_dice_que_piensa(self):
        """`/estado` se contesta sin modelo, al momento. Enseñar «pensando»
        para algo instantaneo es ruido que enseña a no mirarlo."""
        import server
        with patch("core.canales.comandos.atender", return_value="Modelo: x"):
            server._contestar_desde_canal(123, "/estado")
        tipos = [e["tipo"] for e in self.recibidos()]

        self.assertNotIn("pensando", tipos)
        self.assertIn("respuesta", tipos)

    def test_y_SI_FALLA_tambien_se_dice(self):
        """Un fallo que solo llega al movil deja la aplicacion colgada en
        «pensando» para siempre."""
        import server
        with patch.object(server.agent, "chat", side_effect=TypeError("vaya")):
            with self.assertRaises(TypeError):
                server._contestar_desde_canal(123, "hola")
        tipos = [e["tipo"] for e in self.recibidos()]

        self.assertIn("fallo", tipos)


class LA_PAGINA_ESTA_ENCHUFADA(unittest.TestCase):
    """Van catorce veces la pieza construida y sin conectar."""

    def test_el_html_carga_el_script(self):
        html = (RAIZ / "ui" / "index.html").read_text(encoding="utf-8")

        self.assertIn("js/sucesos.js", html)

    def test_y_el_script_se_engancha_al_stream(self):
        js = (RAIZ / "ui" / "js" / "sucesos.js").read_text(encoding="utf-8")

        self.assertIn("/api/sucesos", js)
        self.assertIn("EventSource", js)

    def test_y_pinta_lo_que_llega(self):
        js = (RAIZ / "ui" / "js" / "sucesos.js").read_text(encoding="utf-8")

        self.assertIn("addMessage", js,
                      "se engancha al stream y no pinta nada: la pagina "
                      "seguiria sin enterarse")


if __name__ == "__main__":
    unittest.main(verbosity=2)

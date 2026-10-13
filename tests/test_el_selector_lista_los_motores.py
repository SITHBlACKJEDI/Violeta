"""Los motores del desplegable salen del servidor, no de un HTML escrito a mano.

EL CASO — 13 de octubre de 2026. Registré el motor de Anthropic, las pruebas
pasaron, el endpoint lo devolvía... y Alfa abrió el selector y sólo vio tres.
Su mensaje: «en el selector no existe la posibilidad, ¿o qué clase de botón
hiciste?, no veo dónde presiono ni dónde configuro la cuenta».

Las opciones estaban **escritas a mano en `ui/index.html`**, dos veces --una
por cada carril, conversar y trabajar-- con tres `<option>` fijos.

LO QUE DUELE: es el mismo fallo que arreglé AYER un piso más abajo. La lista de
modelos de nube estaba a mano en `app.js:78` y envejeció hasta que siete de
doce daban 410. Lo corregí, escribí una prueba para que no volviera... y no
miré el nivel de encima, donde estaba la misma pieza con el mismo vicio. Van
once veces la pieza construida y no enchufada; ésta es de la variante peor: la
pieza enchufada a un sitio que no existe.

LA REGLA, QUE AHORA VALE PARA LOS DOS NIVELES: quién existe lo sabe el
servidor. Ni los modelos ni los motores se escriben en el HTML ni en el JS. Si
mañana el desplegable sale vacío, el fallo está en el servidor y se busca ahí,
no en una lista de hace meses.
"""
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

RAIZ = Path(__file__).parent.parent
HTML = RAIZ / "ui" / "index.html"
APP = RAIZ / "ui" / "js" / "app.js"


class NADA_DE_MOTORES_A_MANO(unittest.TestCase):

    def html(self):
        return HTML.read_text(encoding="utf-8")

    def test_los_desplegables_de_motor_nacen_vacios(self):
        """Igual que los de modelo, que ya nacen vacíos y se rellenan solos."""
        s = self.html()
        for sel in ("backend-select", "agent-backend-select"):
            with self.subTest(sel=sel):
                i = s.find(f'id="{sel}"')
                self.assertGreater(i, 0, f"ya no existe {sel}")
                hasta = s.find("</select>", i)
                self.assertNotIn("<option", s[i:hasta],
                                 f"{sel} trae motores escritos a mano: "
                                 f"uno nuevo no aparecera nunca")

    def test_no_hay_nombres_de_motor_sueltos_en_el_html(self):
        sueltos = re.findall(r'value="(ollama_local|ollama_cloud|llamacpp|anthropic)"',
                             self.html())

        self.assertEqual(sueltos, [],
                         f"vuelve a haber motores a mano en index.html: {sueltos}")


class LA_INTERFAZ_LOS_PIDE(unittest.TestCase):

    def app(self):
        return APP.read_text(encoding="utf-8")

    def test_hay_una_funcion_que_los_pinta(self):
        self.assertIn("pintarMotores", self.app(),
                      "nadie rellena los desplegables de motor")

    def test_y_se_llama_al_arrancar(self):
        """Escrita y sin llamar seria la decima vez. Se vigila a proposito."""
        s = self.app()
        # Aparece la definicion y al menos una llamada mas.
        self.assertGreaterEqual(s.count("pintarMotores"), 2,
                                "pintarMotores esta definida y no la llama nadie")

    def test_los_nombres_bonitos_no_son_la_lista(self):
        """Un mapa de nombres para enseñar esta bien --`ollama_local` es feo--
        pero QUIEN EXISTE lo decide el servidor. El mapa solo traduce lo que
        llega; si llega uno que no esta en el mapa, se enseña su clave y
        aparece igual."""
        s = self.app()
        i = s.find("pintarMotores")
        trozo = s[max(0, i - 900):i + 900]

        self.assertIn("backends", trozo.lower(),
                      "no se lee de /api/backends: la lista sigue siendo nuestra")


class LA_LLAVE_DE_ANTHROPIC_TIENE_DONDE_PONERSE(unittest.TestCase):
    """«¿dónde configuro la cuenta?». Hoy: editando un JSON a mano."""

    def test_hay_un_campo_en_configuracion(self):
        self.assertIn('id="ant-llave"', HTML.read_text(encoding="utf-8"),
                      "la llave solo se puede poner editando data/anthropic.json")

    def test_el_endpoint_existe(self):
        srv = (RAIZ / "server.py").read_text(encoding="utf-8")

        self.assertIn('@app.post("/api/anthropic")', srv)
        self.assertIn('@app.get("/api/anthropic")', srv)

    def test_la_llave_NO_vuelve_por_el_endpoint(self):
        """Misma regla que el token de Telegram: si volviera, acabaria en
        cualquier captura de pantalla de la ventana de Config."""
        srv = (RAIZ / "server.py").read_text(encoding="utf-8")
        i = srv.find('@app.get("/api/anthropic")')
        trozo = srv[i:i + 700]

        self.assertIn("hay_llave", trozo)
        self.assertNotIn('"llave":', trozo.replace('"llave": ""', ""))


if __name__ == "__main__":
    unittest.main(verbosity=2)

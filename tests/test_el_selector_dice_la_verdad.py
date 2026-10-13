"""El selector no se inventa modelos ni esconde cuándo sale de la máquina.

Se lee el fuente porque es JavaScript y aquí no hay runtime de navegador. Es el
mismo criterio que `test_reposo.py` usa con los endpoints: lo que se vigila no
es el pixel, es que nadie vuelva a meter la pieza que ya falló.

DOS COSAS, LAS DOS DEL 12 DE OCTUBRE DE 2026.

**Una lista escrita a mano que envejeció.** En `app.js` había doce nombres de
modelos de nube como valor inicial de `BACKEND_MODELS`, y `fetchBackendModels()`
sólo los pisa `if (models.length > 0)`. Como el backend devolvía `[]` --iba a
api.ollama.com sin llave-- la lista escrita a mano no se pisaba NUNCA. Para
octubre, **siete de esos doce modelos ya no existían**: elegir uno era elegir
un 410. Contra su Ollama de verdad hay 30 modelos de nube, no 12.

**Y la interfaz borraba la señal.** `pintarModelos` hacía
`.split(':')[0].replace(/-cloud$/, '')`, o sea quitaba justo el sufijo que
distingue un modelo que corre fuera. Alfa veía «glm-5.2» y «ornith-1.5»
pintados igual, sin forma de saber cuál manda sus datos a los servidores de
Ollama. Es lo que mantuvo escondido una semana el fallo del par imposible: la
barra enseñaba el modelo y callaba el resto.
"""
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

APP = Path(__file__).parent.parent / "ui" / "js" / "app.js"


class NadaDeListasEscritasAMano(unittest.TestCase):

    def fuente(self):
        return APP.read_text(encoding="utf-8")

    def test_no_hay_nombres_de_modelos_de_nube_en_el_codigo(self):
        """Los modelos los sabe Ollama. Cualquier nombre escrito aquí es una
        foto de un día que envejece sin que nadie se entere."""
        sueltos = re.findall(r"'[\w.\-]+(?::cloud|-cloud)'", self.fuente())

        self.assertEqual(sueltos, [],
                         f"vuelve a haber modelos a mano en app.js: {sueltos}")

    def test_la_lista_de_nube_empieza_vacia(self):
        s = self.fuente()
        i = s.find("BACKEND_MODELS")
        bloque = s[i:i + 400]

        self.assertRegex(bloque, r"ollama_cloud:\s*\[\s*\]",
                         "ollama_cloud tiene que arrancar vacía y llenarse de Ollama")


class SE_VE_CUANDO_SALE_DE_LA_MAQUINA(unittest.TestCase):

    def pintar(self):
        s = APP.read_text(encoding="utf-8")
        i = s.find("function pintarModelos")
        self.assertGreater(i, 0, "ha cambiado de nombre `pintarModelos`")
        return s[i:i + 1600]

    def test_el_desplegable_marca_los_de_nube(self):
        self.assertIn("nube", self.pintar(),
                      "un modelo de nube pintado igual que uno local no dice "
                      "que los datos salen de la máquina")

    def test_y_tambien_los_de_anthropic(self):
        """Un `claude-opus-5-5` no acaba en `:cloud`, así que la regla del
        sufijo lo deja sin marcar — y es el que MÁS hay que marcar: sale de la
        máquina y además se paga por token."""
        self.assertIn("claude", self.pintar().lower(),
                      "los modelos de Anthropic salen sin marcar: parecen locales")

    def test_y_NO_borra_el_sufijo_sin_decir_nada(self):
        """`.replace(/-cloud$/, '')` a secas es lo que escondía la señal."""
        f = self.pintar()
        if "-cloud$" in f:
            self.assertIn("nube", f,
                          "sigue quitando el sufijo sin poner nada en su lugar")


if __name__ == "__main__":
    unittest.main(verbosity=2)

"""El examen de interfaz entra en la suite, y antes se le quitan los ojos malos.

EL 3 DE DICIEMBRE DE 2026 `examen_interfaz.py` sacaba 37 problemas. Al mirarlos
uno a uno, **treinta y cinco eran del examen, no de la interfaz**: botones
perfectamente cableados que el examen no sabia ver.

Su propio docstring ya avisaba de esto, de una vez anterior: con `pieles.js`
usando un ayudante `const G = id => document.getElementById(id)`, el examen
marco TRECE botones vivos como muertos. Y lo dice con todas las letras: *un
examen con puntos ciegos avisa en rojo de lo que funciona, y eso es peor que no
medir*. Volvio a pasar, con otras cuatro formas de cablear:

  1. El ayudante se llama `$`. El examen buscaba su nombre con `\\w+`, y el
     dolar no es `\\w`. `dimensionv.js`, `telegram.js` y `cerebro_vista.js`
     enteros, invisibles.
  2. El id vive en una lista o en un mapa y se pasa despues:
     `['lab-cerrar', 'dv-cerrar'].forEach(id => ...)`, `CAMPOS = {presupuesto:
     'cfg-presupuesto'}`. El examen solo veia `getElementById("literal")`.
  3. El id nace dentro de un `innerHTML`: `'<input id="ctx-n" ...>'`. No esta
     en `index.html` porque no tiene que estar, y el examen lo llamaba fantasma.
  4. El boton se cablea por CLASE y no por id: `querySelectorAll('.btn-vista')`.

Y habia entradas podridas: siete ids que el examen esperaba encontrar y que no
existen en ningun sitio desde que la memoria se mudo del panel derecho.

LOS DOS QUE SI ERAN DE VERDAD, y son los que justifican todo lo demas:
`contexto.js` escuchaba el `change` de `chat-model` y `agent-model`, que no
existen --se llaman `model-select` y `agent-model-select`--. Con el `?.` delante
fallaba EN SILENCIO: al cambiar de modelo, la ficha de contexto seguia
ensenando los numeros del modelo anterior, que es un dato falso con cara de
dato bueno. Treinta y cinco falsos positivos tapaban estos dos. Eso es lo que
cuesta un examen que cria lobos.

POR ESO ESTO ESTA EN LA SUITE. El examen vivia aparte y se corria a mano, asi
que podia pudrirse en silencio entre una vez y la siguiente. Ahora no.
"""
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "tests"))

import examen_interfaz as examen  # noqa: E402


class LA_INTERFAZ_NO_TIENE_CABLES_SUELTOS(unittest.TestCase):

    def test_ningun_boton_muerto_ni_ninguna_referencia_fantasma(self):
        """El examen entero, dentro de la suite."""
        problemas = examen.problemas()

        self.assertEqual(problemas, [], "\n  " + "\n  ".join(problemas))


class EL_EXAMEN_VE_LAS_CUATRO_FORMAS_DE_CABLEAR(unittest.TestCase):
    """Cada una dejo ciego al examen una vez. Aqui se queda escrito."""

    def test_sigue_un_ayudante_que_se_llama_dolar(self):
        ids = examen.ids_en("""
            const $ = (id) => document.getElementById(id);
            $('tg-token').value = '';
        """)

        self.assertIn("tg-token", ids)

    def test_y_uno_que_se_llama_con_letras(self):
        """El de `pieles.js`, que ya costo trece botones una vez."""
        ids = examen.ids_en("""
            const G = id => document.getElementById(id);
            G('btn-pieles').onclick = abrir;
        """)

        self.assertIn("btn-pieles", ids)

    def test_ve_un_id_que_viaja_dentro_de_una_lista(self):
        """Esta y la siguiente preguntan por la puerta AMPLIA, y no por gusto.

        El primer intento metio la regla ancha --cualquier cadena con pinta de
        id cuenta-- dentro de `ids_en`, que es la que contesta *que ids busca
        el JS*. Los 37 problemas pasaron a 324: cada nombre de clase CSS que
        el JS escribe (`tb-anillos`, `ctx-panel`) se convirtio en un fantasma.

        Son dos preguntas y no admiten la misma precision. Para «¿que busca el
        JS?» hay que ser exacto, porque lo que sobre manda a perseguir humo.
        Para «¿este boton esta muerto?» basta con ser amplio: si el id no sale
        en ninguna cadena de ningun JavaScript, esta muerto seguro.
        """
        ids = examen.mencionados_en("""
            ['biblio-cerrar', 'lab-cerrar'].forEach(function (id) {
                const b = document.getElementById(id);
            });
        """)

        self.assertIn("lab-cerrar", ids)

    def test_y_uno_que_viaja_dentro_de_un_mapa(self):
        ids = examen.mencionados_en("""
            const CAMPOS = { presupuesto: 'cfg-presupuesto' };
        """)

        self.assertIn("cfg-presupuesto", ids)

    def test_no_llama_fantasma_a_lo_que_el_JS_fabrica(self):
        """Nace dentro de un innerHTML. No esta en index.html porque no tiene
        que estar."""
        creados = examen.ids_creados_en("""
            caja.innerHTML = '<input id="ctx-n" type="number">';
        """)

        self.assertIn("ctx-n", creados)

    def test_y_tampoco_a_lo_que_se_fabrica_con_punto_id(self):
        creados = examen.ids_creados_en("const d = document.createElement('div');"
                                        " d.id = 'typing';")

        self.assertIn("typing", creados)

    def test_un_boton_cableado_por_CLASE_no_esta_muerto(self):
        """`btn-vista-chat` no sale en ningun JS: se cablea con
        `querySelectorAll('.btn-vista')`."""
        clases, _ = examen.enganches_en(
            "document.querySelectorAll('.btn-vista').forEach(cablear);")

        self.assertIn("btn-vista", clases)

    def test_y_uno_cableado_por_atributo_tampoco(self):
        _, atributos = examen.enganches_en(
            "document.querySelectorAll('[data-session-id]').forEach(cablear);")

        self.assertIn("data-session-id", atributos)


class Y_LOS_DOS_QUE_ERAN_DE_VERDAD(unittest.TestCase):
    """Al cambiar de modelo, la ficha de contexto se quedaba con los numeros
    del anterior. El `?.` se lo tragaba sin decir nada."""

    def js(self):
        return (RAIZ / "ui" / "js" / "contexto.js").read_text(encoding="utf-8")

    def test_escucha_los_selectores_que_EXISTEN(self):
        html = (RAIZ / "ui" / "index.html").read_text(encoding="utf-8")
        js = self.js()

        self.assertTrue('id="model-select"' in html)
        self.assertTrue('id="agent-model-select"' in html)
        self.assertTrue("'model-select'" in js,
                        "contexto.js no escucha el selector de modelo del chat")
        self.assertTrue("'agent-model-select'" in js,
                        "contexto.js no escucha el selector de modelo del agente")

    def test_y_ya_no_escucha_a_los_que_no_existen(self):
        """`assertNotIn` aqui vuelca los TRECE MIL caracteres de contexto.js
        para decir que sobra una palabra. Es la segunda vez esta semana."""
        js = self.js()

        self.assertTrue("getElementById('chat-model')" not in js,
                        "contexto.js sigue escuchando 'chat-model', que no existe")
        self.assertTrue("getElementById('agent-model')" not in js,
                        "contexto.js sigue escuchando 'agent-model', que no existe")


if __name__ == "__main__":
    unittest.main(verbosity=2)

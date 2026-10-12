"""Dormida y trabajando por la nube no es «dormida»: es otro estado.

LO QUE VIO ALFA — 12 de octubre de 2026. Estaba en modo agente, con
`gpt-oss:120b-cloud`, creando carpetas y escribiendo ficheros. Funcionando. Y
el panel decía:

    VIOLETA
    ● DORMIDA                      <- en gris
    No cargará ningún modelo · 5,8 GB libres de 31,9
    [ DESPERTAR ]

Sus palabras: «aparece en gris como cuando está dormida, pero ahí está
trabajando». Y su diagnóstico, que era el correcto: la aplicación la da por
dormida porque no está usando modelo local.

LAS DOS FRASES ERAN VERDAD Y JUNTAS MENTÍAN. El interruptor está puesto, sí, y
no va a cargar ningún modelo local, también. Pero el panel sirve para
contestar «¿puedo escribirle ahora?», y a esa pregunta le estaba diciendo que
no cuando la respuesta era que sí.

Es el mismo fallo de alcance que ya corregimos dos veces --el backend el 26 de
septiembre, las cuatro puertas del servidor el 12 de octubre-- asomando por
tercera vez, ahora en la pantalla: `dormida` es el interruptor, y lo que hay
que enseñar es **qué puede hacer**.

TRES ESTADOS, NO DOS:

    despierta            -> LISTA
    dormida + nube       -> NUBE     puede trabajar, y no gasta esta máquina
    dormida + solo local -> DORMIDA  no va a contestar hasta que la despierten
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from core import reposo


class ElEstadoDICE_SI_PUEDE_TRABAJAR(unittest.TestCase):

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="violeta_nube_")
        self._antes = os.environ.get("VIOLETA_DATA_DIR")
        os.environ["VIOLETA_DATA_DIR"] = self.dir

    def tearDown(self):
        if self._antes is None:
            os.environ.pop("VIOLETA_DATA_DIR", None)
        else:
            os.environ["VIOLETA_DATA_DIR"] = self._antes

    def mirar(self, durmiendo, chat, agente):
        """`estado()` con un interruptor de verdad en disco.

        Parchear `dormida()` no sirve: `estado()` lee el fichero por su cuenta.
        Se escribe el fichero, que ademas es lo que hace el boton.
        """
        (Path(self.dir) / "reposo.json").write_text(
            json.dumps({"dormida": durmiendo}), encoding="utf-8")
        par = {"chat_model": chat, "agent_model": agente}
        with patch.object(reposo, "cargados", return_value=[]), \
             patch.object(reposo, "memoria", return_value={"libre_gb": 5.8,
                                                           "total_gb": 31.9}), \
             patch("core.cerebro.seleccion_activa", return_value=par):
            return reposo.estado()

    def test_dormida_con_el_chat_en_la_nube_PUEDE_trabajar(self):
        e = self.mirar(True, "gpt-oss:120b-cloud", "ornith-1.5-35b")

        self.assertTrue(e["dormida"], "el interruptor sigue puesto, eso no cambia")
        self.assertTrue(e["nube"], "puede contestar: el panel no puede decir que no")

    def test_y_con_el_AGENTE_en_la_nube_tambien(self):
        """El caso exacto de Alfa: estaba en modo agente, no en el chat."""
        e = self.mirar(True, "ornith-1.5-35b", "gpt-oss:120b-cloud")

        self.assertTrue(e["nube"])

    def test_dormida_y_todo_local_es_DORMIDA_de_verdad(self):
        e = self.mirar(True, "ornith-1.5-35b", "qwen3.6-35b-a3b")

        self.assertTrue(e["dormida"])
        self.assertFalse(e["nube"], "no puede trabajar: no la pintes como si pudiera")

    def test_despierta_no_es_un_estado_de_nube(self):
        """Despierta ya se pinta bien. `nube` es para el caso que mentía."""
        e = self.mirar(False, "gpt-oss:120b-cloud", "ornith-1.5-35b")

        self.assertFalse(e["dormida"])
        self.assertFalse(e["nube"])

    def test_si_no_se_puede_saber_que_modelo_es_NO_se_promete_nada(self):
        """Mismo lado seguro que `frena()`: ante la duda, dormida. Prometer que
        puede contestar y que no conteste es peor que decir que duerme."""
        with patch.object(reposo, "dormida", return_value=True), \
             patch.object(reposo, "cargados", return_value=[]), \
             patch.object(reposo, "memoria", return_value={"libre_gb": 1,
                                                           "total_gb": 2}), \
             patch("core.cerebro.seleccion_activa", side_effect=RuntimeError("boom")):
            self.assertFalse(reposo.estado()["nube"])


class LaPantallaLO_PINTA(unittest.TestCase):
    """Que el estado nuevo llegue a la pantalla, no se quede en el JSON.

    Se mira el fuente por lo mismo que las otras guardias de interfaz: lo que
    falla aquí una y otra vez no es escribir la pieza, es enchufarla. El CSS de
    las franjas se verificó inyectando clases a mano, que demuestra que el CSS
    funciona y no que la aplicación lo use.
    """

    def js(self, nombre):
        return (Path(__file__).parent.parent / "ui" / "js" / nombre).read_text(encoding="utf-8")

    def test_la_insignia_dice_NUBE(self):
        self.assertIn("NUBE", self.js("app.js"),
                      "el panel sigue diciendo DORMIDA mientras trabaja")

    def test_el_avatar_tiene_su_estado_de_nube(self):
        self.assertIn("nube:", self.js("avatar.js"),
                      "el avatar no sabe pintar el estado de nube")

    def test_y_NO_se_queda_en_gris(self):
        """`.app.dormida .avatar-container` lo pone en escala de grises. Si la
        clase sigue puesta trabajando por la nube, el gris sigue ahí y da igual
        lo que diga el texto: Alfa mira el color."""
        css = (Path(__file__).parent.parent / "ui" / "css" / "style.css").read_text(encoding="utf-8")

        self.assertIn("nube", css,
                      "nada en el CSS distingue la nube del gris de dormida")


if __name__ == "__main__":
    unittest.main(verbosity=2)

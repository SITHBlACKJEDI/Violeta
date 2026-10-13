"""Que el motor de Anthropic esté enchufado, y que no se lleve nada por delante.

Son dos cosas distintas y las dos han fallado antes en este proyecto: escribir
la pieza (van once veces que se queda sin conectar) y conectarla sin romper lo
de al lado.

EL AGUJERO QUE ABRE ESTE MOTOR, si nadie lo mira
------------------------------------------------
Todo lo que montamos entre el 26 de septiembre y el 12 de octubre para que la
nube funcionara bien --que el reposo no la frene, que el panel diga NUBE en vez
de DORMIDA, que no se mude a llama.cpp por falta de RAM-- cuelga de una sola
función: `es_de_nube(modelo)`, que mira si el nombre acaba en `:cloud`.

**`claude-opus-5-5` no acaba en `:cloud`.** Así que, tal cual, añadir este
motor habría hecho que:

  * dormida frenara a Opus, cuando no gasta ni un byte de su máquina
  * el panel lo pintara DORMIDA en gris mientras estuviera contestando
  * `_mudar_si_no_caben` se lo cambiara por Ornith a espaldas de Alfa

Los tres son fallos que acabamos de arreglar esta semana, reapareciendo por la
puerta de atrás. Un `claude-*` es remoto siempre: no existe una versión que
corra en su disco.

LO QUE NO PUEDE PASAR
---------------------
Que Anthropic se cuele en el arranque por defecto o en el respaldo del chat.
Alfa lo pidió expreso --«el predeterminado al iniciar Violeta deja que siga
siendo tal cual lo estamos usando»-- y además un fallo de llama.cpp que
saltara solo a un modelo de pago le cobraría sin avisar.
"""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from backends.ollama_backend import es_de_nube
from core import reposo


class UN_CLAUDE_ES_NUBE(unittest.TestCase):
    """La pieza de la que cuelga todo lo demás."""

    def test_los_modelos_de_anthropic_cuentan_como_nube(self):
        for m in ("claude-opus-5-5", "claude-sonnet-5-5", "claude-haiku-5-5"):
            with self.subTest(m=m):
                self.assertTrue(es_de_nube(m))

    def test_y_lo_local_sigue_siendo_local(self):
        for m in ("ornith-1.5:35b", "qwen3.6-35b-a3b", "qwen3.5:9b"):
            with self.subTest(m=m):
                self.assertFalse(es_de_nube(m))

    def test_un_nombre_que_solo_MENCIONA_claude_no_cuela(self):
        """Si colara, el reposo se saltaría solo con un modelo local y Alfa se
        quedaría sin RAM sin entender por qué. Igual que con `cloudy-llama`."""
        self.assertFalse(es_de_nube("mi-claude-casero:7b"))
        self.assertFalse(es_de_nube("llama-claude:13b"))


class LO_QUE_HEREDA_GRATIS(unittest.TestCase):
    """Las tres cosas que cuelgan de lo de arriba, comprobadas de verdad."""

    def test_dormida_NO_frena_a_un_claude(self):
        with patch.object(reposo, "dormida", return_value=True):
            self.assertFalse(reposo.frena("claude-opus-5-5"))

    def test_pero_SIGUE_frenando_lo_local(self):
        with patch.object(reposo, "dormida", return_value=True):
            self.assertTrue(reposo.frena("ornith-1.5:35b"))

    def test_no_se_muda_a_llamacpp_por_falta_de_RAM(self):
        """Un modelo que corre en los servidores de Anthropic no compite por
        esta memoria. Mudarlo le cambiaría el modelo por detrás."""
        from core import cerebro
        par = {"chat_backend": "anthropic", "chat_model": "claude-opus-5-5",
               "agent_backend": "llamacpp", "agent_model": "ornith-1.5-35b"}
        with patch.object(cerebro, "diagnostico",
                          return_value={"caben": False, "motivo": "no caben"}):
            r = cerebro._mudar_si_no_caben(par)

        self.assertEqual(r["chat_model"], "claude-opus-5-5")


class ESTA_REGISTRADO(unittest.TestCase):
    """Que el selector pueda ofrecerlo. La pieza construida y no enchufada."""

    def fuente(self):
        return (Path(__file__).parent.parent / "server.py").read_text(encoding="utf-8")

    def test_el_router_lo_conoce(self):
        s = self.fuente()
        i = s.find('router.register("ollama_local"')

        self.assertGreater(i, 0, "ha cambiado el registro de motores")
        self.assertIn('register("anthropic"', s[i - 500:i + 800],
                      "el motor existe y el selector no puede ofrecerlo")

    def test_la_interfaz_tiene_su_hueco(self):
        js = (Path(__file__).parent.parent / "ui" / "js" / "app.js").read_text(
            encoding="utf-8")
        i = js.find("BACKEND_MODELS = {")

        self.assertGreater(i, 0)
        self.assertIn("anthropic:", js[i:i + 300],
                      "sin su hueco, el desplegable sale vacio al elegirlo")


class NO_SE_COLA_EN_EL_ARRANQUE(unittest.TestCase):
    """Lo que Alfa puso por encima de todo lo demás."""

    def test_no_esta_en_el_respaldo_del_chat(self):
        srv = (Path(__file__).parent.parent / "server.py").read_text(encoding="utf-8")
        i = srv.find("fallback_order = [")

        self.assertGreater(i, 0)
        self.assertNotIn("anthropic", srv[i:i + 200].lower(),
                         "un fallo local saltaria a un modelo de pago sin avisar")

    def test_el_arranque_sin_nada_guardado_sigue_siendo_local(self):
        s = (Path(__file__).parent.parent / "core" / "cerebro.py").read_text(
            encoding="utf-8")
        i = s.find("SIN NADA GUARDADO")

        self.assertGreater(i, 0)
        self.assertNotIn("anthropic", s[i:i + 2000].lower())

    def test_y_va_EL_ULTIMO_al_buscar_quien_sirve_un_modelo(self):
        """`_arreglar_chat` busca quién sirve un modelo huérfano. Lo local
        primero: si algo puede resolverse sin pagar, se resuelve sin pagar."""
        from core.cerebro import _MOTORES

        self.assertIn("anthropic", _MOTORES)
        self.assertEqual(_MOTORES[-1], "anthropic")


if __name__ == "__main__":
    unittest.main(verbosity=2)

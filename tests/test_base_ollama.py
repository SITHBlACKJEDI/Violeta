# -*- coding: utf-8 -*-
"""`OLLAMA_HOST` no trae esquema, y eso rompía tres cosas en silencio.

En la máquina de Alfa la variable vale **`0.0.0.0:11434`**. Es lo normal: esa
variable la lee Ollama para saber DÓNDE ESCUCHAR, no para que un cliente la
use tal cual. Dos módulos la usaban tal cual:

    os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")

`requests` levantaba `InvalidSchema`, el `except` se lo tragaba, y quedaba así:

  · `reposo.cargados()` devolvía **siempre** `[]` — Violeta creía que nunca
    había ningún modelo cargado
  · `reposo._soltar()` devolvía **siempre** `False` — no podía descargar un
    modelo de Ollama ni queriendo
  · y el tema `modelos` no podía listar nada de Ollama

De ahí colgaban dos cosas que parecían funcionar: el botón **LIBERAR RAM**, que
no soltaba nada de Ollama, y el `_recolocar()` de `core/sitio.py` —la pieza que
hace real el ×2,3 de velocidad medido ese mismo día—. El ×2,3 se midió a mano
con la URL buena; dentro de la aplicación no hacía nada.

Ningún error, ningún aviso. Es el tipo de fallo que esta semana hemos
encontrado seis veces: **la pieza está, y no está conectada**.
"""
import os
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

from core.red import base_ollama  # noqa: E402


class LaUrlDeOllamaSaleBienSalgaComoSalgaLaVariable(unittest.TestCase):

    def setUp(self):
        self._antes = os.environ.get("OLLAMA_HOST")
        self.addCleanup(self._restaurar)

    def _restaurar(self):
        if self._antes is None:
            os.environ.pop("OLLAMA_HOST", None)
        else:
            os.environ["OLLAMA_HOST"] = self._antes

    def _con(self, valor):
        if valor is None:
            os.environ.pop("OLLAMA_HOST", None)
        else:
            os.environ["OLLAMA_HOST"] = valor
        return base_ollama()

    def test_el_caso_REAL_de_la_maquina_de_alfa(self):
        self.assertEqual(self._con("0.0.0.0:11434"), "http://127.0.0.1:11434")

    def test_sin_esquema_se_le_pone_http(self):
        self.assertEqual(self._con("localhost:11434"), "http://localhost:11434")

    def test_0000_se_cambia_por_127001_tambien_CON_esquema(self):
        # 0.0.0.0 es una dirección para ESCUCHAR en todas las interfaces, no
        # para llamar. Escribirla en una petición es pedir un fallo distinto
        # en cada sistema operativo.
        self.assertEqual(self._con("http://0.0.0.0:11434/"),
                         "http://127.0.0.1:11434")

    def test_una_url_ya_buena_se_deja_en_paz(self):
        self.assertEqual(self._con("http://127.0.0.1:11434"),
                         "http://127.0.0.1:11434")

    def test_otra_maquina_de_la_red_se_respeta(self):
        self.assertEqual(self._con("192.168.1.5:11434"),
                         "http://192.168.1.5:11434")

    def test_sin_variable_el_valor_de_siempre(self):
        self.assertEqual(self._con(None), "http://127.0.0.1:11434")

    def test_vacia_o_con_espacios_tampoco_rompe(self):
        self.assertEqual(self._con("   "), "http://127.0.0.1:11434")


class NadieVuelveAArmarLaUrlPorSuCuenta(unittest.TestCase):
    """La regla que impide que esto vuelva."""

    def test_ningun_modulo_lee_OLLAMA_HOST_a_pelo(self):
        import re
        malos = []
        for py in (RAIZ / "core").glob("*.py"):
            if py.name == "red.py":
                continue
            t = py.read_text(encoding="utf-8", errors="replace")
            if re.search(r'environ\.get\(\s*["\']OLLAMA_HOST', t):
                malos.append(py.name)
        self.assertFalse(
            malos,
            f"{malos} arma la URL por su cuenta y volverá a fallar con una "
            f"variable sin esquema. Se usa core.red.base_ollama().")

    def test_reposo_apunta_a_una_url_con_esquema(self):
        from core import reposo
        self.assertTrue(reposo.OLLAMA.startswith("http"),
                        f"reposo.OLLAMA = {reposo.OLLAMA!r}")


if __name__ == "__main__":
    unittest.main()

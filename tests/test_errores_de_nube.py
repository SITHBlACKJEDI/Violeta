"""Los tres fallos de la nube, dichos en castellano y con la salida.

EL CASO — 11 de octubre de 2026. Revisando por que no le contestaba el chat,
los tres aparecieron de verdad, medidos contra su Ollama:

    glm-5.2:cloud            402 Client Error: Payment Required
    minimax-m3:cloud         402 Client Error: Payment Required
    deepseek-v4-flash:cloud  410 Client Error: Gone
    qwen3.5:397b-cloud       410 Client Error: Gone
    kimi-k2.5:cloud          410 Client Error: Gone
    (y por api.ollama.com)   401 Client Error: Unauthorized

Tres cosas distintas que al usuario le llegaban iguales: un volcado en ingles
con una URL interna dentro. Ninguna le dice que hacer, y las tres tienen una
salida concreta y distinta:

  401 -> ese camino necesita una llave de API que no tenemos; los `:cloud`
         funcionan por el Ollama de casa, que es proxy y no pide llave
  402 -> la cuenta de Ollama Cloud se quedo sin creditos: se cambia de cuenta
         en la aplicacion de Ollama
  410 -> ese modelo ya no existe; Ollama lo retiro

`explicar_fallo()` ya traducia tiempo de espera, conexion y 404 desde el 2 de
septiembre. Esto es la misma regla aplicada a lo que falta.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from backends.ollama_backend import explicar_fallo


def fallo(codigo, url="http://127.0.0.1:11434/api/generate"):
    """Lo que levanta `requests` con `raise_for_status()`, tal cual."""
    import requests
    textos = {401: "Unauthorized", 402: "Payment Required", 410: "Gone",
              404: "Not Found"}
    return requests.exceptions.HTTPError(
        f"{codigo} Client Error: {textos[codigo]} for url: {url}")


class NadaDeVolcadosEnIngles(unittest.TestCase):

    def dicho(self, codigo, **kw):
        return explicar_fallo(fallo(codigo, **kw), "glm-5.2:cloud")

    def test_el_402_dice_que_se_acabaron_los_creditos(self):
        d = self.dicho(402)

        self.assertIn("crédito", d.lower())
        self.assertNotIn("Payment Required", d)

    def test_y_dice_DONDE_se_arregla(self):
        """Un «no puedo» sin decir que hacer deja a Alfa atascado: misma regla
        que el aviso del reposo, que lleva el boton dentro."""
        self.assertIn("ollama", self.dicho(402).lower())

    def test_el_410_dice_que_el_modelo_ya_no_existe(self):
        d = self.dicho(410)

        self.assertIn("ya no", d.lower())
        self.assertIn("glm-5.2:cloud", d, "sin nombrar el modelo no sirve")
        self.assertNotIn("Gone", d)

    def test_el_401_explica_que_ese_camino_pide_llave(self):
        d = self.dicho(401, url="https://api.ollama.com/api/generate")

        self.assertIn("llave", d.lower())
        self.assertNotIn("Unauthorized", d)

    def test_ninguno_enseña_la_url_por_dentro(self):
        """Una URL interna en mitad de una conversacion es una fuga de
        implementacion, igual que el diccionario crudo del diario."""
        for c in (401, 402, 410):
            self.assertNotIn("http", self.dicho(c),
                             f"el {c} sigue enseñando la URL")


class LoQueYaFuncionabaSigueIgual(unittest.TestCase):

    def test_el_404_no_se_ha_movido(self):
        d = explicar_fallo(fallo(404), "fantasma:7b")

        self.assertIn("fantasma:7b", d)
        self.assertIn("ollama list", d)

    def test_un_fallo_que_no_conocemos_se_enseña_entero(self):
        """Tragarse lo que no se entiende es peor que enseñarlo feo: si sale
        algo nuevo, tiene que poder leerse para arreglarlo."""
        d = explicar_fallo(ValueError("algo rarisimo"), "x")

        self.assertIn("algo rarisimo", d)


if __name__ == "__main__":
    unittest.main(verbosity=2)

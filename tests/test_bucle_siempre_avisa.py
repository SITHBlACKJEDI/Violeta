"""El bucle siempre dice cómo terminó, y le cabe un archivo de verdad.

Los dos fallos que mataron el juego de serpiente que Alfa pidió el 2026-09-02:

  1. Tres salidas del bucle devolvían un dict sin `steps_executed` ni
     `model_used` y sin emitir ningún evento. El terminal mostró
     `🏁 Terminado · undefined pasos · undefined` y el fallo se quedó sin
     explicar. Un bucle que muere en silencio es peor que uno que falla:
     no se puede arreglar lo que no deja rastro.

  2. `TECHO_TOKENS = 1536` —un freno pensado para el chat— aplicaba al
     agente. Cuando el modelo escribe un archivo, el contenido entero viaja
     dentro de `args.content` del JSON. Un Snake son ~5.000 tokens: el JSON
     se cortaba, el parser fallaba, y la carpeta quedaba vacía.

Se prueba sobre el código y sobre las opciones que se le mandan al modelo,
no lanzando el bucle entero: eso necesita a Ollama y mediría si hoy está
arrancado, que es otra cosa.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

RAIZ = Path(__file__).parent.parent


class TestTechoPorModo(unittest.TestCase):

    def test_el_agente_tiene_mas_aire_que_el_chat(self):
        """Comparado con lo que importa, no con un múltiplo.

        Este test decía `TECHO_AGENTE > TECHO_TOKENS * 4`, y el ×4 era un
        apaño para decir "mucho más". Cuando el techo del chat subió a 4096
        —porque incluye el razonamiento del modelo— el test fallaba sin que
        nada estuviera mal. Lo que de verdad hay que exigir es que al agente
        le quepa un archivo, y eso se mide en tokens de archivo, no en
        proporciones.
        """
        from backends.ollama_backend import TECHO_TOKENS, TECHO_AGENTE
        self.assertGreater(TECHO_AGENTE, TECHO_TOKENS,
                           "el agente escribe archivos: necesita más que el chat")

    def test_opciones_del_chat(self):
        from backends.ollama_backend import opciones, TECHO_TOKENS
        self.assertEqual(opciones(0.7)["num_predict"], TECHO_TOKENS)

    def test_opciones_del_agente(self):
        from backends.ollama_backend import opciones, TECHO_AGENTE
        self.assertEqual(opciones(0.4, agente=True)["num_predict"], TECHO_AGENTE)

    def test_el_cuerpo_de_una_peticion_de_agente_lleva_el_techo_alto(self):
        from backends.ollama_backend import _cuerpo, TECHO_AGENTE
        c = _cuerpo("m", "p", "s", 0.4, stream=False, agente=True)
        self.assertEqual(c["options"]["num_predict"], TECHO_AGENTE)

    def test_llamacpp_tambien_tiene_aire(self):
        fuente = (RAIZ / "backends" / "llamacpp_backend.py").read_text(encoding="utf-8")
        self.assertIn('"n_predict": 8192', fuente,
                      "llama.cpp seguía en 2048: tampoco le cabía un archivo")

    def test_un_snake_cabe_en_el_techo_del_agente(self):
        """La medida que importa: ~5.000 tokens de código."""
        from backends.ollama_backend import TECHO_AGENTE
        tokens_de_un_snake = 5000
        self.assertGreater(TECHO_AGENTE, tokens_de_un_snake * 1.2,
                           "sin margen, el JSON se corta a mitad del content")


class TestSiempreAvisa(unittest.TestCase):

    def fuente(self):
        return (RAIZ / "core" / "agent_mode.py").read_text(encoding="utf-8")

    def test_existe_una_salida_unica(self):
        self.assertIn("def terminar(status: str", self.fuente())

    def test_ninguna_salida_de_error_devuelve_un_dict_a_mano(self):
        """Lo que se arregló: dos returns idénticos sin campos ni evento."""
        s = self.fuente()
        self.assertNotIn('"error": f"Modelo fallo en paso', s)
        self.assertNotIn('"status": "parse_failed",\n', s)

    def test_terminar_emite_algo_siempre(self):
        s = self.fuente()
        i = s.find("def terminar(status: str")
        cuerpo = s[i:i + 1400]
        self.assertIn('emitir("error"', cuerpo)
        self.assertIn('emitir("fin"', cuerpo)

    def test_terminar_rellena_los_campos_que_pinta_la_interfaz(self):
        s = self.fuente()
        i = s.find("def terminar(status: str")
        cuerpo = s[i:i + 1400]
        for campo in ("steps_executed", "model_used", "backend_used", "history"):
            self.assertIn(campo, cuerpo, f"sin {campo} la interfaz pinta undefined")


class TestLaInterfazNoDiceUndefined(unittest.TestCase):

    def fuente(self):
        return (RAIZ / "ui" / "js" / "app.js").read_text(encoding="utf-8")

    def test_los_campos_tienen_respaldo(self):
        s = self.fuente()
        self.assertIn("data.steps_executed ?? 0", s, "steps_executed sin respaldo")
        self.assertIn("data.model_used || 'modelo desconocido'", s,
                      "model_used sin respaldo")

    def test_ya_no_se_interpolan_los_campos_crudos(self):
        """La línea que producía el `undefined` literal."""
        self.assertNotIn("${data.steps_executed} pasos ·", self.fuente())

    def test_el_status_error_se_pinta_como_error(self):
        """Antes caía en la rama de 'Terminado' y parecía que había ido bien."""
        self.assertIn("data.status === 'error'", self.fuente())


if __name__ == "__main__":
    unittest.main(verbosity=2)

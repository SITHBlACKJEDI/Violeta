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

    def test_el_cuerpo_lleva_LA_VENTANA_Y_UN_TECHO_QUE_CABE_EN_ELLA(self):
        """El techo no puede ser mayor que la habitacion.

        Este test pedia `num_predict == TECHO_AGENTE` a secas, y era una
        aritmetica imposible: sin `num_ctx`, Ollama servia 4.096 tokens de
        ventana y aqui se le pedian 8.192 de salida. El modelo no puede
        escribir mas de lo que le cabe; el numero grande era decorativo.

        Ahora se manda la ventana Y un techo recortado a lo que quepa dentro.
        """
        from backends.ollama_backend import _cuerpo, TECHO_AGENTE
        o = _cuerpo("m", "p", "s", 0.4, stream=False, agente=True)["options"]
        self.assertIn("num_ctx", o, "sin num_ctx, Ollama sirve 4.096 y trunca")
        self.assertLessEqual(o["num_predict"], o["num_ctx"],
                             "pedir mas salida que ventana es imposible")
        self.assertLessEqual(o["num_predict"], TECHO_AGENTE)
        self.assertGreater(o["num_predict"], 1536)

    def test_la_ventana_por_defecto_le_cabe_al_system_del_agente(self):
        """Los 4.096 de Ollama no le caben, y ese era el fallo de fondo.

        Medido el 2026-09-05: el system del agente son 2.853 tokens —el 70% de
        4.096— y dejaba 1.243 para la memoria, la tarea, cada resultado de
        herramienta y la respuesta. Cuando se pasaba, Ollama tiraba tokens POR
        EL PRINCIPIO: el agente se olvidaba de sus propias herramientas.
        """
        from core.ficha import VENTANA_POR_DEFECTO
        system_del_agente = 2853
        self.assertGreater(VENTANA_POR_DEFECTO, system_del_agente * 2,
                           "el system no puede comerse la mitad de la ventana")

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

    def test_UN_SNAKE_TODAVIA_NO_CABE_DE_VERDAD(self):
        """La cuenta completa, que es la que manda. Este test DOCUMENTA UN
        FALLO ABIERTO: falla el dia que se arregle, y ese dia hay que borrarlo.

        El techo de 8.192 se subio el 2026-09-02 para que cupiera un Snake, y
        no cupo, porque el techo no era el limite: lo era la ventana. La cuenta
        de verdad es system + tarea + salida:

            system del agente     2.853
            la tarea y su vuelta    ~200
            un Snake                5.000
            ------------------------------
                                  ~8.053  y la ventana por defecto son 8.192

        Cabe por 139 tokens, o sea que no cabe: `num_predict` se recorta a la
        mitad de la ventana (4.096) y un Snake son 5.000. Hay dos salidas y
        las dos valen: subir la ventana a 12.288 —que en la 4060 Ti se sale a
        la CPU y baja a 24 tok/s— o adelgazar el bloque de herramientas, que
        son 2.691 tokens SIEMPRE puestos. La segunda es gratis.
        """
        from backends.ollama_backend import opciones
        from core.ficha import VENTANA_POR_DEFECTO
        salida = opciones(0.4, agente=True, modelo="modelo-sin-ficha")["num_predict"]
        self.assertLess(salida, 5000,
                        "si esto pasa, el Snake ya cabe: borra este test y "
                        "actualiza PENDIENTE.md")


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

"""Los tokens de verdad, los que cuenta el motor.

Las entradas de estas pruebas NO están inventadas: son los diccionarios que
devolvieron los dos motores de esta máquina el 11 de septiembre de 2026,
copiados tal cual. Una prueba contra un diccionario imaginado comprueba que el
código hace lo que yo creía que devuelve Ollama, que es justo lo que ya me ha
salido mal otras veces.
"""
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

from tests.base import VioletaTestCase  # noqa: E402
from core import cuentas  # noqa: E402
from core import cuentas as cuentas_mod  # noqa: E402


# Medido: ornith-1.5:35b por Ollama, «Di solo: hola», num_predict 12.
OLLAMA_REAL = {
    "model": "ornith-1.5:35b",
    "created_at": "2026-09-11T15:27:43.2652433Z",
    "done": True,
    "done_reason": "length",
    "eval_count": 12,
    "eval_duration": 510170000,          # nanosegundos -> 0,51 s
    "load_duration": 28765111300,
    "prompt_eval_cached_count": 0,
    "prompt_eval_count": 15,
    "prompt_eval_duration": 2776600000,  # 2,78 s
    "total_duration": 32066121900,
}

# Medido: ornith-1.5-35b por llama.cpp en modo router, con
# stream_options.include_usage.
LLAMACPP_REAL = {
    "usage": {
        "completion_tokens": 12,
        "prompt_tokens": 15,
        "total_tokens": 27,
        "prompt_tokens_details": {"cached_tokens": 0},
    },
    "timings": {
        "cache_n": 0,
        "prompt_n": 15,
        "prompt_ms": 19704.875,
        "prompt_per_token_ms": 1313.6583333333333,
        "prompt_per_second": 0.7612329436243569,
        "predicted_n": 12,
        "predicted_ms": 2801.776,
        "predicted_per_token_ms": 254.70690909090908,
        "predicted_per_second": 3.926081171371302,
    },
}


class Ollama(unittest.TestCase):

    def test_los_tokens_son_los_que_dijo_el_motor(self):
        c = cuentas.de_ollama(OLLAMA_REAL)
        self.assertEqual((c["prompt"], c["salida"], c["total"]), (15, 12, 27))
        self.assertTrue(c["hay"])

    def test_NANOsegundos_no_milisegundos(self):
        # 12 tokens en 510.170.000 ns = 0,51 s -> 23,5 tok/s.
        # Tomar los ns por us daria 23.520 tok/s; por ms, 23,5 mil veces mal.
        # Lo peligroso es que el numero equivocado sigue pareciendo plausible.
        c = cuentas.de_ollama(OLLAMA_REAL)
        self.assertAlmostEqual(c["tok_s"], 23.5, delta=0.2)

    def test_la_espera_del_primer_token_en_milisegundos(self):
        c = cuentas.de_ollama(OLLAMA_REAL)
        self.assertAlmostEqual(c["espera_ms"], 2776, delta=5)

    def test_dice_de_que_motor_viene(self):
        self.assertEqual(cuentas.de_ollama(OLLAMA_REAL)["motor"], "ollama")


class LlamaCpp(unittest.TestCase):

    def test_los_tokens_son_los_que_dijo_el_motor(self):
        c = cuentas.de_llamacpp(LLAMACPP_REAL)
        self.assertEqual((c["prompt"], c["salida"], c["total"]), (15, 12, 27))

    def test_usa_el_tok_s_que_da_hecho(self):
        c = cuentas.de_llamacpp(LLAMACPP_REAL)
        self.assertAlmostEqual(c["tok_s"], 3.9, delta=0.1)

    def test_si_falta_el_tok_s_se_saca_de_los_milisegundos(self):
        d = {"usage": LLAMACPP_REAL["usage"],
             "timings": {k: v for k, v in LLAMACPP_REAL["timings"].items()
                         if k != "predicted_per_second"}}
        c = cuentas.de_llamacpp(d)
        self.assertAlmostEqual(c["tok_s"], 4.3, delta=0.2)   # 12 / 2,8 s

    def test_sin_timings_los_tokens_siguen_valiendo(self):
        # `usage` llega siempre que se pida include_usage; `timings` es de
        # llama.cpp y podria no estar. Perder el tok/s no debe perder tambien
        # el contador de contexto, que es el que decide si hay que compactar.
        c = cuentas.de_llamacpp({"usage": LLAMACPP_REAL["usage"]})
        self.assertEqual(c["total"], 27)
        self.assertEqual(c["tok_s"], 0.0)
        self.assertTrue(c["hay"])


class LosDosMotoresCuentanIGUAL(unittest.TestCase):
    """Misma peticion, mismo modelo: los tokens tienen que coincidir.

    Si no, el contador de contexto diria una cosa u otra segun por donde
    hubiera pasado la respuesta, y entonces no sirve para decidir nada.
    """

    def test_mismos_tokens_por_los_dos_caminos(self):
        a = cuentas.de_ollama(OLLAMA_REAL)
        b = cuentas.de_llamacpp(LLAMACPP_REAL)
        self.assertEqual((a["prompt"], a["salida"]), (b["prompt"], b["salida"]))


class CuandoElMotorNoDiceNada(unittest.TestCase):
    """«Cero» y «no lo sé» son cosas distintas."""

    def test_vacias_no_finge_saber(self):
        v = cuentas.vacias()
        self.assertFalse(v["hay"])
        self.assertEqual(v["total"], 0)

    def test_basura_no_lanza(self):
        for mala in (None, {}, [], "texto", 7, {"usage": "no es un dict"},
                     {"eval_count": "doce"}, {"eval_count": None}):
            with self.subTest(repr(mala)):
                for fn in (cuentas.de_ollama, cuentas.de_llamacpp):
                    c = fn(mala)
                    self.assertIn("hay", c)
                    self.assertIsInstance(c["total"], int)

    def test_una_duracion_de_cero_no_revienta(self):
        # Division por cero: pasa de verdad con respuestas cacheadas.
        c = cuentas.de_ollama({"eval_count": 5, "eval_duration": 0,
                               "prompt_eval_count": 3})
        self.assertEqual(c["tok_s"], 0.0)
        self.assertEqual(c["total"], 8)

    def test_numeros_imposibles_se_quedan_en_cero(self):
        c = cuentas.de_ollama({"eval_count": -4, "eval_duration": -1,
                               "prompt_eval_count": 10})
        self.assertEqual(c["salida"], 0)
        self.assertEqual(c["tok_s"], 0.0)


class LaFraseQueVeAlfa(unittest.TestCase):

    def test_sin_cuentas_no_se_escribe_nada(self):
        # Mejor un hueco que un cero inventado.
        self.assertEqual(cuentas.frase(cuentas.vacias()), "")
        self.assertEqual(cuentas.frase(None), "")
        self.assertEqual(cuentas.frase({}), "")

    def test_trae_entrada_salida_y_velocidad(self):
        f = cuentas.frase(cuentas.de_ollama(OLLAMA_REAL))
        self.assertIn("15 de entrada", f)
        self.assertIn("12 de salida", f)
        self.assertIn("tok/s", f)

    def test_los_miles_COMO_SE_ESCRIBEN_EN_ESPANOL(self):
        # Cuatro cifras SIN separador (3619, no 3.619) y cinco CON (16.384).
        # Es la regla de la RAE y es la que aplica el navegador con
        # `toLocaleString('es-ES')`. Yo lo habia puesto a mano «a partir de
        # mil», asi que el servidor habria escrito 3.619 mientras la interfaz
        # escribia 3619 para el mismo numero.
        f = cuentas.frase(cuentas.de_ollama(
            {"eval_count": 2500, "eval_duration": 100_000_000_000,
             "prompt_eval_count": 12000}))
        self.assertIn("12.000 de entrada", f)
        self.assertIn("2500 de salida", f)
        self.assertIn("25,0 tok/s", f)

    def test_el_caso_que_lo_destapo(self):
        # 3.619 tokens de prompt fue lo que midio el motor de verdad el 11 de
        # septiembre, con el contador diciendo «~51 gastados».
        f = cuentas.frase(cuentas.de_ollama(
            {"prompt_eval_count": 3619, "eval_count": 367,
             "eval_duration": 32_000_000_000}))
        self.assertIn("3619 de entrada", f)
        self.assertNotIn("3.619", f)

    def test_la_espera_solo_si_se_NOTA(self):
        # Decir «0,2 s de espera» en las que no molestan tapa las que si.
        corta = cuentas.de_ollama(dict(OLLAMA_REAL, prompt_eval_duration=200_000_000))
        larga = cuentas.de_ollama(dict(OLLAMA_REAL, prompt_eval_duration=45_000_000_000))
        self.assertNotIn("primera letra", cuentas.frase(corta))
        self.assertIn("45 s hasta la primera letra", cuentas.frase(larga))


class DelMotorHastaLaPantalla(VioletaTestCase):
    """De poco vale normalizarlas bien si no llegan al otro lado.

    Se prueba el camino entero: el backend llama al callback, `chat_stream`
    lo recoge, y sale en el evento `fin` que consume la interfaz.
    """

    class ConCuentas:
        def __init__(self):
            self.active_model = "modelo-falso"
            self.active_backend = self

        def generate_stream(self, prompt, system="", temperature=0.7,
                            parar=None, cuentas=None):
            yield "hola"
            if cuentas is not None:
                cuentas(cuentas_mod.de_ollama(OLLAMA_REAL))

        def generate(self, prompt, system="", temperature=0.7, **kw):
            return {"success": True, "content": "hola",
                    "model_used": self.active_model, "backend_used": "falso"}

    class SinCuentas:
        """Un backend que se quedo atras. No puede dejar a Violeta muda."""

        def __init__(self):
            self.active_model = "modelo-viejo"
            self.active_backend = self

        def generate_stream(self, prompt, system="", temperature=0.7):
            yield "hola igualmente"

        def generate(self, prompt, system="", temperature=0.7, **kw):
            return {"success": True, "content": "hola igualmente",
                    "model_used": self.active_model, "backend_used": "falso"}

    def correr(self, router):
        from core.agent import VioletaAgent
        a = VioletaAgent()
        a.router = router
        trozos, fin = [], None
        for ev in a.chat_stream("hola"):
            if ev.get("tipo") == "texto":
                trozos.append(ev["fragmento"])
            elif ev.get("tipo") == "fin":
                fin = ev
        return "".join(trozos), (fin or {})

    def test_las_cuentas_llegan_al_evento_final(self):
        _, fin = self.correr(self.ConCuentas())
        c = fin.get("cuentas") or {}
        self.assertTrue(c.get("hay"), "las cuentas no llegaron")
        self.assertEqual(c["prompt"], 15)
        self.assertEqual(c["salida"], 12)
        self.assertAlmostEqual(c["tok_s"], 23.5, delta=0.2)

    def test_un_backend_SIN_cuentas_sigue_contestando(self):
        # Prefiero un contador vacio a un chat mudo.
        texto, fin = self.correr(self.SinCuentas())
        self.assertIn("hola igualmente", texto)
        self.assertFalse((fin.get("cuentas") or {}).get("hay"))

    def test_al_parar_tambien_se_dice_lo_que_se_gasto(self):
        # Media respuesta cuesta tokens igual, y esos tokens estan en la
        # ventana de la vuelta siguiente.
        from core.agent import VioletaAgent

        class Cortado:
            def __init__(self):
                self.active_model = "modelo-falso"
                self.active_backend = self

            def generate_stream(self, prompt, system="", temperature=0.7,
                                parar=None, cuentas=None):
                yield "iba diciendo"
                if cuentas is not None:
                    cuentas(cuentas_mod.de_ollama(OLLAMA_REAL))
                from core.parar import pedir
                pedir("chat")
                if parar is not None and parar():
                    return

            def generate(self, prompt, system="", temperature=0.7, **kw):
                return {"success": True, "content": "x",
                        "model_used": "m", "backend_used": "falso"}

        a = VioletaAgent()
        a.router = Cortado()
        fin = None
        for ev in a.chat_stream("hola"):
            if ev.get("tipo") == "fin":
                fin = ev
        from core import parar as _p
        _p.olvidar()
        self.assertTrue(fin.get("parado"))
        self.assertTrue((fin.get("cuentas") or {}).get("hay"))


class LosBackendsDeVerdadLoAceptan(unittest.TestCase):

    def test_los_dos_nuestros(self):
        import inspect
        from backends.llamacpp_backend import LlamacppBackend
        from backends.ollama_backend import OllamaBackend
        for clase in (OllamaBackend, LlamacppBackend):
            with self.subTest(clase.__name__):
                self.assertIn("cuentas",
                              inspect.signature(clase.generate_stream).parameters)

    def test_llamacpp_las_PIDE(self):
        # Sin `stream_options.include_usage` llama.cpp no manda un solo campo
        # de conteo, y parece que el motor no los tiene. Lo costo medirlo.
        fuente = (Path(__file__).parent.parent
                  / "backends" / "llamacpp_backend.py").read_text(encoding="utf-8")
        self.assertIn("include_usage", fuente)


if __name__ == "__main__":
    unittest.main()

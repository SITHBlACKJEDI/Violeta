"""Elegir un modelo cuyo motor está apagado no puede perder la elección.

Alfa, el 2026-09-06: «no sé en qué momento se volvió a meter el qwen3-coder
ni por qué, eso me lo podrías explicar tú».

La explicación era esta, y son tres piezas que se sumaban:

1. `data/model_selections.json` no existía —lo borra `limpiar.py`—, así que
   `seleccion_activa()` caía siempre en su respaldo.
2. El respaldo era el literal `qwen3-coder:30b` escrito dentro de
   `cerebro.py`, que contradice el SPEC (Qwen3.6-35B-A3B por llama.cpp).
3. `par_valido("llamacpp", ...)` devolvía False con llama-server apagado, así
   que aunque hubiera habido una elección guardada se tiraba a la basura.

Y encima el modelo desaparecía del selector: `/api/backends/models` solo
enseña lo que un servidor vivo declara servir. Alfa no podía ni volver a
elegirlo sin editar archivos.

Estar apagado y no existir no son lo mismo. Todo esto lo prueba eso.
"""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

from core import cerebro, motores  # noqa: E402

# Lo que Alfa tiene declarado de verdad en data/motores.json, recortado.
DECLARADO = {
    "llamacpp": {
        "nombre": "Qwen3.6 35B-A3B (llama.cpp)",
        "ejecutable": "C:/falso/llama-server.exe",
        "args": ["-m", "C:/falso/Qwen3.6-35B-A3B.gguf", "-c", "32768",
                 "--alias", "qwen3.6-35b-a3b"],
        "salud": "http://127.0.0.1:8080/v1/models",
        "puerto": 8080,
        "aviso": "Son 20 GB. Tarda uno o dos minutos en cargar.",
    },
    "coder-next": {
        "nombre": "Qwen3-Coder-Next 80B-A3B (llama.cpp)",
        "ejecutable": "C:/falso/llama-server.exe",
        "args": ["-m", "C:/falso/Coder-Next.gguf", "--alias", "qwen3-coder-next"],
        "salud": "http://127.0.0.1:8080/v1/models",
        "puerto": 8080,
    },
}


class BaseDeclarado(unittest.TestCase):

    def setUp(self):
        self.p = patch.object(motores, "_config", lambda: DECLARADO)
        self.p.start()
        cerebro._ULTIMA = None      # la caché de 10 s no puede contaminar

    def tearDown(self):
        self.p.stop()
        cerebro._ULTIMA = None


class TestLoDeclaradoSeVe(BaseDeclarado):

    def test_el_alias_sale_de_los_args_y_es_lo_unico_que_se_enseña(self):
        """`--alias` es una etiqueta, no una ruta: se puede publicar.

        `listar()` no expone el ejecutable a propósito — ver la cabecera de
        motores.py. El alias sí, porque es el nombre con el que ese motor
        publica su modelo y sin él no hay nada que poner en el selector.
        """
        l = motores.listar()
        self.assertEqual(l["llamacpp"]["alias"], "qwen3.6-35b-a3b")
        for datos in l.values():
            self.assertNotIn("ejecutable", datos)
            self.assertNotIn("args", datos)

    def test_se_pueden_listar_sin_arrancar_nada(self):
        self.assertEqual(motores.modelos_declarados(),
                         {"qwen3.6-35b-a3b": "llamacpp",
                          "qwen3-coder-next": "coder-next"})

    def test_un_motor_sin_alias_no_aporta_modelo(self):
        with patch.object(motores, "_config",
                          lambda: {"x": {"nombre": "X", "args": ["-m", "y.gguf"]}}):
            self.assertEqual(motores.modelos_declarados(), {})


class TestElContextoDeLlamaCpp(BaseDeclarado):
    """En llama.cpp la ventana se fija AL ARRANCAR, no por petición.

    O sea que aquí no hay nada que medir como en Ollama: está escrito en
    `data/motores.json` con la bandera `-c`. Con el motor apagado, leerlo es
    la única forma de que el contador diga la verdad; antes suponía 8.192
    cuando el arranque declara 32.768.
    """

    def test_lee_la_bandera_c(self):
        self.assertEqual(motores.contexto_declarado("qwen3.6-35b-a3b"), 32768)

    def test_un_motor_sin_c_no_se_inventa_un_numero(self):
        self.assertEqual(motores.contexto_declarado("qwen3-coder-next"), 0)

    def test_un_alias_que_no_existe_devuelve_cero(self):
        self.assertEqual(motores.contexto_declarado("no-existe"), 0)

    def test_la_ficha_lo_usa_aunque_el_motor_este_apagado(self):
        cerebro._CACHE.clear()
        with patch.object(cerebro, "_llamacpp_vivo", return_value=False):
            ficha = cerebro.describir("llamacpp", "qwen3.6-35b-a3b", refrescar=True)
        self.assertEqual(ficha["contexto"], 32768)
        cerebro._CACHE.clear()


class TestApagadoNoEsInvalido(BaseDeclarado):
    """La pieza 3: la elección guardada se tiraba cuando el motor no estaba."""

    def test_un_modelo_declarado_vale_aunque_llamacpp_este_apagado(self):
        with patch.object(cerebro, "_llamacpp_vivo", return_value=False):
            self.assertTrue(cerebro.par_valido("llamacpp", "qwen3.6-35b-a3b"))

    def test_uno_que_NO_esta_declarado_sigue_sin_valer(self):
        """La guarda no se puede aflojar del todo: había en disco
        `agent_backend: llamacpp` con `agent_model: qwen3-coder:30b`, un
        modelo de Ollama. Ese par no existe en ninguna parte."""
        with patch.object(cerebro, "_llamacpp_vivo", return_value=False):
            self.assertFalse(cerebro.par_valido("llamacpp", "qwen3-coder:30b"))

    def test_sin_backend_o_sin_modelo_nunca_vale(self):
        self.assertFalse(cerebro.par_valido("", "qwen3.6-35b-a3b"))
        self.assertFalse(cerebro.par_valido("llamacpp", ""))


class TestElRespaldo(BaseDeclarado):
    """La pieza 2: el nombre escrito a pelo dentro del código."""

    def test_SIN_NADA_GUARDADO_MANDA_LO_DECLARADO(self):
        """El fallo exacto que Alfa vio.

        Sin `model_selections.json` y con llama-server apagado, el agente
        salía puesto en `qwen3-coder:30b` — un modelo que él no eligió y que
        contradice el SPEC.
        """
        with patch.object(cerebro, "_llamacpp_vivo", return_value=False), \
             patch.object(cerebro, "_ruta_seleccion",
                          return_value=Path("no_existe_este_archivo.json")):
            s = cerebro.seleccion_activa()
        self.assertEqual(s["agent_backend"], "llamacpp")
        self.assertEqual(s["agent_model"], "qwen3.6-35b-a3b")
        self.assertTrue(s["agente_apagado"])

    def test_no_queda_ningun_modelo_escrito_a_pelo_en_el_codigo(self):
        """Un nombre de modelo dentro del código vuelve solo.

        Este ya se coló una vez. La preferencia vive en data/motores.json,
        que es de Alfa; el código no opina qué modelo es el bueno.
        """
        fuente = (RAIZ / "core" / "cerebro.py").read_text(encoding="utf-8")
        codigo = "\n".join(l for l in fuente.splitlines()
                           if not l.strip().startswith("#"))
        self.assertNotIn('"qwen3-coder:30b"', codigo)

    def test_EL_CHAT_NO_SE_MUDA_A_UN_SERVIDOR_APAGADO(self):
        """Había una regla buena —si no caben los dos, el chat se va al
        runtime que ya tiene el modelo cargado— aplicándose en el momento
        malo. Con llama.cpp apagado no hay ningún modelo cargado allí, así
        que la mudanza no ahorra nada: sólo mueve el chat por moverlo.

        ESTO COMPROBABA `chat_backend == "ollama_local"`, y el 16 de octubre
        de 2026 empezó a fallar. No porque volviera la mudanza: porque Alfa
        pidió que el arranque fuera Ornith por llama.cpp y Ollama dejó de ser
        el respaldo. La prueba medía el respaldo creyendo que medía la
        mudanza, y las dos cosas coincidían por casualidad.

        Ahora mira la mudanza y nada más: `chat_mudado` es la huella que deja
        `_mudar_si_no_caben` cuando actúa. Sin huella, no actuó.
        """
        with patch.object(cerebro, "_llamacpp_vivo", return_value=False), \
             patch.object(cerebro, "_ruta_seleccion",
                          return_value=Path("no_existe_este_archivo.json")), \
             patch.object(cerebro, "diagnostico",
                          return_value={"caben": False, "motivo": "no caben"}):
            s = cerebro.seleccion_activa()
        self.assertNotIn("chat_mudado", s,
                         "ha mudado el chat a un llama-server que no está "
                         "levantado: eso deja a Alfa sin conversación")

    def test_sin_nada_declarado_lo_dice_en_vez_de_fingir(self):
        """Un respaldo por descarte se marca como tal. Que la interfaz pueda
        decir «esto no lo elegiste tú» es la diferencia entre un apaño y una
        mentira."""
        with patch.object(motores, "_config", lambda: {}), \
             patch.object(cerebro, "_llamacpp_vivo", return_value=False), \
             patch.object(cerebro, "_mayor_de_ollama", return_value="algo:9b"), \
             patch.object(cerebro, "_ruta_seleccion",
                          return_value=Path("no_existe_este_archivo.json")):
            s = cerebro.seleccion_activa()
        self.assertEqual(s["agent_backend"], "ollama_local")
        self.assertTrue(s["agente_por_descarte"])


class TestLoQueVeElSelector(BaseDeclarado):
    """La pieza 4: si no sale en la lista, no se puede elegir."""

    def test_el_endpoint_ofrece_lo_declarado_con_llamacpp_apagado(self):
        import server
        with patch.object(type(server.agent.router.backends["llamacpp"]),
                          "list_models", lambda self: []):
            modelos = server.list_models()
        self.assertIn("qwen3.6-35b-a3b", modelos["llamacpp"])

    def test_no_se_duplica_lo_que_ya_sirve(self):
        import server
        with patch.object(type(server.agent.router.backends["llamacpp"]),
                          "list_models", lambda self: ["qwen3.6-35b-a3b"]):
            modelos = server.list_models()
        self.assertEqual(modelos["llamacpp"].count("qwen3.6-35b-a3b"), 1)

    def test_el_estado_distingue_encendido_de_elegible(self):
        """Con el motor apagado, `estado_modelos()` no devuelve nada y todo
        sale "apagado". Se simula: una prueba no puede depender de si Alfa
        tiene llama-server levantado en ese momento."""
        import server
        with patch.object(type(server.agent.router.backends["llamacpp"]),
                          "estado_modelos", lambda self: {}):
            estado = server.modelos_estado()
        self.assertFalse(estado["qwen3.6-35b-a3b"]["encendido"])
        self.assertEqual(estado["qwen3.6-35b-a3b"]["motor"], "llamacpp")
        self.assertIn("20 GB", estado["qwen3.6-35b-a3b"]["aviso"])


if __name__ == "__main__":
    unittest.main(verbosity=2)

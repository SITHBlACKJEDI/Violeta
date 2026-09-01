"""Que Violeta no se quede escribiendo para siempre.

El 2026-09-01 se quedó pegada: escribió la misma respuesta diez veces y seguía.
Midiendo contra el modelo real salió lo que pasaba:

  - Sin tope de tokens, una vuelta se comió 1500 tokens y devolvió CERO
    caracteres de respuesta: todo se fue en un bloque de razonamiento que nunca
    cerraba. Ollama guarda ese razonamiento en otro campo que ni leíamos, así
    que desde fuera parecía que no hacía nada.
  - Apagarle el pensamiento parecia la solucion y fue peor: sin etiquetas, el
    razonamiento sale como texto normal en ingles y ademas se GUARDA en la
    sesion, que se le reinyecta como ejemplo. Cada fuga enseñaba a filtrar mas.
    Se deja encendido y Ollama lo separa: ver el comentario de PENSAR.
  - El disparador es el historial: se le inyecta como transcripción literal
    "Usuario:/Violeta:", y con siete saludos casi idénticos el modelo se pone a
    rumiar ("this is the 7th time in this session") y a repetirse.

Tres frenos, cada uno para una de esas tres cosas. Ninguno depende de que el
modelo se porte bien, que es justo lo que no se puede dar por hecho.
"""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from backends.ollama_backend import OllamaBackend
from core.agent import VioletaAgent, limpiar_pensamiento


class TestLaPeticionLlevaFreno(unittest.TestCase):
    """Una petición sin tope puede colgar la interfaz para siempre. Medido:
    1500 tokens gastados y 0 caracteres devueltos."""

    def _payload(self, streaming: bool) -> dict:
        capturado = {}

        class RespuestaFalsa:
            status_code = 200

            def raise_for_status(self):
                pass

            def json(self):
                return {"response": "hola"}

            def iter_lines(self):
                return iter([b'{"response":"hola"}'])

        def falso_post(url, json=None, **kw):
            capturado.update(json or {})
            return RespuestaFalsa()

        b = OllamaBackend(model="x")
        with patch("backends.ollama_backend.requests.post", falso_post):
            if streaming:
                list(b.generate_stream("hola", "sistema"))
            else:
                b.generate("hola", "sistema")
        return capturado

    def test_el_chat_pide_un_tope_de_tokens(self):
        self.assertIn("num_predict", self._payload(streaming=False)["options"])

    def test_el_chat_en_directo_tambien_lo_pide(self):
        """El streaming es justo donde se vio el fallo: no puede ir sin freno."""
        self.assertIn("num_predict", self._payload(streaming=True)["options"])

    def test_deja_que_ollama_separe_el_razonamiento(self):
        """Se decidio dos veces el 2026-09-01, y la primera fue mal.

        Apagar el pensamiento daba mejores numeros sueltos, pero no le quita al
        modelo la costumbre de razonar: solo le quita las etiquetas. Entonces
        el razonamiento sale como texto normal, en ingles, en mitad del chat
        —"Thinking Process:", "The user is asking..."— y se GUARDA en la
        sesion, que se le reinyecta como ejemplo. Cada fuga enseñaba a filtrar
        mas, hasta el punto de que el modelo leia la regla "no razones" y
        razonaba igual.

        Encendido, Ollama se queda el razonamiento en otro campo y a la
        respuesta solo llega la respuesta. Imposible en vez de improbable.
        """
        self.assertIs(self._payload(streaming=True).get("think"), True)
        self.assertIs(self._payload(streaming=False).get("think"), True)

    def test_si_el_modelo_no_entiende_think_lo_reintenta_sin_el(self):
        """El 2026-09-01 esto dejo a Violeta muda: se activo el pensamiento y
        el modelo de chat elegido —qwen3-coder, que NO razona— devolvio 400 a
        cada mensaje. El reintento existia solo en la ruta sin streaming, y el
        chat va por streaming.

        Un parametro que no todos los modelos entienden no puede tumbar el
        chat: si lo rechazan, se manda la peticion sin el.
        """
        intentos = []

        class Respuesta:
            def __init__(self, code):
                self.status_code = code
                self.text = "does not support thinking"

            def raise_for_status(self):
                if self.status_code >= 400:
                    raise Exception(f"{self.status_code} Client Error")

            def json(self):
                return {"response": "hola"}

            def iter_lines(self):
                return iter([b'{"response":"hola"}'])

        def falso_post(url, json=None, **kw):
            intentos.append(json or {})
            return Respuesta(400 if "think" in (json or {}) else 200)

        b = OllamaBackend(model="modelo-que-no-piensa")
        with patch("backends.ollama_backend.requests.post", falso_post):
            salida = "".join(b.generate_stream("hola", "sistema"))

        self.assertEqual(salida, "hola", f"no reintento: {salida!r}")
        self.assertNotIn("think", intentos[-1])

    def test_pide_que_el_modelo_se_quede_cargado(self):
        """Volver a cargar el modelo de chat cuesta 27s; con el caliente, 1,2s.
        Sin esto, Alfa paga esa espera cada vez que se distrae cinco minutos."""
        self.assertIn("keep_alive", self._payload(streaming=True))

    def test_pide_cortar_si_empieza_a_escribir_el_turno_del_usuario(self):
        """El historial va en el prompt como 'Usuario:/Violeta:'. Si el modelo
        sigue la transcripción, se corta ahí: ese texto nunca es suyo."""
        stops = self._payload(streaming=True)["options"].get("stop", [])

        self.assertTrue(any("Usuario:" in s for s in stops), stops)
        self.assertTrue(any("Violeta:" in s for s in stops), stops)


class TestElPensamientoNoSeEnsena(unittest.TestCase):
    """Alfa vio `</think>` y el razonamiento en el chat. Eso no se enseña."""

    def test_quita_un_bloque_de_pensamiento_entero(self):
        limpio = limpiar_pensamiento("<think>a ver, me pregunta si estoy viva</think>\n\n¡Hola!")

        self.assertEqual(limpio, "¡Hola!")

    def test_un_cierre_suelto_se_borra_pero_no_se_lleva_el_texto(self):
        """Medido contra el modelo real: a veces la respuesta va ANTES del
        razonamiento y a veces después. Sin etiqueta de apertura no hay forma
        de saber cuál es cuál, así que se quita la marca y no se toca nada más.
        Enseñar de más es feo; comerse la respuesta es que Violeta no funciona.
        """
        limpio = limpiar_pensamiento("¡Hola, ALFA!\n</think>\n\nY además esto.")

        self.assertNotIn("</think>", limpio)
        self.assertIn("Hola", limpio)
        self.assertIn("además esto", limpio)

    def test_una_apertura_suelta_tampoco_se_lleva_el_texto(self):
        """El caso real que vio Alfa el 2026-09-01: pregunto que es una red
        neuronal y en pantalla quedo "¡Excelente pregunta, ALFA! Como
        científica, me" y nada mas. El modelo abrio un <think> a media frase y
        el limpiador se comio el resto, respuesta incluida.

        Misma regla que con el cierre, que ya se aprendio a base de romperla:
        la marca se borra, el texto NO se toca.
        """
        crudo = "¡Excelente pregunta, ALFA! Como científica, me<think>las redes son..."

        limpio = limpiar_pensamiento(crudo)

        self.assertNotIn("<think>", limpio)
        self.assertIn("Excelente pregunta", limpio)
        self.assertIn("las redes son", limpio)

    def test_quita_el_aparte_que_el_modelo_se_etiqueta_solo(self):
        """`*[Pensando en voz alta]*` lo escribe él y siempre va al final,
        después de haber respondido. Eso sí se puede cortar sin riesgo."""
        limpio = limpiar_pensamiento(
            "¡Hola, ALFA!\n\n*[Pensando en voz alta]* Es la cuarta vez que pregunta.")

        self.assertEqual(limpio, "¡Hola, ALFA!")

    def test_una_respuesta_normal_no_se_toca(self):
        texto = "¡Hola, ALFA! ¿En qué trabajamos hoy?"

        self.assertEqual(limpiar_pensamiento(texto), texto)

    def test_jamas_deja_la_respuesta_vacia(self):
        """La regresión que casi se cuela: limpiando de más, Alfa veía el texto
        escribirse y desaparecer al terminar."""
        for texto in ("¡Hola!\n</think>", "<think>solo pensamiento</think>\n\nHola",
                      "Hola\n*[Pensando en voz alta]* mmm"):
            with self.subTest(texto=texto):
                self.assertTrue(limpiar_pensamiento(texto).strip())


class TestElBucleSeCorta(unittest.TestCase):
    """Aunque el modelo se ponga a repetirse, la interfaz no se cuelga."""

    def _stream(self, trozos):
        """Corre chat_stream contra un backend de mentira que suelta `trozos`."""
        class BackendFalso:
            model = "falso"

            def generate_stream(self, prompt, system="", temperature=0.7):
                yield from trozos

        ag = VioletaAgent()
        ag.start_session()
        ag.router.active_backend = BackendFalso()
        with patch.object(ag, "_build_context", return_value="sistema"), \
             patch.object(ag, "chat", side_effect=lambda *a, **k: {
                 "success": True, "content": k.get("texto_ya_generado", "")}):
            return [e for e in ag.chat_stream("hola")]

    def test_para_cuando_la_misma_respuesta_se_repite(self):
        respuesta = ("¡Hola, ALFA! Estoy activa y lista para ayudarte con lo que "
                     "necesites hoy mismo, dime en qué trabajamos. ")
        eventos = self._stream([respuesta] * 30)

        texto = "".join(e.get("fragmento", "") for e in eventos if e["tipo"] == "texto")

        self.assertLess(len(texto), len(respuesta) * 8,
                        "no cortó: dejó pasar la respuesta repetida sin freno")

    def test_un_texto_largo_sin_repetirse_pasa_entero(self):
        """El freno no puede cortar una respuesta larga y legítima."""
        trozos = [f"Punto {i}: algo distinto que decir sobre el tema. " for i in range(60)]
        eventos = self._stream(trozos)

        texto = "".join(e.get("fragmento", "") for e in eventos if e["tipo"] == "texto")

        self.assertGreater(len(texto), len("".join(trozos)) * 0.9)


class TestNuncaSeQuedaMuda(unittest.TestCase):
    """Medido el 2026-09-01: omnicoder-9b se va a razonar y no vuelve en 1 de
    cada 3-6 peticiones, con transcripcion o sin ella. Cuando pasa, Ollama
    devuelve la respuesta VACIA (todo se fue al campo de pensamiento). Con el
    techo puesto eso deja de colgarse, pero deja una burbuja en blanco, que
    para Alfa es lo mismo que si no funcionara. Se reintenta, y si tampoco,
    se dice."""

    def _stream(self, tandas):
        """Cada llamada al backend devuelve la siguiente tanda de trozos."""
        pendientes = list(tandas)

        class BackendFalso:
            model = "falso"

            def generate_stream(self, prompt, system="", temperature=0.7):
                yield from (pendientes.pop(0) if pendientes else [])

        ag = VioletaAgent()
        ag.start_session()
        ag.router.active_backend = BackendFalso()
        with patch.object(ag, "_build_context", return_value="sistema"), \
             patch.object(ag, "chat", side_effect=lambda *a, **k: {
                 "success": True, "content": k.get("texto_ya_generado", "")}):
            eventos = list(ag.chat_stream("hola"))
        return "".join(e.get("fragmento", "") for e in eventos if e["tipo"] == "texto")

    def test_si_vuelve_vacia_lo_intenta_otra_vez(self):
        texto = self._stream([[""], ["¡Hola, ALFA!"]])

        self.assertIn("Hola", texto)

    def test_si_tampoco_a_la_segunda_lo_dice_en_vez_de_callarse(self):
        texto = self._stream([[""], [""]])

        self.assertTrue(texto.strip(), "burbuja vacia: Alfa no sabe si funciona")

    def test_una_respuesta_normal_no_se_reintenta(self):
        """Reintentar cuando ya hay respuesta duplicaria el trabajo y la espera."""
        texto = self._stream([["¡Hola, ALFA!"], ["esto no deberia salir"]])

        self.assertNotIn("no deberia salir", texto)


if __name__ == "__main__":
    unittest.main()

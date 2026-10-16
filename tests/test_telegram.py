# -*- coding: utf-8 -*-
"""Telegram: que funcione, y sobre todo que no sea una puerta trasera.

Alfa lo pidió el 15 de septiembre de 2026 para hablarle a Violeta desde el
móvil. La API de bots es HTTPS y nada más, así que **no añade dependencias**:
`requests` ya estaba.

LO QUE MÁS SE PRUEBA AQUÍ NO ES QUE HABLE, ES QUE CALLE. Un bot de Telegram es
público por diseño: cualquiera que dé con su nombre le escribe. Y detrás de
Violeta hay `python_run` y `shell_run`. Así que:

  · sólo hablan los ids que Alfa haya autorizado
  · a un desconocido NO se le contesta nada, ni «no estás autorizado» — esa
    frase ya confirma que el bot está vivo y que hay algo detrás decidiendo
  · y un mensaje de Telegram va al CHAT, nunca al modo agente

Las pruebas de red no salen a internet: se le pone un `requests` de mentira.
Una prueba que depende de Telegram no es una prueba, es una apuesta.
"""
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="viotg_")
        self._antes = os.environ.get("VIOLETA_DATA_DIR")
        os.environ["VIOLETA_DATA_DIR"] = self.dir
        self.addCleanup(self._restaurar)
        from core.canales.telegram import Telegram
        self.tg = Telegram()

    def _restaurar(self):
        if self._antes is None:
            os.environ.pop("VIOLETA_DATA_DIR", None)
        else:
            os.environ["VIOLETA_DATA_DIR"] = self._antes
        shutil.rmtree(self.dir, ignore_errors=True)

    def config(self, **kw):
        from core.canales.telegram import guardar
        return guardar(kw)


class ElCandado(Base):
    """La parte que no se negocia."""

    def test_a_un_desconocido_no_se_le_contesta_NADA(self):
        self.config(token="t", permitidos=[111])
        dichos = []
        with patch.object(self.tg, "responder",
                          lambda q, t: dichos.append((q, t))):
            self.tg._atender(999, "hola, ¿quién eres?", lambda q, t: "hola")
        self.assertEqual(dichos, [],
                         "le contesta a un desconocido: eso ya confirma que el "
                         "bot está vivo y que hay algo detrás")

    def test_y_ni_siquiera_llega_a_preguntarle_a_violeta(self):
        # Si llegara, un desconocido podría gastarle la tarjeta a Alfa
        # mandándole mensajes.
        self.config(token="t", permitidos=[111])
        llamadas = []
        with patch.object(self.tg, "responder", lambda q, t: None):
            self.tg._atender(999, "hola", lambda q, t: llamadas.append(t) or "x")
        self.assertEqual(llamadas, [])

    def test_pero_su_id_queda_apuntado_para_poder_autorizarlo(self):
        # Puede ser Alfa desde otro teléfono. Sin esto tendría que buscar su
        # propio chat_id por ahí fuera.
        from core.canales.telegram import ajustes
        self.config(token="t", permitidos=[111])
        with patch.object(self.tg, "responder", lambda q, t: None):
            self.tg._atender(999, "hola", lambda q, t: "x")
        self.assertIn(999, ajustes()["desconocidos"])

    def test_un_desconocido_pesado_no_llena_el_archivo(self):
        from core.canales.telegram import ajustes
        self.config(token="t", permitidos=[111])
        with patch.object(self.tg, "responder", lambda q, t: None):
            for i in range(40):
                self.tg._atender(1000 + i, "hola", lambda q, t: "x")
        self.assertLessEqual(len(ajustes()["desconocidos"]), 10)

    def test_al_autorizado_SI_se_le_contesta(self):
        self.config(token="t", permitidos=[111])
        dichos = []
        with patch.object(self.tg, "responder",
                          lambda q, t: dichos.append((q, t))):
            self.tg._atender(111, "¿qué tal?", lambda q, t: "muy bien")
        self.assertEqual(dichos, [(111, "muy bien")])

    def test_el_id_vale_como_numero_o_como_texto(self):
        # El archivo lo puede haber escrito Alfa a mano.
        self.config(token="t", permitidos=["111"])
        dichos = []
        with patch.object(self.tg, "responder",
                          lambda q, t: dichos.append(t)):
            self.tg._atender(111, "hola", lambda q, t: "hola")
        self.assertEqual(dichos, ["hola"])

    def test_sin_autorizados_SI_arranca_para_aprender_quien_es_alfa(self):
        """Esto decía lo contrario, y su motivo era falso.

        Decía: «arrancar con la lista vacía sería un bot abierto al mundo».
        Pero las dos pruebas de `ElCandado`, en este mismo fichero, demuestran
        que no: a un desconocido no se le contesta NADA y ni siquiera se le
        pregunta a Violeta. Escuchar con la lista vacía es apuntar ids y no
        hablar con nadie.

        Y el 16 de octubre de 2026, encendiendo Telegram por primera vez, ese
        miedo se convirtió en un callejón: para autorizar un id hacía falta un
        id, y el id sólo aparece escuchando. El mensaje de error prometía
        «escríbele al bot y su id aparecerá aquí» y el código lo impedía.
        """
        self.config(token="t", permitidos=[])
        with patch.object(self.tg, "_escuchar"):
            r = self.tg.arrancar(lambda q, t: "x")

        self.assertTrue(r["success"])
        self.assertTrue(r.get("aprendiendo"),
                        "arranca sin decir que aun no le contesta a nadie")

    def test_sin_token_tampoco_y_dice_donde_conseguirlo(self):
        self.config(token="", permitidos=[111])
        r = self.tg.arrancar(lambda q, t: "x")
        self.assertFalse(r["success"])
        self.assertIn("BotFather", r["error"])


class NoSeCaeConLaRed(Base):

    def test_si_violeta_revienta_contestando_el_canal_sobrevive(self):
        self.config(token="t", permitidos=[111])
        dichos = []

        def revienta(q, t):
            raise RuntimeError("el modelo se cayó")

        with patch.object(self.tg, "responder",
                          lambda q, t: dichos.append(t)):
            self.tg._atender(111, "hola", revienta)
        self.assertEqual(len(dichos), 1)
        self.assertIn("problema", dichos[0].lower(),
                      "se queda callado y Alfa no sabe si llegó su mensaje")


class LosMensajesLargos(Base):
    """Telegram corta en 4.096 caracteres y devuelve error."""

    def test_una_respuesta_larga_se_parte_en_vez_de_perderse(self):
        from core.canales.telegram import _partir
        trozos = _partir("línea de prueba\n" * 500)
        self.assertGreater(len(trozos), 1)
        for t in trozos:
            self.assertLessEqual(len(t), 4096)

    def test_se_corta_por_saltos_de_linea_y_no_a_machete(self):
        from core.canales.telegram import _partir
        for t in _partir("línea de prueba\n" * 500):
            self.assertFalse(t.endswith("líne"), "corta a mitad de palabra")

    def test_un_parrafo_sin_saltos_se_corta_igual_porque_no_hay_opcion(self):
        from core.canales.telegram import _partir
        trozos = _partir("x" * 9000)
        self.assertGreater(len(trozos), 1)
        self.assertEqual("".join(trozos), "x" * 9000)

    def test_lo_corto_se_manda_de_una(self):
        from core.canales.telegram import _partir
        self.assertEqual(_partir("hola"), ["hola"])

    def test_lo_vacio_no_manda_nada(self):
        from core.canales.telegram import _partir
        self.assertEqual(_partir(""), [])


class ElContrato(unittest.TestCase):
    """Que el segundo canal sea un archivo, no una reforma."""

    def test_telegram_es_UNA_implementacion_de_Canal(self):
        from core.canales import Canal
        from core.canales.telegram import Telegram
        self.assertTrue(issubclass(Telegram, Canal))

    def test_el_contrato_tiene_los_cuatro_metodos(self):
        from core.canales import Canal
        for m in ("configurado", "arrancar", "parar", "estado"):
            self.assertTrue(callable(getattr(Canal, m, None)), m)

    def test_esta_registrado(self):
        from core.canales import buscar
        self.assertIsNotNone(buscar("telegram"))

    def test_NO_añade_dependencias(self):
        # La razón por la que es Telegram y no otro.
        src = (RAIZ / "core" / "canales" / "telegram.py").read_text(encoding="utf-8")
        # TODAS DE LA BIBLIOTECA ESTANDAR MENOS `requests`, que ya era
        # dependencia antes de que existiera este archivo. Esa es la razon por
        # la que el canal es Telegram y no otro: su API es HTTPS y nada mas.
        #
        # `contextlib` entro el 16 de octubre de 2026, con el «escribiendo...»
        # que avisa a Alfa de que Violeta esta pensando.
        permitidas = {"json", "os", "threading", "time", "pathlib", "requests",
                      "contextlib", "annotations"}
        import re
        for m in re.finditer(r"^(?:from|import)\s+([\w.]+)", src, re.M):
            nombre = m.group(1)
            # `from . import Canal` es un import relativo, del propio paquete:
            # no es una dependencia de nadie.
            if nombre.startswith("."):
                continue
            raiz = nombre.split(".")[0]
            if raiz in ("__future__", "core"):
                continue
            self.assertIn(raiz, permitidas,
                          f"importa {raiz}, que no está en las dependencias")


class VaAlChatYNoAlAgente(unittest.TestCase):
    """La decisión de seguridad más importante del archivo."""

    def test_el_puente_del_servidor_llama_a_chat(self):
        src = (RAIZ / "server.py").read_text(encoding="utf-8")
        i = src.index("def _contestar_desde_canal")
        cuerpo = src[i:i + 1200]
        self.assertIn("agent.chat(", cuerpo)
        self.assertNotIn("agent_mode", cuerpo,
                         "un mensaje desde el móvil puede ejecutar código en "
                         "el PC de Alfa")
        self.assertNotIn("execute_step", cuerpo)

    def test_el_token_no_vuelve_por_el_endpoint(self):
        # Si volviera, acabaría en el log del navegador y en cualquier captura
        # de pantalla que Alfa haga de la configuración.
        src = (RAIZ / "server.py").read_text(encoding="utf-8")
        i = src.index("async def canales_telegram_guardar")
        cuerpo = src[i:i + 900]
        self.assertIn("hay_token", cuerpo)
        self.assertNotIn('"token": d', cuerpo)


class NoSeVersionaElToken(unittest.TestCase):

    def test_data_sigue_ignorado_entero(self):
        gi = (RAIZ / ".gitignore").read_text(encoding="utf-8")
        self.assertIn("data/*", gi,
                      "el token de Telegram acabaría en GitHub")

    def test_y_telegram_json_no_esta_en_la_lista_blanca(self):
        gi = (RAIZ / ".gitignore").read_text(encoding="utf-8")
        self.assertNotIn("!data/telegram.json", gi)


if __name__ == "__main__":
    unittest.main()


class LaInterfazEstaEnchufada(unittest.TestCase):
    """Sin esto, el canal existe y Alfa no tiene donde pegar el token."""

    def setUp(self):
        self.html = (RAIZ / "ui" / "index.html").read_text(encoding="utf-8")
        self.js = (RAIZ / "ui" / "js" / "telegram.js").read_text(encoding="utf-8")

    def test_los_campos_estan_en_configuracion(self):
        for ident in ("tg-token", "tg-permitidos", "tg-escuchar", "tg-estado"):
            self.assertIn(f'id="{ident}"', self.html, ident)

    def test_el_script_se_carga(self):
        self.assertIn("/js/telegram.js", self.html)

    def test_el_campo_del_token_es_de_tipo_password(self):
        i = self.html.index('id="tg-token"')
        self.assertIn('type="password"', self.html[max(0, i - 200):i])

    def test_no_manda_un_token_vacio_para_no_borrar_el_que_hay(self):
        # El campo SIEMPRE nace vacio, porque el servidor no devuelve el token.
        # Mandarlo tal cual borraria el guardado en cada GUARDAR.
        self.assertIn("if (tok.trim()) cuerpo.token", self.js)

    def test_guardar_configuracion_tambien_guarda_esto(self):
        # Si no, Alfa escribe el token, pulsa GUARDAR y no pasa nada.
        self.assertIn("btn-save-config", self.js)

    def test_se_puede_autorizar_un_id_desconocido_de_un_clic(self):
        # Para que Alfa no tenga que buscar su propio chat_id por internet.
        self.assertIn("autorizar", self.js)
        self.assertIn("tg-desconocidos", self.js)

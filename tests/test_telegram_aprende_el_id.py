"""Telegram puede escuchar sin nadie autorizado, para aprender quién es Alfa.

EL CALLEJON — 16 de octubre de 2026, al encenderlo por fin. `arrancar()` se
negaba sin chats autorizados, con este mensaje:

    «No hay ningún chat autorizado. Escríbele al bot una vez y su id aparecerá
     aquí para que lo autorices»

Y el id sólo aparece si está escuchando, porque es `_atender()` quien lo apunta.
El mensaje prometía algo que el código impedía: para autorizar hacía falta un
id, y para tener un id hacía falta estar autorizado.

ES SEGURO, y por eso se puede abrir. El canal **ya** no contesta a los
desconocidos --ni siquiera «no estás autorizado», porque eso confirmaría que
hay algo detrás-- así que escuchar con cero autorizados es apuntar ids y no
hablar con nadie. Lo que no puede pasar es que abrirlo le haga CONTESTAR a
quien no debe: eso tiene su prueba aparte y no se toca.
"""
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.canales import telegram  # noqa: E402


class BaseTg(unittest.TestCase):

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="violeta_tg_")
        self._antes = os.environ.get("VIOLETA_DATA_DIR")
        os.environ["VIOLETA_DATA_DIR"] = self.dir

    def tearDown(self):
        if self._antes is None:
            os.environ.pop("VIOLETA_DATA_DIR", None)
        else:
            os.environ["VIOLETA_DATA_DIR"] = self._antes

    def ajustes(self, **kw):
        d = {"token": "123:ABC", "permitidos": [], "activo": False}
        d.update(kw)
        (Path(self.dir) / "telegram.json").write_text(
            json.dumps(d), encoding="utf-8")

    def canal(self):
        from core.canales.telegram import Telegram
        return Telegram()


class ARRANCA_PARA_APRENDER(BaseTg):

    def test_con_token_y_SIN_autorizados_arranca(self):
        self.ajustes()
        c = self.canal()
        with patch.object(c, "_escuchar"):
            r = c.arrancar(lambda q, t: "")

        self.assertTrue(r.get("success"),
                        f"sigue el callejon: {r.get('error')}")

    def test_y_dice_que_esta_aprendiendo(self):
        """Si no lo dijera, Alfa creeria que ya le contesta y esperaria."""
        self.ajustes()
        c = self.canal()
        with patch.object(c, "_escuchar"):
            r = c.arrancar(lambda q, t: "")

        self.assertTrue(r.get("aprendiendo"))

    def test_SIN_TOKEN_sigue_negandose(self):
        """Eso no era un callejon: sin token no hay nada que escuchar."""
        self.ajustes(token="")
        r = self.canal().arrancar(lambda q, t: "")

        self.assertFalse(r.get("success"))
        self.assertIn("BotFather", r.get("error", ""))


class PERO_NO_LE_HABLA_A_NADIE(BaseTg):
    """Lo que no puede romperse por abrir el arranque."""

    def test_un_desconocido_no_recibe_respuesta(self):
        self.ajustes()
        c = self.canal()
        llamado = []
        with patch.object(c, "responder") as resp:
            c._atender(999, "hola", lambda q, t: llamado.append(t) or "hola")

        resp.assert_not_called()
        self.assertEqual(llamado, [], "le ha pasado el mensaje al modelo")

    def test_pero_SI_se_apunta_su_id(self):
        self.ajustes()
        c = self.canal()
        with patch.object(c, "responder"):
            c._atender(999, "hola", lambda q, t: "")

        from core.canales.telegram import ajustes
        self.assertIn(999, ajustes().get("desconocidos") or [])

    def test_y_a_un_autorizado_SI_le_contesta(self):
        self.ajustes(permitidos=[777])
        c = self.canal()
        with patch.object(c, "responder") as resp:
            c._atender(777, "hola", lambda q, t: "buenas")

        resp.assert_called_once()


if __name__ == "__main__":
    unittest.main(verbosity=2)


class AUTORIZAR_A_ALGUIEN_LO_SACA_DE_DESCONOCIDOS(unittest.TestCase):
    """La lista de desconocidos es un BUZON, no un historial.

    Salio el 16 de octubre de 2026 al autorizar a Alfa por primera vez: su id
    seguia saliendo en «desconocidos» despues de estar en «permitidos». La
    interfaz le enseñaba un aviso de alguien a quien el mismo acababa de dar
    permiso, y el unico boton que ofrecia era autorizarlo otra vez.

    Lo que hay ahi es lo que esta PENDIENTE de decidir. Decidido, se va.
    """

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="violeta_tg_auth_"))
        self._antes = os.environ.get("VIOLETA_DATA_DIR")
        os.environ["VIOLETA_DATA_DIR"] = str(self.tmp)

    def tearDown(self):
        if self._antes is None:
            os.environ.pop("VIOLETA_DATA_DIR", None)
        else:
            os.environ["VIOLETA_DATA_DIR"] = self._antes
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_el_que_se_autoriza_deja_de_estar_pendiente(self):
        telegram.guardar({"token": "x", "desconocidos": [111, 222]})

        d = telegram.guardar({"permitidos": [111]})

        self.assertEqual(d["desconocidos"], [222])

    def test_los_demas_siguen_pendientes(self):
        """Que no se limpie la lista entera: el otro sigue sin decidir."""
        telegram.guardar({"token": "x", "desconocidos": [111, 222]})

        d = telegram.guardar({"permitidos": [111]})

        self.assertIn(222, d["desconocidos"])

    def test_compara_por_VALOR_no_por_tipo(self):
        """Telegram los manda como numero y la interfaz como texto."""
        telegram.guardar({"token": "x", "desconocidos": [111]})

        d = telegram.guardar({"permitidos": ["111"]})

        self.assertEqual(d["desconocidos"], [])


class EL_CANAL_SE_ENCIENDE_SOLO_AL_ARRANCAR(unittest.TestCase):
    """`activo: true` tiene que significar algo al abrir Violeta.

    ENCONTRADO EL 16 DE OCTUBRE DE 2026, reiniciando el servidor despues de
    dejar Telegram funcionando: volvio con `escuchando: false`. El ajuste se
    guardaba, se leia para pintar el interruptor... y nadie lo obedecia.

    Lo que eso significa en la practica: Alfa reinicia Violeta --o se le
    reinicia el PC-- y le escribe desde el movil durante el resto del dia sin
    que nadie le conteste, porque hay que volver al escritorio a darle a un
    boton. Un canal que se muere en cada arranque no es un canal.

    Va con el mismo interruptor que el motor --`VIOLETA_CALENTAR_MOTOR`, que
    pone `run.py` y nadie mas-- porque importar `server` no puede abrir una
    conexion a internet: las 1.700 pruebas lo importan.
    """

    def fuente(self):
        return (Path(__file__).parent.parent / "server.py").read_text(encoding="utf-8")

    def test_hay_arranque_automatico_del_canal(self):
        s = self.fuente()

        self.assertIn("_encender_canales", s,
                      "nadie enciende los canales al arrancar: Telegram se "
                      "queda mudo despues de cada reinicio")

    def test_y_solo_lo_pide_el_lanzador(self):
        """Importar `server` no puede sacar trafico a internet."""
        s = self.fuente()
        # `target=_encender_canales` es el LANZAMIENTO. A secas, el nombre
        # aparece antes en su propio `def` y la comprobacion salia al reves:
        # es el tercer sitio donde me muerde buscar una definicion creyendo
        # que busco una llamada.
        i = s.find("target=_encender_canales")
        self.assertGreater(i, 0, "nadie lanza el encendido de canales")
        self.assertIn("VIOLETA_CALENTAR_MOTOR", s[max(0, i - 300):i],
                      "se enciende al importar el modulo, no al arrancar")

    def test_respeta_el_interruptor_de_alfa(self):
        """Apagado en Config es apagado. Encenderlo solo seria peor que no
        encenderlo: un canal que vuelve de entre los muertos."""
        from core.canales import telegram as tg
        with patch.object(tg, "ajustes", return_value={"token": "x", "activo": False}):
            import server
            arrancados = []
            with patch.object(server, "_contestar_desde_canal", lambda q, t: ""):
                from core.canales import buscar
                c = buscar("telegram")
                with patch.object(c, "arrancar", lambda f: arrancados.append(1)):
                    server._encender_canales()

        self.assertEqual(arrancados, [])

    def test_se_lanza_DESPUES_de_definir_el_puente(self):
        """El orden no es estetica: es por lo que no funcionaba.

        `_encender_canales` usa `_contestar_desde_canal`, que se define 2.200
        lineas mas abajo. Lanzado arriba, el hilo ganaba la carrera al propio
        import, petaba con un NameError y Violeta arrancaba con Telegram mudo
        --con `activo: true` guardado y el interruptor pintado de encendido--.
        """
        s = self.fuente()

        self.assertGreater(s.find("target=_encender_canales"),
                           s.find("def _contestar_desde_canal"),
                           "se lanza antes de que exista el puente: NameError "
                           "a mitad del import y el canal no abre")

    def test_y_el_fallo_no_se_traga_en_silencio(self):
        """Lo de arriba lo escondio un `except Exception: pass`.

        Un canal que no abre y no dice por que es peor que uno que no existe:
        el interruptor sigue diciendo que esta encendido.
        """
        import server
        from core.canales import buscar
        c = buscar("telegram")

        def revienta(_):
            raise RuntimeError("asi explotaba")

        server._ERRORES_AL_ENCENDER.clear()
        with patch("core.canales.telegram.ajustes",
                   return_value={"token": "x", "activo": True}), \
             patch.object(c, "arrancar", revienta):
            server._encender_canales()

        self.assertTrue(server._ERRORES_AL_ENCENDER)
        self.assertIn("asi explotaba", server._ERRORES_AL_ENCENDER[0])


class MIENTRAS_PIENSA_SE_NOTA_QUE_ESTA_AHI(unittest.TestCase):
    """«Escribiendo...» mientras trabaja. Telegram lo trae de serie.

    ALFA, 16 de octubre de 2026: «no la veo que este trabajando, hasta el
    momento no ha contestado ni la veo trabajando en la aplicacion».

    Y tenia razon en lo que veia: estuvo seis minutos pensando su mensaje
    --medido contra el motor: 5.684 tokens de prompt, 295 segundos solo para
    leerlo-- sin una sola señal. Desde el movil, Violeta pensando y Violeta
    rota se ven EXACTAMENTE IGUAL: nada.

    `sendChatAction` dura cinco segundos en Telegram, asi que hay que
    repetirlo. Se manda cada cuatro y se para en cuanto hay respuesta.
    """

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="violeta_tg_escribe_"))
        self._antes = os.environ.get("VIOLETA_DATA_DIR")
        os.environ["VIOLETA_DATA_DIR"] = str(self.tmp)
        telegram.guardar({"token": "x", "permitidos": [7], "desconocidos": []})
        self.canal = telegram.Telegram()

    def tearDown(self):
        if self._antes is None:
            os.environ.pop("VIOLETA_DATA_DIR", None)
        else:
            os.environ["VIOLETA_DATA_DIR"] = self._antes
        shutil.rmtree(self.tmp, ignore_errors=True)

    def atender(self, tarda=0.0):
        """El parche de `requests.post` VIVE MAS QUE LA LLAMADA, a proposito.

        La primera version lo metia en un `with` dentro de este ayudante, y
        al volver quedaba fuera. Un «escribiendo...» desbocado seguiria
        llamando a la red DE VERDAD y el contador de abajo no lo veria nunca:
        la prueba de que para pasaba sin comprobar nada. Lo cace
        desenchufando el `fin.is_set()` y viendola seguir en verde.
        """
        import time as _t
        self.enviado = []

        def post(url, **kw):
            self.enviado.append((url.rsplit("/", 1)[-1], kw.get("json") or {}))
            return type("R", (), {"json": lambda s: {}, "status_code": 200})()

        parche = patch.object(telegram.requests, "post", side_effect=post)
        parche.start()
        self.addCleanup(parche.stop)
        self.canal._atender(7, "hola", lambda q, t: (_t.sleep(tarda), "ya")[1])
        return [u for u, _ in self.enviado]

    def test_avisa_de_que_esta_trabajando(self):
        self.assertIn("sendChatAction", self.atender(tarda=0.3))

    def test_y_dice_que_esta_ESCRIBIENDO(self):
        self.atender(tarda=0.3)
        accion = [c for u, c in self.enviado if u == "sendChatAction"][0]

        self.assertEqual(accion.get("action"), "typing")
        self.assertEqual(accion.get("chat_id"), 7)

    def test_y_la_respuesta_llega_igual(self):
        self.assertIn("sendMessage", self.atender(tarda=0.3))

    def test_y_deja_de_avisar_cuando_termina(self):
        """Un «escribiendo...» que no para es peor que ninguno: Alfa se queda
        mirando el movil esperando algo que ya llego."""
        import time as _t
        self.atender(tarda=0.1)
        cuantos = len([u for u in self.enviado if u[0] == "sendChatAction"])
        _t.sleep(0.6)

        self.assertEqual(
            len([u for u in self.enviado if u[0] == "sendChatAction"]), cuantos,
            "sigue diciendo que escribe despues de haber contestado")


class UN_FALLO_DICE_QUE_FALLO_Y_DONDE(unittest.TestCase):
    """«(TypeError)» a secas tira lo unico que hacia falta.

    EL CASO — 16 de octubre de 2026. Alfa recibio esto dos veces en el movil:

        Me he encontrado un problema contestando eso. (TypeError)

    Un nombre de excepcion sin mensaje y sin rastro. No dice que linea, ni
    que valor, ni en que parte del camino. Perdimos la tarde mirando el plazo
    de espera --que tambien estaba mal, pero no era esto-- porque el error que
    teniamos delante no decia nada.

    Es el mismo criterio que ya esta escrito en `explicar_fallo_llamacpp`: un
    volcado que no dice que hacer no sirve, pero tragarse el motivo es peor.

    EN EL MOVIL va el tipo y el MENSAJE, que es lo que suele identificar el
    fallo. El rastro entero se guarda donde se pueda leer con calma: en el
    canal, que `/api/canales` ya publica, y en la bitacora.
    """

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="violeta_tg_error_"))
        self._antes = os.environ.get("VIOLETA_DATA_DIR")
        os.environ["VIOLETA_DATA_DIR"] = str(self.tmp)
        telegram.guardar({"token": "x", "permitidos": [7], "desconocidos": []})
        self.canal = telegram.Telegram()
        self.enviado = []

        def post(url, **kw):
            self.enviado.append((url.rsplit("/", 1)[-1], kw.get("json") or {}))
            return type("R", (), {"json": lambda s: {}, "status_code": 200})()

        p = patch.object(telegram.requests, "post", side_effect=post)
        p.start()
        self.addCleanup(p.stop)

    def tearDown(self):
        if self._antes is None:
            os.environ.pop("VIOLETA_DATA_DIR", None)
        else:
            os.environ["VIOLETA_DATA_DIR"] = self._antes
        shutil.rmtree(self.tmp, ignore_errors=True)

    def revienta(self, quien=7):
        def al_llegar(q, t):
            raise TypeError("unsupported operand type(s) for +: 'int' and 'str'")
        self.canal._atender(quien, "dame la lista", al_llegar)
        return "\n".join(str(c.get("text", "")) for u, c in self.enviado
                         if u == "sendMessage")

    def test_le_llega_el_MENSAJE_del_error_no_solo_el_tipo(self):
        dicho = self.revienta()

        self.assertIn("TypeError", dicho)
        self.assertIn("unsupported operand", dicho,
                      "el mensaje del error se tira: es lo que lo identifica")

    def test_y_el_rastro_entero_queda_en_el_canal(self):
        """Para leerlo con calma desde la aplicacion, no en el movil."""
        self.revienta()

        self.assertIn("Traceback", self.canal.estado().get("error", ""))

    def test_pero_el_rastro_NO_se_manda_al_movil(self):
        """Veinte lineas de Python en el telefono no ayudan a nadie."""
        self.assertNotIn("Traceback", self.revienta())

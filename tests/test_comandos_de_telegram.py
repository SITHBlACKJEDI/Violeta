"""Comandos desde el móvil: cambiar de modelo sin levantarse a por el portátil.

PEDIDO POR ALFA — 16 de octubre de 2026, al encender Telegram por fin: «haz
que cuando yo en Telegram ponga un comando para cambiar modelo también se
pueda cambiar».

Tiene sentido y es lo que hace el canal útil de verdad: si está en el sofá y
Violeta va lenta con Ornith, poder pasarse a un `:cloud` desde el teléfono es
la diferencia entre usarla y esperar a mañana.

LAS DOS COSAS QUE NO PUEDEN FALLAR:

1. **Un comando NO es una conversación.** `/modelo` se resuelve aquí, sin
   molestar al modelo. Mandarle «/modelo» a un 35B para que adivine qué
   quería son treinta segundos y una respuesta improvisada.

2. **Cambiar de modelo es una acción, y desde el móvil más.** Sólo responde a
   los `chat_id` autorizados --eso ya lo hacía el canal-- y sólo cambia a
   modelos que EXISTEN. Un nombre inventado dejaría a Violeta muda hasta que
   Alfa volviera al escritorio a arreglarlo, que es justo lo que el comando
   venía a evitar.
"""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.canales.comandos import ES_COMANDO, atender

DISPONIBLES = {"llamacpp": ["ornith-1.5-35b", "qwen3.6-35b-a3b"],
               "ollama_cloud": ["gpt-oss:120b-cloud"]}
PUESTO = {"chat_backend": "llamacpp", "chat_model": "ornith-1.5-35b",
          "agent_backend": "llamacpp", "agent_model": "ornith-1.5-35b"}


class QUE_ES_UN_COMANDO(unittest.TestCase):

    def test_lo_que_empieza_por_barra(self):
        self.assertTrue(ES_COMANDO("/modelo"))
        self.assertTrue(ES_COMANDO("  /ayuda  "))

    def test_y_nada_mas(self):
        """«¿me pones /algo?» es una frase, no un comando: va al chat."""
        self.assertFalse(ES_COMANDO("hola Violeta"))
        self.assertFalse(ES_COMANDO("ponme /modelo en el informe"))
        self.assertFalse(ES_COMANDO(""))
        self.assertFalse(ES_COMANDO(None))


class BaseComandos(unittest.TestCase):

    def responder(self, texto, puesto=None):
        with patch("core.canales.comandos._disponibles", return_value=DISPONIBLES), \
             patch("core.canales.comandos._puesto", return_value=dict(puesto or PUESTO)), \
             patch("core.canales.comandos._poner") as self.poner:
            return atender(texto)


class MODELO_SIN_NADA_DICE_QUE_HAY(BaseComandos):

    def test_dice_cual_esta_puesto(self):
        r = self.responder("/modelo")

        self.assertIn("ornith-1.5-35b", r)

    def test_y_lista_los_que_puede_elegir(self):
        r = self.responder("/modelo")

        self.assertIn("qwen3.6-35b-a3b", r)

    def test_la_nube_se_cuenta_pero_no_se_vuelca(self):
        """Pedia que `gpt-oss:120b-cloud` saliera en la lista, hasta el 16 de
        octubre de 2026. Con el catalogo de Alfa delante --treinta y uno de
        nube contra cuatro locales-- eso llena la pantalla del movil de
        nombres que no pidio y entierra los que usa. Ver LA_LISTA_CABE_EN_UN_MOVIL.
        """
        r = self.responder("/modelo")

        self.assertNotIn("gpt-oss:120b-cloud", r)
        self.assertIn("/modelo nube", r)

    def test_y_no_cambia_nada(self):
        self.responder("/modelo")

        self.poner.assert_not_called()


class MODELO_CON_NOMBRE_LO_CAMBIA(BaseComandos):

    def test_cambia_los_dos_carriles(self):
        """Desde el movil no hay dos desplegables: se cambia lo que se usa."""
        self.responder("/modelo qwen3.6-35b-a3b")

        self.poner.assert_called_once()
        puesto = self.poner.call_args[0][0]
        self.assertEqual(puesto["chat_model"], "qwen3.6-35b-a3b")
        self.assertEqual(puesto["agent_model"], "qwen3.6-35b-a3b")

    def test_y_le_pone_el_motor_que_lo_sirve(self):
        """Un par imposible --motor de nube con modelo local-- es lo que tuvo
        a Alfa sin chat una semana en octubre. Desde el movil, peor."""
        self.responder("/modelo gpt-oss:120b-cloud")

        puesto = self.poner.call_args[0][0]
        self.assertEqual(puesto["chat_backend"], "ollama_cloud")

    def test_y_lo_confirma_por_su_nombre(self):
        r = self.responder("/modelo qwen3.6-35b-a3b")

        self.assertIn("qwen3.6-35b-a3b", r)

    def test_vale_un_trozo_del_nombre(self):
        """En el movil se escribe con el pulgar. «/modelo qwen3.6» basta si no
        hay duda."""
        self.responder("/modelo qwen3.6")

        self.assertEqual(self.poner.call_args[0][0]["chat_model"], "qwen3.6-35b-a3b")

    def test_pero_si_hay_DUDA_no_elige_por_su_cuenta(self):
        r = self.responder("/modelo 35b")   # encaja con dos

        self.poner.assert_not_called()
        self.assertIn("ornith-1.5-35b", r)
        self.assertIn("qwen3.6-35b-a3b", r)


class UN_MODELO_QUE_NO_EXISTE_NO_SE_PONE(BaseComandos):
    """Dejaria a Violeta muda hasta que Alfa volviera al escritorio, que es
    justo lo que el comando venia a evitar."""

    def test_no_se_cambia(self):
        self.responder("/modelo gpt-5-turbo-maximo")

        self.poner.assert_not_called()

    def test_y_se_le_dice_cuales_hay(self):
        r = self.responder("/modelo gpt-5-turbo-maximo")

        self.assertIn("ornith-1.5-35b", r)


class LOS_DEMAS_COMANDOS(BaseComandos):

    def test_ayuda_los_lista(self):
        r = self.responder("/ayuda").lower()

        self.assertIn("/modelo", r)
        self.assertIn("/estado", r)

    def test_estado_dice_el_modelo(self):
        self.assertIn("ornith-1.5-35b", self.responder("/estado"))

    def test_uno_que_no_existe_no_se_traga_en_silencio(self):
        """Si no se dijera, Alfa creeria que Violeta esta pensando."""
        r = self.responder("/bailar").lower()

        self.assertIn("/ayuda", r)


if __name__ == "__main__":
    unittest.main(verbosity=2)


class EL_CANAL_LOS_ATIENDE(unittest.TestCase):
    """Que esten enchufados al puente de Telegram, no solo escritos.

    Van trece veces la pieza construida y sin conectar. Y hoy casi va la
    catorce: `_disponibles()` llamaba a un `agente_global()` QUE NO EXISTE --me
    lo invente-- y las pruebas de arriba lo parchean, asi que ninguna lo cazo.
    Salio ejecutandolo de verdad contra el servidor en marcha.
    """

    def fuente(self):
        return (Path(__file__).parent.parent / "server.py").read_text(encoding="utf-8")

    def test_el_puente_mira_si_es_comando_ANTES_de_ir_al_modelo(self):
        s = self.fuente()
        i = s.find("def _contestar_desde_canal")
        self.assertGreater(i, 0, "ha cambiado el puente de los canales")
        # LA FUNCION ENTERA, no una ventana de N caracteres. Esto media 1.400
        # y el 16 de octubre de 2026 se quedo corto al crecer el puente: la
        # llamada al modelo salio de la ventana y la prueba fallo acusando de
        # algo que no habia pasado. Un numero asi caduca solo.
        fin = s.find("\ndef ", i + 1)
        trozo = s[i:fin if fin > 0 else len(s)]

        self.assertIn("ES_COMANDO", trozo,
                      "los comandos van al modelo: treinta segundos para nada")
        # `r = agent.chat(` es la LLAMADA. A secas, «agent.chat» aparece antes
        # en el docstring de la funcion y la comprobacion salia al reves.
        self.assertLess(trozo.find("ES_COMANDO"), trozo.find("r = agent.chat("),
                        "primero pregunta al modelo y luego mira si era comando")


class LO_QUE_PIDE_DE_VERDAD_EXISTE(unittest.TestCase):
    """Sin parchear nada. Es lo unico que caza un nombre inventado."""

    def test_disponibles_no_revienta_y_trae_motores(self):
        from core.canales.comandos import _disponibles
        d = _disponibles()

        self.assertIsInstance(d, dict)
        # Con el servidor importable tiene que traer los motores registrados;
        # si algun dia no lo es, devuelve {} y el comando lo dice, no explota.
        if d:
            self.assertIn("llamacpp", d)

    def test_puesto_trae_el_par_del_chat(self):
        from core.canales.comandos import _puesto
        p = _puesto()

        self.assertIn("chat_model", p)
        self.assertIn("chat_backend", p)


# ---------------------------------------------------------------------------
# LO QUE SALIO AL EJECUTARLO DE VERDAD — 16 de octubre de 2026
#
# Las pruebas de arriba usan un catalogo de tres modelos. El de Alfa tiene
# cuarenta y uno, y con el delante salieron tres cosas que ninguna cazaba:
#
#   /modelo ornith  -> «me encaja con varios»: Ollama tiene ornith:latest y
#                      ornith-1.5:35b ademas del de llama.cpp. Escribir el
#                      nombre entero con el pulgar es justo lo que el atajo
#                      venia a evitar.
#   /modelo         -> cuarenta y un nombres de golpe en la pantalla del movil,
#                      treinta de ellos de nube.
#
# Y la tercera es suya, del mismo dia: «el ollama cloud dejalo para cuando yo
# lo seleccione en el selector». Si la nube ocupa tres cuartos de la lista,
# el predeterminado deja de parecerlo.
# ---------------------------------------------------------------------------

GRANDE = {
    "llamacpp": ["ornith-1.5-35b", "qwen3.6-35b-a3b", "qwen3.8-distill"],
    "ollama_local": ["ornith-1.5:35b", "ornith:latest", "qwen3.5:9b"],
    "ollama_cloud": ["glm-5.2:cloud", "deepseek-v4-pro:cloud", "kimi-k3:cloud"],
}


class BaseGrande(BaseComandos):

    def responder(self, texto, puesto=None):
        with patch("core.canales.comandos._disponibles", return_value=GRANDE), \
             patch("core.canales.comandos._puesto", return_value=dict(puesto or PUESTO)), \
             patch("core.canales.comandos._poner") as self.poner:
            return atender(texto)


class CUANDO_EL_MISMO_NOMBRE_ESTA_EN_VARIOS_MOTORES(BaseGrande):
    """Manda lo local, y dentro de lo local el motor que Violeta prefiere.

    Es el mismo orden que ya usa `cerebro._MOTORES` para los modelos huerfanos
    --local primero, la nube la ultima-- y se reutiliza a proposito: dos
    ordenes de preferencia distintos en el mismo programa acaban
    contradiciendose el dia que alguien toca uno.
    """

    def test_ornith_a_secas_coge_el_de_llamacpp(self):
        self.responder("/modelo ornith")

        self.poner.assert_called_once()
        puesto = self.poner.call_args[0][0]
        self.assertEqual(puesto["chat_model"], "ornith-1.5-35b")
        self.assertEqual(puesto["chat_backend"], "llamacpp")

    def test_pero_si_la_DUDA_esta_dentro_del_mismo_motor_sigue_preguntando(self):
        """«qwen3» son dos de llama.cpp: ahi no hay nada que desempatar."""
        r = self.responder("/modelo qwen3")

        self.poner.assert_not_called()
        self.assertIn("qwen3.6-35b-a3b", r)
        self.assertIn("qwen3.8-distill", r)

    def test_un_nombre_de_nube_ENTERO_sigue_valiendo(self):
        """Desempatar a favor de lo local no es prohibir la nube: si la pide
        por su nombre, se le pone."""
        self.responder("/modelo glm-5.2:cloud")

        self.assertEqual(self.poner.call_args[0][0]["chat_backend"], "ollama_cloud")


class LA_LISTA_CABE_EN_UN_MOVIL(BaseGrande):

    def test_lo_local_sale_entero(self):
        r = self.responder("/modelo")

        self.assertIn("ornith-1.5-35b", r)
        self.assertIn("qwen3.5:9b", r)

    def test_la_nube_NO_se_desparrama(self):
        """Treinta nombres que Alfa no pidio, en la pantalla del telefono."""
        r = self.responder("/modelo")

        self.assertNotIn("deepseek-v4-pro:cloud", r)

    def test_pero_se_DICE_que_esta_ahi_y_como_verla(self):
        """Esconderla sin decirlo seria hacerla desaparecer, y es suya."""
        r = self.responder("/modelo")

        self.assertIn("3", r)              # cuantas hay
        self.assertIn("/modelo nube", r)

    def test_y_pidiendola_sale(self):
        r = self.responder("/modelo nube")

        self.assertIn("deepseek-v4-pro:cloud", r)
        self.poner.assert_not_called()


# ---------------------------------------------------------------------------
# LOS QUE NO TIENEN QUE PASAR POR EL MODELO — 16 de octubre de 2026.
#
# La lista de tareas tardo 192 SEGUNDOS medidos, y es un dato que esta en
# disco. Preguntarselo a un 35B para que lo lea y lo reescriba paga tres
# minutos por algo que se contesta en milisegundos.
#
# Y `/parar`: hoy un turno largo no se puede cortar desde el movil. Si se
# lanza a algo de diez minutos, Alfa espera o se va al escritorio.
# ---------------------------------------------------------------------------

class PARAR(BaseComandos):

    def test_existe_y_lo_dice(self):
        with patch("core.canales.comandos._parar", return_value=True):
            r = self.responder("/parar").lower()

        self.assertTrue("par" in r or "cort" in r)

    def test_si_no_habia_nada_corriendo_lo_dice_tambien(self):
        """Callarlo deja a Alfa sin saber si llego a tiempo."""
        with patch("core.canales.comandos._parar", return_value=False):
            r = self.responder("/parar").lower()

        self.assertIn("no", r)


class TAREAS_Y_HOY_SALEN_DEL_DISCO(BaseComandos):

    TABLERO = {"vista": "pendientes", "total": 2,
               "cuentas": {"todas": 5, "pendientes": 2, "hechas": 3},
               # COMO SON DE VERDAD, leido del tablero de Alfa: el campo
               # es `texto`, no `titulo`, y los estados son los suyos. Lo
               # escribi inventado y la prueba lo dio por bueno: al
               # ejecutarlo salieron 25 «(sin titulo)» seguidos. Un dato de
               # prueba inventado prueba la invencion.
               "tareas": [{"texto": "Definir eval suites", "estado": "por_hacer",
                           "hecha": False, "fijada": False},
                          {"texto": "Spec de LAYA", "estado": "en_curso",
                           "hecha": False, "fijada": False}]}

    def pedir(self, cual):
        with patch("core.canales.comandos._tablero", return_value=self.TABLERO):
            return self.responder(cual)

    def test_tareas_las_enseña(self):
        r = self.pedir("/tareas")

        self.assertIn("Definir eval suites", r)
        self.assertIn("Spec de LAYA", r)

    def test_y_dice_cuantas_hay_EN_TOTAL(self):
        """«te enseño 2» sin decir de cuantas es media verdad."""
        r = self.pedir("/tareas")

        self.assertIn("2", r)

    def test_hoy_pide_la_vista_de_hoy(self):
        with patch("core.canales.comandos._tablero") as t:
            t.return_value = self.TABLERO
            self.responder("/hoy")

        self.assertEqual(t.call_args.args[0] if t.call_args.args else
                         t.call_args.kwargs.get("solo"), "hoy")

    def test_NO_molestan_al_modelo(self):
        """Es el motivo entero de que existan: 192 segundos medidos."""
        with patch("core.canales.comandos._tablero", return_value=self.TABLERO):
            self.assertNotIn("[AGENTE]", self.responder("/tareas"))


class LA_AYUDA_LOS_LISTA_TODOS(BaseComandos):
    """Un comando que existe y no sale en /ayuda no existe para Alfa."""

    def test_estan_los_nuevos(self):
        r = self.responder("/ayuda").lower()

        for c in ("/parar", "/tareas", "/hoy"):
            self.assertIn(c, r, f"falta {c} en la ayuda")

"""Aprobar desde Telegram, que hoy no se puede de ninguna manera.

ALFA, 16 de octubre de 2026: «confirmame lo de las aprobaciones... cuando me
dices que necesitas autorizacion es como que tengo que autorizar en el modo
agente en la aplicacion pero como estamos usando el chat no podemos visualizar
autorizaciones... o solo necesitas la palabra aprobado aca en el chat?».

La respuesta era NO. Escribio «Aprobado» y no paso nada, y no podia pasar: la
aprobacion solo existia como BOTON en el panel del modo agente, y solo para
tareas lanzadas desde ahi. Desde el chat --ni en la aplicacion ni en el
movil-- no habia por donde.

Lo que costaba: 17 de las 43 herramientas quedaban muertas desde el telefono.
Violeta anunciaba «las he lanzado al sistema de tareas», se paraba a pedir
permiso, y ahi moria el turno. Dos veces en una conversacion.

LAS REGLAS, y ninguna es decoracion:

1. **Se aprueba lo que se pidio, no lo que haya.** El permiso guarda QUE paso
   estaba esperando. Si llega un «si» y no hay nada pendiente, no se ejecuta
   nada: un «si» suelto de otra conversacion no puede disparar un shell_run.

2. **Caduca.** Un permiso que vive para siempre es una mina: Alfa escribe «si»
   tres horas despues pensando en otra cosa y se ejecuta lo de antes.

3. **Un solo uso.** Aprobar una vez no deja la puerta abierta.

4. **Por chat_id.** Lo que aprueba Alfa es de Alfa. Nunca una lista global.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.canales import permisos  # noqa: E402


class Base(unittest.TestCase):

    def setUp(self):
        permisos.olvidar_todo()

    def tearDown(self):
        permisos.olvidar_todo()


class QUE_CUENTA_COMO_UN_SI(unittest.TestCase):

    def test_las_formas_de_decir_que_si(self):
        for s in ("si", "sí", "SI", "  sí  ", "ok", "dale", "aprobado",
                  "adelante", "vale", "hazlo"):
            self.assertTrue(permisos.ES_SI(s), f"«{s}» deberia valer")

    def test_y_las_de_decir_que_no(self):
        for s in ("no", "NO", "para", "cancela", "mejor no"):
            self.assertTrue(permisos.ES_NO(s), f"«{s}» deberia ser un no")

    def test_una_frase_que_EMPIEZA_por_si_no_es_un_si(self):
        """«si puedes, mira el informe» es una peticion, no un permiso.
        Ejecutar un borrado por eso seria indefendible."""
        self.assertFalse(permisos.ES_SI("si puedes mira el informe"))
        self.assertFalse(permisos.ES_SI("sí, pero antes dime que vas a borrar"))


class EL_PERMISO_SE_GUARDA_Y_SE_GASTA(Base):

    PASO = {"action": "tareas_crear", "args": {"titulo": "x"}}

    def test_sin_nada_pendiente_un_SI_no_ejecuta_nada(self):
        """Un «si» suelto de otra conversacion no puede disparar un shell."""
        self.assertIsNone(permisos.cobrar(7, "si"))

    def test_lo_pendiente_se_recupera_con_un_si(self):
        permisos.anotar(7, self.PASO, "crear 3 tareas")

        p = permisos.cobrar(7, "sí")

        self.assertEqual(p["paso"], self.PASO)

    def test_y_se_gasta_de_un_solo_uso(self):
        permisos.anotar(7, self.PASO, "crear 3 tareas")
        permisos.cobrar(7, "si")

        self.assertIsNone(permisos.cobrar(7, "si"),
                          "aprobar una vez deja la puerta abierta")

    def test_un_NO_lo_tira_sin_ejecutar(self):
        permisos.anotar(7, self.PASO, "crear 3 tareas")

        self.assertIsNone(permisos.cobrar(7, "no"))
        self.assertIsNone(permisos.cobrar(7, "si"),
                          "despues de decir que no, un si lo resucita")

    def test_ES_DE_QUIEN_LO_PIDIO(self):
        """Lo que aprueba Alfa es de Alfa."""
        permisos.anotar(7, self.PASO, "crear 3 tareas")

        self.assertIsNone(permisos.cobrar(99, "si"))
        self.assertIsNotNone(permisos.cobrar(7, "si"))

    def test_CADUCA(self):
        """Un «si» tres horas despues, pensando en otra cosa, no ejecuta lo
        de antes."""
        permisos.anotar(7, self.PASO, "crear 3 tareas",
                        ahora=1000.0)

        self.assertIsNone(permisos.cobrar(7, "si",
                                          ahora=1000.0 + permisos.VIGENCIA + 1))

    def test_pero_dentro_de_plazo_vale(self):
        permisos.anotar(7, self.PASO, "crear 3 tareas", ahora=1000.0)

        self.assertIsNotNone(permisos.cobrar(7, "si", ahora=1000.0 + 30))

    def test_uno_nuevo_sustituye_al_viejo(self):
        """Si Violeta vuelve a pedir permiso, lo que se aprueba es lo ULTIMO
        que pidio, no lo que quedo colgando de hace diez minutos."""
        permisos.anotar(7, {"action": "shell_run"}, "borrar algo")
        permisos.anotar(7, self.PASO, "crear 3 tareas")

        self.assertEqual(permisos.cobrar(7, "si")["paso"]["action"], "tareas_crear")

    def test_se_guarda_QUE_era_en_palabras(self):
        """Para poder recordarselo: «¿apruebo QUE?»."""
        permisos.anotar(7, self.PASO, "crear 3 tareas")

        self.assertEqual(permisos.pendiente(7)["que"], "crear 3 tareas")


if __name__ == "__main__":
    unittest.main(verbosity=2)


class EL_PUENTE_LO_USA(Base):
    """Van quince veces la pieza construida y sin enchufar. Esta no."""

    PASO = {"action": "tareas_crear", "args": {"titulo": "evals"}}

    def contestar(self, texto, quien=7, **kw):
        import server
        from unittest.mock import patch
        with patch.object(server.agent, "chat", **kw) as self.chat:
            return server._contestar_desde_canal(quien, texto)

    def test_cuando_el_agente_pide_permiso_QUEDA_ANOTADO(self):
        self.contestar("crea las tareas", return_value={
            "success": True, "content": "Voy a crearlas.",
            "agent_status": "needs_confirm", "agent_pending_step": self.PASO})

        p = permisos.pendiente(7)
        self.assertIsNotNone(p, "pide permiso y no guarda de que: el «si» de "
                                "Alfa no tendria a que agarrarse")
        self.assertEqual(p["paso"], self.PASO)

    def test_y_se_le_DICE_como_aprobarlo(self):
        r = self.contestar("crea las tareas", return_value={
            "success": True, "content": "Voy a crearlas.",
            "agent_status": "needs_confirm", "agent_pending_step": self.PASO})

        self.assertIn("sí", r.lower(), "no le dice que conteste «si»")

    def test_un_SI_despues_EJECUTA_el_paso_guardado(self):
        self.contestar("crea las tareas", return_value={
            "success": True, "content": "Voy.",
            "agent_status": "needs_confirm", "agent_pending_step": self.PASO})

        self.contestar("sí", return_value={"success": True, "content": "Hecho."})

        # El segundo turno tiene que llevar el paso aprobado, no ser un
        # mensaje de chat normal que el modelo interprete otra vez.
        self.assertEqual(self.chat.call_args.kwargs.get("approved_step"), self.PASO)

    def test_y_el_SI_no_se_le_manda_al_modelo_como_conversacion(self):
        """Mandarle «si» a un 35B para que adivine son minutos y una
        respuesta improvisada sobre algo que este codigo sabe de cierto."""
        self.contestar("crea las tareas", return_value={
            "success": True, "content": "Voy.",
            "agent_status": "needs_confirm", "agent_pending_step": self.PASO})

        self.contestar("sí", return_value={"success": True, "content": "Hecho."})

        self.assertNotEqual(self.chat.call_args.args[0] if self.chat.call_args.args
                            else "", "sí")

    def test_un_SI_SIN_NADA_PENDIENTE_va_al_chat_normal(self):
        """«si» puede ser una respuesta a otra cosa. Sin permiso esperando,
        es conversacion y punto."""
        self.contestar("sí", return_value={"success": True, "content": "¿Sí qué?"})

        self.assertIsNone(self.chat.call_args.kwargs.get("approved_step"))

    def test_un_NO_lo_cancela_sin_molestar_al_modelo(self):
        self.contestar("crea las tareas", return_value={
            "success": True, "content": "Voy.",
            "agent_status": "needs_confirm", "agent_pending_step": self.PASO})

        r = self.contestar("no", return_value={"success": True, "content": "x"})

        self.assertIsNone(permisos.pendiente(7))
        self.assertIn("no lo hago", r.lower())

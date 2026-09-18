# -*- coding: utf-8 -*-
"""El motor, encendido cuando se le va a hablar.

Alfa, 16 de septiembre de 2026. Encendió el ordenador, abrió Violeta, preguntó
algo, y leyó esto:

    [error de conexión con llama.cpp: HTTPConnectionPool(host='127.0.0.1',
     port=8080): Max retries exceeded ... [WinError 10061] No se puede
     establecer una conexión ya que el equipo de destino denegó expresamente
     dicha conexión]

No estaba rota. **llama-server no estaba encendido, y nadie lo encendía.**

`exclusivo.cambiar_a()` sí arranca el motor, y lo hace bien. Pero sólo la llama
el selector de modelos — o sea, sólo cuando Alfa CAMBIA de modelo. Si el modelo
ya estaba elegido desde ayer, no se cambia nada, no arranca nadie, y el primer
mensaje pega contra un puerto vacío.

Es el mismo patrón que ya salió ocho veces en este proyecto: **la pieza está
construida y no está enchufada.**

Dos caminos llegaban al mismo sitio, y los dos se prueban aquí:

  · arrancar el ordenador — la elección guardada dice llamacpp, el proceso no
    existe.
  · salir del reposo — `dormir()` MATA llama-server, y `despertar()` sólo
    quitaba la bandera.
"""
import sys
import unittest
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))


class Asegurar(unittest.TestCase):
    """`exclusivo.asegurar()`: vivo antes de hablarle."""

    def test_si_ya_esta_vivo_NO_arranca_nada(self):
        # Se llama antes de cada peticion: el caso normal tiene que ser barato
        # y, sobre todo, no puede relanzar el motor cada vez.
        from core import exclusivo
        # Responde Y es el nuestro (17-sep: un llama-server ajeno en el 8080
        # tambien responde, y ese no cuenta).
        with mock.patch("core.motores._responde", return_value=True), \
             mock.patch("core.motores.es_nuestro", return_value=True), \
             mock.patch("core.motores.arrancar") as arr:
            r = exclusivo.asegurar("llamacpp")
        self.assertTrue(r["success"])
        self.assertTrue(r.get("ya_estaba"))
        arr.assert_not_called()

    def test_si_esta_muerto_lo_ARRANCA(self):
        # Lo que faltaba el 16 de septiembre.
        from core import exclusivo
        vivo = [False]

        def responde(url, timeout=3):
            return vivo[0]

        def arrancar(clave):
            vivo[0] = True
            return {"success": True, "ya_estaba": False}

        with mock.patch("core.motores._responde", side_effect=responde), \
             mock.patch("core.motores.arrancar", side_effect=arrancar):
            r = exclusivo.asegurar("llamacpp")
        self.assertTrue(r["success"], r)
        self.assertTrue(r.get("arrancado"))

    def test_con_OLLAMA_no_hace_nada(self):
        # Ollama es un servicio de Windows y carga en la primera peticion.
        # Meterse aqui seria arrancar algo que ya esta.
        from core import exclusivo
        with mock.patch("core.motores.arrancar") as arr:
            r = exclusivo.asegurar("ollama_local")
        self.assertTrue(r["success"])
        arr.assert_not_called()

    def test_si_no_arranca_lo_dice_y_no_miente(self):
        from core import exclusivo
        with mock.patch("core.motores._responde", return_value=False), \
             mock.patch("core.motores.arrancar",
                        return_value={"success": False, "error": "No encuentro el ejecutable"}):
            r = exclusivo.asegurar("llamacpp")
        self.assertFalse(r["success"])
        self.assertIn("ejecutable", r["error"])

    def test_hay_un_candado(self):
        # El chat y Telegram pueden pedir a la vez, y dos `arrancar`
        # simultaneos son dos llama-server peleandose por el puerto 8080.
        #
        # Montar la carrera de verdad seria caro y fragil. Lo que importa
        # comprobar es que la seccion critica esta protegida y que la
        # comprobacion se REPITE dentro del candado: sin esa segunda mirada, el
        # que esperaba arranca igual justo despues del que ya arranco.
        fuente = (RAIZ / "core" / "exclusivo.py").read_text(encoding="utf-8")
        i = fuente.index("def asegurar(")
        bloque = fuente[i:i + 2000]
        self.assertIn("with LOCK:", bloque)
        self.assertEqual(bloque.count("_responde(url"), 2,
                         "no se vuelve a mirar dentro del candado")


class ElBackendLoHereda(unittest.TestCase):
    """Va en el backend y no en los endpoints, y esto es deliberado.

    El candado del reposo se puso tres veces en tres endpoints y se colo dos
    veces igual. Aqui lo heredan el chat, el modo agente, Telegram y lo que
    venga despues, sin que nadie tenga que acordarse.
    """

    def setUp(self):
        self.js = (RAIZ / "backends" / "llamacpp_backend.py").read_text(encoding="utf-8")

    def test_el_metodo_existe(self):
        self.assertIn("def _asegurar_motor", self.js)

    def test_los_TRES_caminos_lo_llaman(self):
        for entrada in ("def generate_stream", "def generate(",
                        "def generate_with_tools"):
            i = self.js.index(entrada)
            self.assertIn("_asegurar_motor", self.js[i:i + 1100], entrada)

    def test_el_agente_tambien_respeta_el_reposo(self):
        # `generate_with_tools` no tenia el candado: era el tercer sitio por
        # donde el modo agente podia cargar un modelo con Violeta dormida.
        i = self.js.index("def generate_with_tools")
        self.assertIn("_en_reposo", self.js[i:i + 1100])

    def test_el_error_que_lee_alfa_esta_en_CASTELLANO(self):
        i = self.js.index("def _asegurar_motor")
        bloque = self.js[i:i + 1400]
        # Solo el CODIGO: la explicacion de por que cita el `WinError 10061`
        # de Alfa a proposito, y esta prueba lo cazo en su propio comentario.
        codigo = bloque.split('"""')[2]
        self.assertIn("no está en marcha", codigo)
        self.assertNotIn("WinError", codigo)
        self.assertIn("panel de Motores", codigo, "dice que falla y no dice qué hacer")

    def test_un_motor_APAGADO_no_se_recuerda_como_incompatible(self):
        # `_supports_chat_endpoint` cacheaba el fallo: si la primera consulta
        # caia con el servidor apagado, se guardaba `False` y arrancarlo
        # despues no servia de nada hasta reiniciar Violeta.
        i = self.js.index("def _supports_chat_endpoint")
        bloque = self.js[i:i + 700]
        self.assertNotIn("self._supports_chat = False", bloque)


class Despertar(unittest.TestCase):
    """Despertar devuelve lo que el reposo se llevó."""

    def test_vuelve_a_arrancar_los_motores_que_paro(self):
        from core import reposo
        with mock.patch("core.reposo._guardar"), \
             mock.patch("core.reposo.memoria", return_value={}), \
             mock.patch("core.reposo.cargados", return_value=[]), \
             mock.patch("core.motores.listar", return_value={"llamacpp": {}}), \
             mock.patch("core.motores.arrancar",
                        return_value={"success": True, "ya_estaba": False}) as arr:
            r = reposo.despertar()
        arr.assert_called_once_with("llamacpp")
        self.assertEqual(r["motores_arrancados"], ["llamacpp"])

    def test_pero_despertar_NUNCA_falla_por_eso(self):
        # Que no arranque un motor es molesto. Quedarse dormida sin poder
        # despertar es estar rota.
        from core import reposo
        with mock.patch("core.reposo._guardar"), \
             mock.patch("core.reposo.memoria", return_value={}), \
             mock.patch("core.reposo.cargados", return_value=[]), \
             mock.patch("core.motores.listar", side_effect=RuntimeError("boom")):
            r = reposo.despertar()
        self.assertTrue(r["success"])
        self.assertFalse(r["dormida"])


if __name__ == "__main__":
    unittest.main()

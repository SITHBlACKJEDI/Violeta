"""llama.cpp en modo router: varios modelos, un solo servidor.

Hasta el 2026-09-06, `data/motores.json` declaraba UN MODELO POR MOTOR (`-m
archivo.gguf`), y los dos que tenía Alfa compartían el puerto 8080 con un
aviso que decía «para el otro antes». Elegir modelo significaba parar un
servidor de 20 GB y levantar otro.

Su build de llama.cpp (0.3.0-dev, build 10621) trae un router:
`--models-preset` lista varios modelos, cada uno con sus banderas, y carga el
que se le pida. Comprobado ese día contra el binario real: arranca en menos de
un segundo con CERO modelos dentro (la VRAM no se movió de 1,3 GB), lista los
tres, y `status.value` dice cuál está cargado.

Aquí se prueba lo que Violeta tiene que entender de eso, y sobre todo lo que
el router ROMPIÓ y hubo que arreglar: lanza un proceso hijo por modelo, y si
el padre se muere el hijo se queda con los 20 GB dentro.
"""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

from core import motores  # noqa: E402

INI = """; comentario
[qwen3.6-35b-a3b]
model = C:/modelos/Qwen3.6-35B-A3B.gguf
ctx-size = 32768
n-cpu-moe = 36
flash-attn = on

[ornith-1.5-35b]
model = C:/modelos/Ornith-1.5-35B.gguf
ctx-size = 32768
n-cpu-moe = 36

[qwen3-coder-next]
model = C:/modelos/Coder-Next.gguf
ctx-size = 16384
n-cpu-moe = 46
"""


def config_router(ruta_ini):
    return {"llamacpp": {
        "nombre": "llama.cpp",
        "ejecutable": "C:/falso/llama-server.exe",
        "args": ["--models-preset", str(ruta_ini), "--models-max", "1",
                 "--host", "127.0.0.1", "--port", "8080"],
        "salud": "http://127.0.0.1:8080/v1/models",
        "puerto": 8080,
        "aviso": "Carga el que le pidas.",
    }}


CONFIG_VIEJO = {"llamacpp": {
    "nombre": "Qwen3.6 (clasico)",
    "ejecutable": "C:/falso/llama-server.exe",
    "args": ["-m", "C:/modelos/Qwen3.6.gguf", "-c", "32768",
             "--alias", "qwen3.6-35b-a3b"],
    "salud": "http://127.0.0.1:8080/v1/models",
    "puerto": 8080,
}}


class BaseRouter(unittest.TestCase):

    def setUp(self):
        self.ini = Path(__file__).parent / "_presets_prueba.ini"
        self.ini.write_text(INI, encoding="utf-8")
        self.p = patch.object(motores, "_config", lambda: config_router(self.ini))
        self.p.start()

    def tearDown(self):
        self.p.stop()
        self.ini.unlink(missing_ok=True)


class TestLeerLosPresets(BaseRouter):

    def test_los_tres_modelos_son_elegibles_con_el_motor_apagado(self):
        """Es la razón de ser del modo router para Violeta: el selector se
        llena sin que haya nada encendido."""
        self.assertEqual(motores.modelos_declarados(),
                         {"qwen3.6-35b-a3b": "llamacpp",
                          "ornith-1.5-35b": "llamacpp",
                          "qwen3-coder-next": "llamacpp"})

    def test_cada_modelo_lleva_SU_ventana(self):
        """Un solo `-c` para todos era la forma vieja. Aquí cada uno tiene la
        suya, y la del Coder-Next es más corta a propósito."""
        self.assertEqual(motores.contexto_declarado("qwen3.6-35b-a3b"), 32768)
        self.assertEqual(motores.contexto_declarado("qwen3-coder-next"), 16384)

    def test_un_modelo_que_no_esta_en_el_ini_no_existe(self):
        self.assertEqual(motores.contexto_declarado("inventado"), 0)
        self.assertNotIn("inventado", motores.modelos_declarados())

    def test_LAS_RUTAS_NO_SALEN_DE_AQUI(self):
        """El INI contiene rutas absolutas a los .gguf. `listar()` alimenta la
        interfaz, o sea que va por HTTP: solo pueden salir los nombres.
        Ver la cabecera de motores.py."""
        publico = motores.listar()["llamacpp"]
        self.assertEqual(sorted(publico["modelos"]),
                         ["ornith-1.5-35b", "qwen3-coder-next", "qwen3.6-35b-a3b"])
        texto = repr(publico)
        self.assertNotIn(".gguf", texto)
        self.assertNotIn("modelos/", texto)
        self.assertNotIn("ejecutable", publico)
        self.assertNotIn("args", publico)

    def test_un_ini_que_no_existe_no_tumba_nada(self):
        with patch.object(motores, "_config",
                          lambda: config_router("C:/no/existe/x.ini")):
            self.assertEqual(motores.modelos_declarados(), {})
            self.assertEqual(motores.listar()["llamacpp"]["modelos"], [])

    def test_un_ini_roto_no_tumba_nada(self):
        self.ini.write_text("esto no es un INI [[[", encoding="utf-8")
        self.assertEqual(motores.modelos_declarados(), {})


class TestSigueValiendoLaFormaVIEJA(unittest.TestCase):
    """Un usuario puede tener su motores.json con `-m` y `--alias`. No se le
    puede romper la configuración por cambiar la nuestra."""

    def setUp(self):
        self.p = patch.object(motores, "_config", lambda: CONFIG_VIEJO)
        self.p.start()

    def tearDown(self):
        self.p.stop()

    def test_el_alias_sigue_siendo_un_modelo_elegible(self):
        self.assertEqual(motores.modelos_declarados(),
                         {"qwen3.6-35b-a3b": "llamacpp"})

    def test_la_ventana_sigue_saliendo_de_la_bandera_c(self):
        self.assertEqual(motores.contexto_declarado("qwen3.6-35b-a3b"), 32768)


class TestHuerfanos(unittest.TestCase):
    """Lo que el router rompió.

    `llama-server --models-preset` no carga el modelo en sí mismo: levanta
    OTRO llama-server con las banderas de ese modelo. El 2026-09-06 el padre
    se murió por presión de memoria y `parar()` informó de «llama.cpp parado»
    mientras quedaba un hijo con 9,6 GB de RAM y 6,8 GB de la tarjeta.
    """

    ARBOL = [(100, 1),       # el router, hijo del shell (vivo)
             (200, 100),     # su hijo, con el modelo dentro
             (300, 999)]     # huérfano: su padre ya no existe

    def test_solo_es_huerfano_el_que_perdio_a_su_padre(self):
        with patch.object(motores, "_arbol", return_value=self.ARBOL), \
             patch.object(motores, "_existe", lambda pid: pid in (1, 100, 200, 300)):
            self.assertEqual(motores._huerfanos("llama-server.exe"), [300])

    def test_un_hijo_con_padre_vivo_NO_SE_TOCA(self):
        """El hijo que sostiene el modelo del router que está funcionando es
        justo el que no hay que matar."""
        with patch.object(motores, "_arbol", return_value=self.ARBOL), \
             patch.object(motores, "_existe", lambda pid: pid in (1, 100, 200, 300)):
            self.assertNotIn(200, motores._huerfanos("llama-server.exe"))

    def test_sin_procesos_no_hay_huerfanos(self):
        with patch.object(motores, "_arbol", return_value=[]):
            self.assertEqual(motores._huerfanos("llama-server.exe"), [])

    def test_parar_barre_los_sueltos_y_LO_DICE(self):
        """Que se cuente. Un `parar()` que libera 9 GB en silencio y otro que
        no libera nada se veían exactamente igual."""
        imagenes = iter(["llama-server.exe"] + [""] * 12)
        with patch.object(motores, "_config", lambda: CONFIG_VIEJO), \
             patch.object(motores, "_responde", return_value=True), \
             patch.object(motores, "_pid_en_puerto", return_value=1234), \
             patch.object(motores, "_imagen_de", lambda pid: next(imagenes)), \
             patch.object(motores, "_huerfanos", return_value=[777]), \
             patch("subprocess.run") as correr:
            r = motores.parar("llamacpp")
        self.assertTrue(r["success"], r)
        self.assertEqual(r["huerfanos"], [777])
        self.assertIn("suelto", r["mensaje"])
        muertos = [c[0][0] for c in correr.call_args_list
                   if c[0] and str(c[0][0][0]).lower() in ("taskkill", "kill")]
        self.assertEqual(len(muertos), 2, "el motor y el suelto")
        self.assertIn("777", " ".join(muertos[1]))


class TestLaFichaPreguntaPORELMODELO(unittest.TestCase):
    """En modo router, `/props` a secas contesta con los datos DEL ROUTER.

    Visto en la interfaz el 2026-09-06, a los diez minutos de dejar el router
    por defecto: la píldora decía 8.192 tokens de ventana —el valor supuesto—
    cuando el preset declara 32.768, y una sola capacidad, «completion», así
    que se escondían los interruptores de herramientas y razonamiento de un
    modelo que hace las dos cosas.

    Sin `?model=`, el router devuelve `n_ctx: null`, `model_path: "none"` y
    `total_slots: null`, porque el que sabe eso es el proceso HIJO que tiene
    el modelo. Con el nombre delante contesta el hijo.
    """

    def test_la_peticion_lleva_el_nombre_del_modelo(self):
        from unittest.mock import MagicMock
        from core import cerebro
        respuesta = MagicMock()
        respuesta.json.return_value = {
            "default_generation_settings": {"n_ctx": 32768},
            "chat_template_caps": {"supports_tools": True,
                                   "supports_preserve_reasoning": True},
            "modalities": {"vision": False},
            "model_path": "C:/x/Ornith-1.5-35B-Q4_K_M.gguf",
        }
        with patch.object(cerebro, "_llamacpp_vivo", return_value=True),              patch("requests.get", return_value=respuesta) as pedir:
            ficha = cerebro._de_llamacpp("ornith-1.5-35b")
        # `_de_llamacpp` consulta mas de un endpoint: se busca el de /props.
        props = [c for c in pedir.call_args_list if "/props" in str(c[0][0])]
        self.assertTrue(props, "no se consulto /props")
        self.assertEqual(props[0].kwargs.get("params"),
                         {"model": "ornith-1.5-35b"})
        self.assertEqual(ficha["contexto"], 32768)
        self.assertTrue(ficha["contexto_seguro"])
        self.assertIn("tools", ficha["capacidades"])

    def test_si_el_servidor_no_dice_la_ventana_se_lee_del_preset(self):
        """Cinturón por si algún build no contesta ni con el nombre: el número
        está en el INI, que es quien arranca a ese hijo. Nunca el 8.192
        supuesto, que era el que se enseñaba."""
        from unittest.mock import MagicMock
        from core import cerebro
        respuesta = MagicMock()
        respuesta.json.return_value = {"default_generation_settings": {"n_ctx": 0},
                                       "model_path": "none"}
        ini = Path(__file__).parent / "_presets_ficha.ini"
        ini.write_text(INI, encoding="utf-8")
        try:
            with patch.object(cerebro, "_llamacpp_vivo", return_value=True),                  patch.object(motores, "_config", lambda: config_router(ini)),                  patch("requests.get", return_value=respuesta):
                ficha = cerebro._de_llamacpp("qwen3-coder-next")
            self.assertEqual(ficha["contexto"], 16384)
        finally:
            ini.unlink(missing_ok=True)


class TestElBackendSabeQueModeloPedir(unittest.TestCase):
    """Sin esto, el modo router carga lo que le apetezca."""

    def test_model_y_model_path_son_lo_mismo(self):
        from backends.llamacpp_backend import LlamacppBackend
        b = LlamacppBackend()
        b.model = "ornith-1.5-35b"
        self.assertEqual(b.model_path, "ornith-1.5-35b")
        b.model_path = "qwen3.6-35b-a3b"
        self.assertEqual(b.model, "qwen3.6-35b-a3b")

    def test_ELEGIR_UN_MODELO_LLEGA_AL_BACKEND(self):
        """`ModelRouter.select()` hace `backend.model = modelo` si el backend
        tiene ese atributo. Este backend guardaba `model_path` y no tenía
        `model`, así que elegir un modelo de llama.cpp NO HACÍA NADA y todas
        las peticiones salían con `"model": "local"`.

        Con el servidor clásico daba igual —solo servía uno—. En modo router
        el nombre es lo único que le dice cuál cargar.
        """
        from backends.llamacpp_backend import LlamacppBackend
        from core.router import ModelRouter
        r = ModelRouter()
        b = LlamacppBackend()
        r.register("llamacpp", b)
        r.select("llamacpp", "ornith-1.5-35b")
        self.assertEqual(b.model_path, "ornith-1.5-35b")

    def test_el_agente_puede_devolver_el_modelo_del_chat(self):
        """`agent.py` guarda `getattr(backend, "model", None)` antes de la
        tarea y lo restaura después. Con un backend sin `.model` guardaba
        None y no restauraba nada."""
        from backends.llamacpp_backend import LlamacppBackend
        b = LlamacppBackend(model_path="chat-model")
        guardado = getattr(b, "model", None)
        b.model = "modelo-del-agente"
        b.model = guardado
        self.assertEqual(b.model_path, "chat-model")


if __name__ == "__main__":
    unittest.main(verbosity=2)

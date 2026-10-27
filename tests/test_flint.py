"""Flint entra en el selector, y con el binario que lo carga.

ALFA, 27 de octubre de 2026: «he descargado un nuevo modelo que se llama
Flint, incorporalo a Violeta junto con los demas en el selector».

La ficha de integracion esta en `ModelsInventary/Flint_Integracion.md`, la
escribio la otra Celestia midiendo en esta maquina, y lo verifique contra el
disco antes de tocar nada:

    GGUF ....... 25.054.688.704 bytes, exactos
    b11026 ..... CERO ocurrencias de «flint» en su llama.dll
    b11900 ..... dos, y conserva qwen3moe, qwen35moe y qwen3next

EL BLOQUEO. Violeta usa el modo ROUTER de llama.cpp: UN solo `llama-server`
sirve todos los presets y carga el que se le pida. Asi que Flint no puede
convivir con los otros en un binario que no lo entiende. Como el b11900 los
sirve todos, se migra el router entero y Flint entra como un preset mas: cero
codigo, solo configuracion.

Si alguien devuelve el router al binario viejo, Flint desaparece del selector
sin decir por que --o peor, aparece y falla al cargarlo--. De eso va este
archivo.
"""
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

from core import motores  # noqa: E402


def _hay_config():
    return motores.ARCHIVO_MOTORES.is_file()


@unittest.skipUnless(_hay_config(), "maquina sin data/motores.json")
class FLINT_ESTA_EN_EL_SELECTOR(unittest.TestCase):

    def test_esta_declarado(self):
        self.assertIn("flint", motores.modelos_declarados())

    def test_y_no_le_quita_el_sitio_a_los_demas(self):
        """Ornith sigue siendo el de arranque, y los otros tres siguen."""
        declarados = motores.modelos_declarados()

        for m in ("ornith-1.5-35b", "qwen3.6-35b-a3b", "qwen3.8-distill"):
            self.assertIn(m, declarados)
        self.assertEqual(motores.modelo_de_arranque(), "ornith-1.5-35b")


@unittest.skipUnless(_hay_config(), "maquina sin data/motores.json")
class EL_ROUTER_APUNTA_AL_BINARIO_QUE_ENTIENDE_FLINT(unittest.TestCase):
    """Un selector que ofrece un modelo que el motor no puede cargar es peor
    que no ofrecerlo: promete y falla al pedirlo."""

    def ejecutable(self):
        for datos in motores._config().values():
            if isinstance(datos, dict) and "flint" in str(
                    motores._bandera(datos, "--models-preset") or ""):
                return datos.get("ejecutable", "")
        # Si el preset no se nombra asi, vale el primer motor declarado.
        for datos in motores._config().values():
            if isinstance(datos, dict):
                return datos.get("ejecutable", "")
        return ""

    def test_el_binario_existe(self):
        self.assertTrue(Path(self.ejecutable()).is_file(),
                        f"no esta el ejecutable: {self.ejecutable()}")

    def test_y_SABE_cargar_flint(self):
        """La comprobacion de verdad: que la arquitectura este dentro.

        Es la misma que hizo la otra Celestia y la que destapo el bloqueo.
        Mirar el numero de version del nombre de la carpeta seria fiarse de
        como alguien bautizo un directorio.
        """
        exe = Path(self.ejecutable())
        if not exe.is_file():
            self.skipTest("sin ejecutable que mirar")
        dll = exe.parent / "llama.dll"
        if not dll.is_file():
            self.skipTest("este build no trae llama.dll")

        # `assertIn` sobre bytes vuelca el binario ENTERO al fallar: ocho
        # megas y medio de ruido para decir que falta una palabra.
        datos = dll.read_bytes()

        self.assertTrue(
            b"flint" in datos,
            f"{exe.parent.name} no entiende la arquitectura flint: "
            "el selector lo ofreceria y fallaria al cargarlo")

    def test_y_NO_ha_perdido_los_otros_tres(self):
        """Migrar el router no puede dejar sin motor a Ornith y Qwen3.6."""
        exe = Path(self.ejecutable())
        dll = exe.parent / "llama.dll"
        if not dll.is_file():
            self.skipTest("este build no trae llama.dll")

        datos = dll.read_bytes()

        for arq in (b"qwen3moe", b"qwen35moe", b"qwen3next"):
            self.assertTrue(arq in datos,
                            f"{exe.parent.name} ya no sirve {arq.decode()}")


@unittest.skipUnless(_hay_config(), "maquina sin data/motores.json")
class LAS_BANDERAS_QUE_LA_FICHA_PROHIBE(unittest.TestCase):
    """Dos trampas medidas, escritas para que no vuelvan."""

    def preset(self):
        for datos in motores._config().values():
            if isinstance(datos, dict):
                p = motores._presets(datos)
                if "flint" in p:
                    return p["flint"]
        return None

    def test_sin_chat_template_file(self):
        """Su Jinja embebida no tiene un solo `raise_exception` y acepta el
        sistema en cualquier posicion. Parchearla seria romperla."""
        p = self.preset()
        if p is None:
            self.skipTest("flint no declarado en este preset")

        self.assertNotIn("chat-template-file", p)

    def test_el_contexto_cabe_en_esta_tarjeta(self):
        """A 262.144 la cache KV en f16 son 7,00 GiB de VRAM, y la tarjeta
        tiene 8. La regla medida: dejar >=800 MiB libres o Windows pagina
        GPU->RAM en silencio y la velocidad cae diez veces SIN error."""
        p = self.preset()
        if p is None:
            self.skipTest("flint no declarado en este preset")

        self.assertLessEqual(int(p.get("ctx-size", 0)), 131072)


if __name__ == "__main__":
    unittest.main(verbosity=2)


class LA_HERRAMIENTA_DE_SHELL_DICE_CONTRA_QUE_EJECUTA(unittest.TestCase):
    """Punto 7 de la ficha de Flint, resuelto con lo que ESTO es de verdad.

    En la ficha, Flint emitio `mkdir -p "C:\AI\..."` contra un bash: las
    barras se comieron como escapes y creo una carpeta con el nombre pegado.
    Razono bien y eligio bien la herramienta; lo que le faltaba era saber
    contra que ejecutaba.

    Y la receta de alli --«di que es POSIX y usa barras normales»-- AQUI NO
    VALE, que es justo por lo que no se copia una solucion sin mirar: el
    shell de Violeta no es bash NI cmd. `core/shell.py` no usa `shell=True`
    --a proposito, contra inyeccion--, parte en tokens y lanza el programa
    directo. Nadie interpreta las barras invertidas, y a cambio no existen
    las tuberias ni el encadenado.
    """

    def descripcion(self):
        from core.agent_mode import herramientas_todas
        for t in herramientas_todas():
            if t["name"] == "shell_run":
                return t["description"]
        self.fail("no esta shell_run")

    def test_avisa_de_que_NO_es_bash_ni_cmd(self):
        d = self.descripcion().lower()

        self.assertIn("bash", d)
        self.assertIn("cmd", d)

    def test_y_de_lo_que_NO_funciona(self):
        """Lo que un modelo escribe por costumbre y aqui falla."""
        d = self.descripcion().lower()

        for q in ("tuber", "redireccion", "&&"):
            self.assertIn(q, d, f"no avisa de {q}")

    def test_y_de_como_escribir_las_rutas(self):
        d = self.descripcion()

        self.assertIn("C:/AI/x", d)
        self.assertIn("C:" + chr(92) + "AI" + chr(92) + "x", d)

    def test_y_manda_a_python_run_para_lo_demas(self):
        """Sin una salida, el modelo insiste con tuberias hasta rendirse."""
        self.assertIn("python_run", self.descripcion())

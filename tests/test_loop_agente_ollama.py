# -*- coding: utf-8 -*-
"""Lo que hizo que una pregunta de un paso costara siete.

EL CASO — 15 de septiembre de 2026. Alfa le preguntó al modo agente: «¿qué
modelos con ollama tengo descargados que corran en local?». Esto es lo que
pasó, en orden:

    1. shell_run `ollama list`        ✗ bloqueado por la whitelist
    2. fs_list C:/Users/Oscar/...     ✗ carpeta inventada, fuera del sandbox
    3. python_run                     ✗ misma carpeta inventada, 0 modelos
    4. shell_run `where ollama`       ✓ encontró el ejecutable
    5. python_run `ollama list --json`✗ esa versión no tiene `--json`
    6. shell_run `python -c "..."`    ✗ error de sintaxis raro
    7. python_run con subprocess      ✓ por fin

Siete pasos, cuatro fallos. La respuesta final fue **correcta y buena** —eso
hay que decirlo—, pero llegó por insistencia, no por camino.

Cada prueba de aquí fija una de las causas. Ninguna es del modelo:

  · **Se inventó la carpeta del usuario.** Dedujo `C:\\Users\\Oscar` del nombre
    de Alfa. El usuario de Windows es `USUARIO`. Nadie se lo había dicho.
  · **`python -c "..."` estaba roto desde siempre**, y de la peor forma:
    `shlex` con `posix=False` deja las comillas pegadas, Python recibe una
    cadena literal, no imprime nada y **devuelve exit 0**. Un fallo con cara de
    éxito. Violeta dedujo que la culpa era de las barras de Windows; no lo era.
  · **No tenía dónde mirar la respuesta.** `violeta_que_tengo` existe justo
    para preguntas sobre sí misma, y su tema `modelos` sólo sabía de llama.cpp.
    Lo que Ollama tiene descargado no estaba en ninguna parte.
  · Y por debajo: `OLLAMA_HOST` vale `0.0.0.0:11434` en esa máquina —sin
    esquema—, así que **todo lo que preguntaba a Ollama por HTTP fallaba en
    silencio**. Ver tests/test_base_ollama.py.
"""
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))


class ElAgenteSabeDondeViveElUsuario(unittest.TestCase):

    def test_la_carpeta_personal_va_en_su_prompt(self):
        from core.agent_mode import build_tools_block
        from core.agent_prompt import HOGAR
        bloque = build_tools_block("C:/AI/ESCARLATIA")
        self.assertIn(HOGAR, bloque,
                      "el agente tiene que adivinar dónde vive el usuario")

    def test_y_se_le_dice_que_NO_la_deduzca_del_nombre(self):
        from core.agent_mode import build_tools_block
        self.assertIn("NO la deduzcas", build_tools_block("C:/AI/ESCARLATIA"))

    def test_la_carpeta_se_pregunta_al_sistema_no_se_escribe_a_mano(self):
        from core.agent_prompt import HOGAR
        self.assertEqual(HOGAR, str(Path.home()))

    def test_NO_va_en_el_prompt_del_chat(self):
        # El chat no toca archivos: ahí sólo costaría tokens en cada mensaje, y
        # el presupuesto del prompt de chat ya está medido y ajustado.
        from core.agent_prompt import build_capabilities_block
        self.assertNotIn("CARPETA PERSONAL", build_capabilities_block())


class LasComillasDelShell(unittest.TestCase):
    """El fallo que parecía un éxito."""

    def test_python_c_llega_SIN_las_comillas_de_fuera(self):
        from core.shell import parse_command
        t = parse_command('python -c "import os; print(2+2)"')
        self.assertEqual(t, ["python", "-c", "import os; print(2+2)"])

    def test_y_las_barras_de_windows_NO_se_comen(self):
        # La otra mitad, y el motivo por el que estaba puesto posix=False.
        from core.shell import parse_command
        t = parse_command(r'findstr "def main" C:\AI\ESCARLATIA\server.py')
        self.assertEqual(t[-1], r"C:\AI\ESCARLATIA\server.py")
        self.assertEqual(t[1], "def main")

    def test_un_mensaje_de_commit_con_espacios_llega_entero(self):
        from core.shell import parse_command
        t = parse_command('git commit -m "un mensaje con espacios"')
        self.assertEqual(t[-1], "un mensaje con espacios")

    def test_de_punta_a_punta_python_c_IMPRIME(self):
        # Lo que de verdad importa: antes salía exit 0 y stdout vacío.
        from core.shell import run_command
        r = run_command('python -c "print(6*7)"', str(RAIZ))
        self.assertEqual(r.get("exit_code"), 0)
        self.assertIn("42", r.get("stdout", ""),
                      "sale bien y no hace nada: el peor de los fallos")


class DondeMirarLosModelos(unittest.TestCase):
    """La pregunta era sobre sí misma: tiene que haber dónde contestarla."""

    def test_el_tema_modelos_incluye_los_de_OLLAMA(self):
        from core.autoconocimiento import modelos
        self.assertIn("ollama", modelos(),
                      "el tema sólo sabe de llama.cpp: por eso el agente tuvo "
                      "que ir a escarbar con el shell")

    def test_separa_los_descargados_de_los_de_la_NUBE(self):
        # Un modelo `:cloud` aparece en la lista de Ollama igual que los demás
        # y NO corre aquí. Confundirlos es contestar lo contrario de lo que se
        # preguntó, que era «cuáles corren en local».
        from core.autoconocimiento import modelos
        m = modelos()
        self.assertIn("ollama_nube", m)
        for x in m["ollama"]:
            self.assertNotIn("cloud", x["nombre"],
                             "un modelo de la nube contado como descargado")

    def test_no_manda_a_Laboratorio_a_ver_curvas_que_no_existen(self):
        # Violeta le dijo a Alfa «la curva medida de cada uno está en
        # Laboratorio». De ornith no hay ninguna.
        from core.autoconocimiento import consultar
        from core.ficha import de
        texto = consultar("modelos")
        if "Laboratorio" in texto:
            i = texto.index("Laboratorio")
            self.assertTrue(
                any(de(n) for n in ("ornith-1.5-35b", "qwen3.5:9b",
                                    "carstenuhlig/omnicoder-9b:latest")),
                "manda a mirar curvas y no hay ninguna medida")
            self.assertIn("De los demás, no", texto[i:],
                          "da a entender que hay curva de todos")


if __name__ == "__main__":
    unittest.main()

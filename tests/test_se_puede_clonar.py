"""Lo que recibe quien clona el repo tiene que funcionarle a EL.

ENCONTRADO EL 17 DE OCTUBRE DE 2026, clonando Violeta en limpio antes de
pasarsela a Marc. En la maquina de Alfa pasaban las 1.826 pruebas; en el clon
fallaban TRES, por cosas que no tenian nada que ver con el codigo:

  - dos pruebas llamaban a `arrancar("llamacpp")`, y `data/motores.json` no se
    versiona: en un clon ese motor no esta declarado.
  - el tope del prompt medio 6.785 aqui y 6.849 en el clon, porque dos de sus
    bloques los escribe la maquina y uno lleva LA RUTA DE INSTALACION dentro.

Una suite en rojo es lo primero que ve quien clona, y lo que le dice si esto
es serio o no. Que falle por donde ha instalado el programa es peor que que
falle: es desconcertante.

Este archivo vigila las dos cosas que hacen que un repo sea clonable:
que no haya secretos y que no haya dependencias que nadie usa.
"""
import re
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))


def _versionados():
    import subprocess
    r = subprocess.run(["git", "ls-files"], cwd=RAIZ,
                       capture_output=True, text=True)
    return [RAIZ / l for l in r.stdout.splitlines() if l]


class NO_SE_VERSIONA_NINGUN_SECRETO(unittest.TestCase):
    """El token de Telegram y las llaves viven en `data/`, que no se sube."""

    def test_data_solo_lleva_ejemplos(self):
        subidos = [p.name for p in _versionados()
                   if p.parent.name == "data" and p.parent.parent == RAIZ]

        for n in subidos:
            self.assertIn("example", n,
                          f"data/{n} esta versionado y no es un ejemplo")

    def test_no_hay_llaves_ni_tokens_en_el_codigo(self):
        sospechoso = re.compile(
            r"(sk-ant-[A-Za-z0-9]{10}|\b\d{9,10}:AA[A-Za-z0-9_-]{30,})")
        for p in _versionados():
            if p.suffix not in (".py", ".js", ".json", ".md", ".html", ".ini"):
                continue
            try:
                texto = p.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                continue
            m = sospechoso.search(texto)
            self.assertIsNone(m, f"algo que parece una llave en {p.name}")


class LO_QUE_SE_PIDE_INSTALAR_SE_USA(unittest.TestCase):
    """Cada dependencia es algo que el otro tiene que descargar. Una que no
    usa nadie es trabajo y riesgo a cambio de nada."""

    def dependencias(self):
        texto = (RAIZ / "requirements.txt").read_text(encoding="utf-8")
        fuera = []
        for linea in texto.splitlines():
            linea = linea.strip()
            if not linea or linea.startswith("#"):
                continue
            fuera.append(re.split(r"[<>=!~\[; ]", linea, maxsplit=1)[0].lower())
        return fuera

    def test_todas_se_importan_en_algun_sitio(self):
        codigo = ""
        for p in _versionados():
            if p.suffix == ".py":
                codigo += p.read_text(encoding="utf-8", errors="ignore")
        # `firecrawl-anydoc` se importa como `anydoc`; el resto por su nombre.
        alias = {"firecrawl-anydoc": "anydoc"}
        for dep in self.dependencias():
            nombre = alias.get(dep, dep.replace("-", "_"))
            self.assertRegex(
                codigo, rf"(?m)^\s*(import|from)\s+{re.escape(nombre)}\b",
                f"«{dep}» esta en requirements.txt y no lo importa nadie: "
                f"es una descarga que le pedimos al usuario para nada")


class LA_LICENCIA_NO_PROMETE_ARCHIVOS_QUE_NO_HAY(unittest.TestCase):
    """La LICENCIA remite a TERCEROS.md. Si no existe, es un documento legal
    que apunta al vacio, y es lo primero que mira quien evalua usar esto."""

    def test_terceros_existe(self):
        self.assertTrue((RAIZ / "TERCEROS.md").is_file())

    def test_y_estan_todas_las_dependencias(self):
        terceros = (RAIZ / "TERCEROS.md").read_text(encoding="utf-8").lower()
        for dep in LO_QUE_SE_PIDE_INSTALAR_SE_USA().dependencias():
            self.assertIn(dep, terceros, f"{dep} no esta en TERCEROS.md")


if __name__ == "__main__":
    unittest.main(verbosity=2)

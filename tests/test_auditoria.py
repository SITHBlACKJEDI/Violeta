"""Lo que encontró la auditoría del 14 de septiembre, fijado.

Alfa: «hagamos una revisión a todas las funciones, paneles y botones de
Violeta; quiero verificar que todo lo que está esté funcionando perfectamente».

Salieron dos fallos reales, y los dos del MISMO tipo: **la pieza estaba hecha y
no estaba enchufada**.

  1. El botón «Volver a leer» del Laboratorio existía en el HTML y NADIE lo
     escuchaba. Se pulsaba y no pasaba nada.
  2. `personality_evolution` faltaba en las categorías que el endpoint de
     borrado acepta — y el método `delete_personality_evolution` llevaba en
     `core/memory.py` desde siempre. La interfaz ofrecía la papelera, el
     servidor contestaba 400, y no pasaba nada.

Ese patrón no se ve leyendo el código: cada mitad está bien. Sólo se ve
recorriendo lo que la interfaz ofrece y comprobando que al otro lado hay algo.

Por eso estas pruebas no comprueban funciones: comprueban **que las dos orillas
coincidan**. Es el único sitio donde vive esa clase de fallo.
"""
import re
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))


class LasDosOrillasCoinciden(unittest.TestCase):
    """Lo que la interfaz ofrece, el servidor tiene que saber hacerlo."""

    def test_todas_las_categorias_que_la_UI_deja_borrar_se_pueden_borrar(self):
        # El fallo de verdad: `personality_evolution` estaba en la interfaz con
        # su papelera y NO en el diccionario del endpoint. Probado contra el
        # servidor: siete categorias a 200 y esa a 400.
        js = (RAIZ / "ui" / "js" / "app.js").read_text(encoding="utf-8")
        ofrece = set(re.findall(r"apiDelete:\s*'([^']+)'", js))
        self.assertTrue(ofrece, "no pude leer las categorias de la interfaz")

        server = (RAIZ / "server.py").read_text(encoding="utf-8")
        i = server.index("async def delete_memory")
        bloque = server[i:server.index("return {\"success\": True}", i)]
        acepta = set(re.findall(r'"([a-z_]+)":\s*agent\.memory\.delete_', bloque))

        faltan = ofrece - acepta
        self.assertFalse(
            faltan,
            f"la interfaz ofrece borrar {sorted(faltan)} y el endpoint no lo "
            f"acepta: se pulsa la papelera, el servidor dice 400 y no pasa nada")

    def test_lo_que_se_puede_EDITAR_tambien_se_puede_BORRAR(self):
        # Lo que hacia el fallo invisible: el PUT de editar SI tenia
        # `personality_evolution`. Un rasgo se podia cambiar pero no quitar, y
        # esa asimetria nadie la va a buscar.
        server = (RAIZ / "server.py").read_text(encoding="utf-8")
        i = server.index("async def edit_memory")
        edita = set(re.findall(r'"([a-z_]+)":\s*data\.get\(', server[i:i + 1200]))
        j = server.index("async def delete_memory")
        borra = set(re.findall(r'"([a-z_]+)":\s*agent\.memory\.delete_',
                               server[j:j + 1600]))
        solo_editables = edita - borra
        self.assertFalse(
            solo_editables,
            f"se pueden editar pero no borrar: {sorted(solo_editables)}")


class LOS_BOTONES_TIENEN_QUIEN_LOS_ESCUCHE(unittest.TestCase):
    """Un botón sin manejador no da error: sólo no hace nada."""

    # Los que se enganchan por CLASE o por `submit`, no por su id. No son
    # huerfanos: es que se buscan de otra forma. Se listan aqui para que la
    # prueba no mienta en ninguna de las dos direcciones.
    POR_OTRA_VIA = {
        "btn-vista-chat",       # .btn-vista, por clase
        "btn-biblioteca", "btn-laboratorio", "btn-tablero",
        "btn-skill-guardar",    # type=submit, lo lleva el form
    }

    def test_ningun_boton_con_id_se_queda_sin_nadie(self):
        html = (RAIZ / "ui" / "index.html").read_text(encoding="utf-8")
        ids = set()
        for m in re.finditer(r"<button\b([^>]*)>", html, re.I):
            g = re.search(r'id="([^"]+)"', m.group(1))
            if g:
                ids.add(g.group(1))
        self.assertGreater(len(ids), 40, "no pude leer los botones")

        visto = set()
        for js in (RAIZ / "ui" / "js").glob("*.js"):
            t = js.read_text(encoding="utf-8", errors="replace")
            for m in re.finditer(r"""['"]([\w-]{3,})['"]""", t):
                visto.add(m.group(1))

        huerfanos = sorted(ids - visto - self.POR_OTRA_VIA)
        self.assertFalse(
            huerfanos,
            f"botones que ningun JavaScript menciona: {huerfanos}. Un boton sin "
            f"manejador no da error ni avisa: solo no hace nada.")


class ElLaboratorioSeRefresca(unittest.TestCase):
    """El botón que la auditoría encontró muerto."""

    def test_volver_a_leer_esta_enganchado(self):
        js = (RAIZ / "ui" / "js" / "laboratorio.js").read_text(encoding="utf-8")
        self.assertIn("lab-refrescar", js,
                      "«Volver a leer» vuelve a estar sin manejador")
        self.assertRegex(
            js, r"lab-refrescar'\)\?\.addEventListener",
            "el id aparece pero no se le engancha nada")


if __name__ == "__main__":
    unittest.main()

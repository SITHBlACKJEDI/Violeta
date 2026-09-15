# -*- coding: utf-8 -*-
"""El arroba `@`: señalar archivos y carpetas al agente.

Alfa, 15 de septiembre de 2026. No existía en ninguna parte de la interfaz.

Y NO ES LO MISMO QUE ADJUNTAR, aunque se parezcan: adjuntar sube el CONTENIDO
dentro del mensaje; `@` señala una RUTA y deja que el agente decida. Se nota con
un log de 200 MB — adjuntarlo no cabe y hay que recortarlo antes de que el
modelo lo vea; señalarlo deja que lea las últimas cien líneas, busque dentro, o
lo edite en su sitio.

Lo que más se prueba aquí es lo que hace que no estorbe: que no salga del
sandbox, que no se repita, que devuelva rutas absolutas y que no tarde tanto
como para notarse al teclear.
"""
import sys
import time
import unittest
from pathlib import Path

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

from core.rutas import SALTAR, sugerir  # noqa: E402

JS = (RAIZ / "ui" / "js" / "arroba.js").read_text(encoding="utf-8")
HTML = (RAIZ / "ui" / "index.html").read_text(encoding="utf-8")


class EncuentraLoQueSeBusca(unittest.TestCase):

    def test_por_nombre_suelto(self):
        # El caso del 90 %: Alfa sabe cómo se llama y no dónde está.
        r = sugerir("server")
        nombres = [s["nombre"] for s in r["sugerencias"]]
        self.assertIn("server.py", nombres)

    def test_bajando_por_una_carpeta(self):
        r = sugerir(str(RAIZ / "core").replace("\\", "/") + "/her")
        self.assertEqual(r["modo"], "carpeta")
        self.assertTrue(any(s["nombre"] == "herramientas"
                            for s in r["sugerencias"]))

    def test_lo_que_empieza_igual_va_antes_que_lo_que_solo_contiene(self):
        # Si teclea «serv», `server.py` antes que `mi_observador.py`.
        r = sugerir("serv")
        s = r["sugerencias"]
        if len(s) > 1:
            empiezan = [i for i, x in enumerate(s)
                        if x["nombre"].lower().startswith("serv")]
            no = [i for i, x in enumerate(s)
                  if not x["nombre"].lower().startswith("serv")]
            if empiezan and no:
                self.assertLess(max(empiezan), min(no))

    def test_sin_escribir_nada_enseña_por_donde_empezar(self):
        self.assertTrue(sugerir("")["sugerencias"])


class LoQueNuncaHace(unittest.TestCase):

    def test_todas_las_rutas_son_ABSOLUTAS(self):
        # El prompt del agente pide rutas absolutas, y con razón: una relativa
        # se interpreta contra el directorio de trabajo, que casi nunca es
        # donde Alfa estaba mirando.
        for q in ("core/", "server", "tareas"):
            for s in sugerir(q)["sugerencias"]:
                self.assertTrue(Path(s["ruta"]).is_absolute(),
                                f"{q} -> {s['ruta']}")

    def test_no_repite_el_mismo_archivo(self):
        # `raices()` trae C:/AI/ESCARLATIA y C:/AI, que se contienen: el mismo
        # CHECKLIST.md salía dos veces, una por cada camino.
        for q in ("checklist", "tareas", "core"):
            rutas = [s["ruta"].lower() for s in sugerir(q)["sugerencias"]]
            self.assertEqual(len(rutas), len(set(rutas)), q)

    def test_nada_sale_del_sandbox(self):
        from core.filesystem import is_path_allowed
        for q in ("", "a", "e", "config", "windows", "system32"):
            for s in sugerir(q)["sugerencias"]:
                self.assertTrue(is_path_allowed(s["ruta"]),
                                f"«{q}» propone {s['ruta']}, que el agente no "
                                f"puede abrir")

    def test_se_salta_las_carpetas_que_nadie_escribe_a_mano(self):
        self.assertIn("node_modules", SALTAR)
        self.assertIn("__pycache__", SALTAR)
        for s in sugerir("")["sugerencias"]:
            self.assertNotIn(s["nombre"], SALTAR)

    def test_respeta_el_tope(self):
        self.assertLessEqual(len(sugerir("e", tope=5)["sugerencias"]), 5)


class NoSeNotaAlTeclear(unittest.TestCase):

    def test_una_busqueda_por_nombre_tarda_menos_de_medio_segundo(self):
        # Se llama a cada tecla. Medido el 15-sep: la primera versión tardaba
        # 480 ms porque terminaba el nivel entero antes de mirar si ya sobraba.
        t0 = time.time()
        sugerir("server")
        self.assertLess(time.time() - t0, 0.5)

    def test_bajar_por_una_carpeta_es_instantaneo(self):
        t0 = time.time()
        sugerir(str(RAIZ / "core").replace("\\", "/") + "/")
        self.assertLess(time.time() - t0, 0.2)


class LaInterfaz(unittest.TestCase):

    def test_el_script_se_carga(self):
        self.assertIn("/js/arroba.js", HTML)

    def test_un_correo_NO_abre_el_desplegable(self):
        # alfa@casa.com no es una ruta. El arroba tiene que ir al principio o
        # tras un espacio.
        self.assertIn("!/\\s/.test(v[at - 1])", JS)

    def test_se_espera_antes_de_preguntar_y_se_cancela_lo_anterior(self):
        # Sin esto, «@servidor» son ocho peticiones y llegan desordenadas: la
        # de «@serv» puede contestar después que la de «@servidor».
        self.assertIn("AbortController", JS)
        self.assertIn("setTimeout(consultar, ESPERA)", JS)

    def test_las_teclas_se_miran_ANTES_que_el_terminal(self):
        # Con captura. Si no, Enter manda la instrucción a medias y Escape
        # cierra el panel entero en vez del desplegable.
        i = JS.index("caja.addEventListener('keydown'")
        self.assertIn("}, true);", JS[i:i + 1400])
        self.assertIn("stopPropagation", JS[i:i + 1400])

    def test_una_ruta_con_espacios_se_pega_entre_comillas(self):
        # Sin ellas, «Mis Documentos» llega al agente partido en dos.
        self.assertIn("if (/\\s/.test(ruta)) ruta = '\"' + ruta + '\"'", JS)

    def test_elegir_una_carpeta_deja_seguir_bajando(self):
        self.assertIn("if (s.dir) consultar()", JS)

    def test_el_desplegable_sale_hacia_arriba(self):
        # El terminal suele estar pegado al borde inferior: hacia abajo no hay
        # sitio para ponerlo.
        css = (RAIZ / "ui" / "css" / "style.css").read_text(encoding="utf-8")
        i = css.index(".arroba-lista {")
        self.assertIn("bottom: calc(100%", css[i:i + 300])


if __name__ == "__main__":
    unittest.main()

"""Las carpetas de Violeta son de cada usuario, no del código.

Alfa eligió la opción C del sandbox el 7 de septiembre de 2026: «siempre y
cuando los directorios mencionados no pasen a ser únicamente dominio de
Violeta, y haz que eso lo pueda redefinir o modificar».

Y el motivo de producto: Marc entró al repositorio ese mismo día. `C:\\AI` y
`C:\\DISCOPLUTON` son carpetas de Oscar, y estaban escritas dentro de
`core/filesystem.py`.

Lo que se prueba aquí es lo que puede romper de verdad:

  - Que nadie herede las rutas de nadie. Lo predeterminado se calcula.
  - Que no se pueda quedar sin ninguna. Sin carpetas, Violeta no puede leer ni
    su propio código y no habría forma de arreglarlo desde dentro.
  - Que una ruta arriesgada AVISE y no se veta. Es la diferencia entre la
    opción C y la B, y si un día alguien la convierte en veto, esto lo pilla.
  - Que el filtro de rutas se entere del cambio. Cachea; si no se le avisa,
    Violeta sigue trabajando con las carpetas de antes hasta reiniciar.
  - Que el rastro exista. La otra mitad de la opción C: nada pasa sin huella.
"""
import os
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

_TEMP = tempfile.mkdtemp(prefix="violeta_carpetas_")
os.environ["VIOLETA_DATA_DIR"] = _TEMP

from core import carpetas, filesystem  # noqa: E402


class ConCarpetasPropias(unittest.TestCase):
    """Fija `VIOLETA_DATA_DIR` en setUp, no al importar.

    ESTAS DOS PRUEBAS PASABAN SUELTAS Y FALLABAN CON LA BATERIA ENTERA, que es
    la peor forma de fallar. El motivo: `carpetas._archivo()` lee la variable
    de entorno EN CADA LLAMADA —lo cual es correcto en produccion, porque asi
    respeta el directorio de datos que le pongan— pero mi modulo la ponia una
    vez al importarse, y otro archivo de pruebas importado despues la
    reescribia con su propio temporal. Mis pruebas acababan leyendo el archivo
    de otro.

    La leccion no es «faltaba aislar». Es que una funcion que lee el entorno en
    cada llamada solo se puede probar fijando el entorno en cada prueba.
    """

    def setUp(self):
        self._antes = os.environ.get("VIOLETA_DATA_DIR")
        os.environ["VIOLETA_DATA_DIR"] = _TEMP
        p = Path(_TEMP) / carpetas.ARCHIVO_NOMBRE
        if p.exists():
            p.unlink()
        filesystem.olvidar_raices()

    def tearDown(self):
        if self._antes is None:
            os.environ.pop("VIOLETA_DATA_DIR", None)
        else:
            os.environ["VIOLETA_DATA_DIR"] = self._antes
        filesystem.olvidar_raices()


class LoCalculado(ConCarpetasPropias):

    def test_sin_archivo_se_calculan_y_todas_existen(self):
        ps = carpetas.predeterminadas()
        self.assertTrue(ps, "no calculó ninguna carpeta")
        for p in ps:
            with self.subTest(str(p)):
                self.assertTrue(p.is_dir(), f"{p} no existe: el explorador la "
                                            f"enseñaría y fallaría al abrirla")

    def test_violeta_siempre_puede_leerse_a_si_misma(self):
        # Es la única garantía que no se puede perder: sin ella no hay forma de
        # arreglar nada desde dentro.
        ps = [str(p).lower() for p in carpetas.predeterminadas()]
        self.assertIn(str(RAIZ.resolve()).lower(), ps)

    def test_nunca_devuelve_una_raiz_de_disco(self):
        for p in carpetas.predeterminadas():
            with self.subTest(str(p)):
                self.assertNotEqual(p.parent, p,
                                    f"{p} es un disco entero, y eso no puede "
                                    f"venir de fábrica")

    def test_no_hay_duplicados(self):
        ps = [str(p).lower() for p in carpetas.predeterminadas()]
        self.assertEqual(len(ps), len(set(ps)))


class GuardarYQuitar(ConCarpetasPropias):

    def setUp(self):
        super().setUp()
        self.otra = Path(_TEMP) / "carpeta_extra"
        self.otra.mkdir(exist_ok=True)

    def test_anadir_una_la_deja_en_la_lista(self):
        r = carpetas.anadir(str(self.otra))
        self.assertTrue(r["success"], r.get("error"))
        self.assertIn(str(self.otra.resolve()), [str(x) for x in carpetas.leer()])

    def test_el_filtro_de_rutas_se_entera_SIN_reiniciar(self):
        dentro = self.otra / "algo.txt"
        self.assertFalse(filesystem.is_path_allowed(str(dentro)),
                         "ya estaba permitida antes de añadirla")
        carpetas.anadir(str(self.otra))
        self.assertTrue(filesystem.is_path_allowed(str(dentro)),
                        "el filtro cachea y nadie le dijo que la lista cambió")

    def test_anadir_dos_veces_no_duplica(self):
        carpetas.anadir(str(self.otra))
        carpetas.anadir(str(self.otra))
        rutas = [str(x).lower() for x in carpetas.leer()]
        self.assertEqual(rutas.count(str(self.otra.resolve()).lower()), 1)

    def test_no_se_puede_quedar_sin_ninguna(self):
        carpetas.guardar([str(self.otra)])
        r = carpetas.quitar(str(self.otra))
        self.assertFalse(r["success"])
        self.assertIn("última", r["error"].lower())
        # Y la que había sigue ahí: un fallo no puede dejar el estado a medias.
        self.assertEqual([str(x) for x in carpetas.leer()],
                         [str(self.otra.resolve())])

    def test_guardar_una_lista_vacia_se_niega(self):
        r = carpetas.guardar([])
        self.assertFalse(r["success"])

    def test_una_lista_vacia_en_disco_no_deja_a_violeta_ciega(self):
        # Si alguien edita el JSON a mano y lo deja en [], se vuelve a lo
        # calculado en vez de quedarse sin nada.
        import json
        (Path(_TEMP) / carpetas.ARCHIVO_NOMBRE).write_text(
            json.dumps({"carpetas": []}), encoding="utf-8")
        filesystem.olvidar_raices()
        self.assertTrue(carpetas.leer())
        self.assertTrue(filesystem.is_path_allowed(str(RAIZ / "server.py")))

    def test_un_json_corrupto_tampoco(self):
        (Path(_TEMP) / carpetas.ARCHIVO_NOMBRE).write_text("{ esto no es json",
                                                           encoding="utf-8")
        filesystem.olvidar_raices()
        self.assertTrue(carpetas.leer())

    def test_hay_camino_de_vuelta(self):
        carpetas.guardar([str(self.otra)])
        carpetas.restablecer()
        self.assertEqual([str(x) for x in carpetas.leer()],
                         [str(x) for x in carpetas.predeterminadas()])


class AvisaPeroNoVeta(ConCarpetasPropias):
    """La diferencia entre la opción C y la B, en pruebas.

    Si un día alguien convierte estos avisos en vetos, la aplicación pasa a
    prometer una seguridad que un intérprete de Python no puede dar. Estas
    pruebas están para que ese cambio no pase desapercibido.
    """

    def test_una_raiz_de_disco_se_PUEDE_y_avisa_con_el_motivo(self):
        v = carpetas.evalua_candidata("C:/")
        self.assertTrue(v["vale"], "se convirtió en veto")
        self.assertEqual(v["riesgo"], "alto")
        # El motivo tiene que EXPLICAR, no exclamar.
        self.assertIn("disco entero", v["motivo"].lower())

    def test_una_carpeta_del_sistema_se_puede_y_avisa(self):
        v = carpetas.evalua_candidata("C:/Windows")
        if not Path("C:/Windows").is_dir():
            self.skipTest("no es Windows")
        self.assertTrue(v["vale"])
        self.assertEqual(v["riesgo"], "alto")

    def test_una_que_no_existe_se_rechaza_y_dice_por_que(self):
        v = carpetas.evalua_candidata("C:/NO_EXISTE_9c1f")
        self.assertFalse(v["vale"])
        self.assertIn("no existe", v["motivo"].lower())

    def test_un_archivo_no_es_una_carpeta(self):
        v = carpetas.evalua_candidata(str(RAIZ / "server.py"))
        self.assertFalse(v["vale"])
        self.assertIn("carpeta", v["motivo"].lower())

    def test_una_normal_no_molesta(self):
        v = carpetas.evalua_candidata(str(RAIZ))
        self.assertTrue(v["vale"])
        self.assertEqual(v["riesgo"], "bajo")
        self.assertEqual(v["motivo"], "")


class ElRastro(ConCarpetasPropias):
    """`python_run` puede salir del sandbox. Lo que no puede es salir callado."""

    def test_detecta_una_ruta_de_fuera_escrita_en_el_codigo(self):
        fuera = carpetas.rutas_fuera("import os; os.listdir(r'C:/Windows/System32')")
        self.assertTrue(any("system32" in f.lower() for f in fuera))

    def test_no_marca_lo_que_esta_dentro(self):
        self.assertEqual(carpetas.rutas_fuera(f"open(r'{RAIZ}/server.py')"), [])

    def test_es_una_heuristica_y_no_se_presenta_como_garantia(self):
        # Una ruta calculada en ejecución no aparece en el texto. Esto no es un
        # fallo que arreglar: es el motivo por el que se registra TODO lo que
        # se ejecuta y no solo lo que se detecta. Si algún día esta prueba
        # empieza a fallar porque alguien "mejoró" la detección, que se lea
        # este comentario antes de creerse que el agujero está cerrado.
        self.assertEqual(carpetas.rutas_fuera("os.listdir(os.environ['SystemRoot'])"), [])

    def test_ejecutar_codigo_deja_constancia(self):
        from core import bitacora
        from core.herramientas.ejecucion import PythonRun
        antes = len(bitacora.leer(limite=200))
        PythonRun().ejecutar({"codigo": "1 + 1"}, str(RAIZ))
        self.assertGreater(len(bitacora.leer(limite=200)), antes,
                           "se ejecutó un proceso real y no quedó rastro")


if __name__ == "__main__":
    unittest.main()

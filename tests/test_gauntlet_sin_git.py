# -*- coding: utf-8 -*-
"""Sin git no hay Gauntlet, y hay que decirlo ANTES de empezar.

EL CASO — 21 de septiembre de 2026, 22:01, la primera corrida real. Alfa pulsó
INICIAR GAUNTLET y Windows le sacó una ventana encima:

    git.exe - Error de la aplicación
    La aplicación no se pudo iniciar correctamente (0xc0000142).

`0xc0000142` es DLL_INIT_FAILED: el proceso se crea y muere al inicializarse.
Esa vez fue puntual —quedaban 1,9 GB libres con el modelo cargado y doce
pestañas de Chrome— y `git init` sí funcionó. Pero al mirar el código mientras
corría salió lo que de verdad importa, y es peor que la ventana:

**SIN GIT, LA CORRIDA SIGUE COMO SI NADA Y PIERDE LAS DOS REDES DE SEGURIDAD.**

  · `checkpoint()` devuelve cadena vacía tanto si no había nada que confirmar
    como si git no arrancó. La tarea se marca **verificada sin punto de
    guardado** y nadie lo dice.
  · Y `descartar_cambios()` —lo que revierte un intento fallido— también es
    git. Si git no arranca, **no revierte nada y no protesta**: el siguiente
    intento empieza encima de los ficheros rotos del anterior, creyendo que
    parte de limpio. Una corrida de dos horas sin nadie delante puede apilar
    ocho intentos de basura y terminar con un informe que dice PASS.

Es la familia de siempre —la rama que cumple y no deja huella— con la diferencia
de que aquí lo que se pierde es la capacidad de deshacer.

LA DECISIÓN: se comprueba git UNA vez, al empezar, y si no arranca **no se
empieza**. Es lo contrario de intentarlo y ver: sin las dos redes, una corrida
autónoma no es autónoma, es un riesgo sin testigos. Y si git se cae a mitad, el
checkpoint fallido se distingue del «no había nada que confirmar» y se anota.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

from core import gauntlet_verificar as verificar


def _falla_al_arrancar(*a, **kw):
    """Lo que hace Windows con 0xc0000142: el proceso arranca y muere solo."""
    return subprocess.CompletedProcess(a[0] if a else [], -1073741502, b"", b"")


class GitVivo(unittest.TestCase):
    """La comprobación de una vez, antes de gastar treinta minutos."""

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="viogit_")
        self.addCleanup(shutil.rmtree, self.dir, True)

    def test_con_git_de_verdad_dice_que_si(self):
        ok, motivo = verificar.git_vivo(self.dir)

        self.assertTrue(ok, motivo)
        self.assertEqual(motivo, "")

    def test_si_no_arranca_lo_dice_con_el_codigo_de_windows(self):
        with mock.patch.object(verificar, "git", side_effect=_falla_al_arrancar):
            ok, motivo = verificar.git_vivo(self.dir)

        self.assertFalse(ok)
        self.assertIn("0xc0000142", motivo)

    def test_y_explica_POR_QUE_importa_no_solo_que_fallo(self):
        # Quien lea esto a las tres de la mañana necesita saber qué se pierde.
        with mock.patch.object(verificar, "git", side_effect=_falla_al_arrancar):
            _, motivo = verificar.git_vivo(self.dir)

        self.assertIn("checkpoint", motivo.lower())
        self.assertIn("deshacer", motivo.lower())

    def test_si_git_no_esta_instalado_tampoco_revienta(self):
        # Se pincha `subprocess.run`, NO `verificar.git`: el que tiene que
        # aguantar el `FileNotFoundError` es `git()`, y sustituirlo entero
        # probaría un camino que en producción no existe. La primera versión
        # de esta prueba lo hacía mal y pasaba por encima del arreglo.
        with mock.patch("subprocess.run", side_effect=FileNotFoundError("git")):
            ok, motivo = verificar.git_vivo(self.dir)

        self.assertFalse(ok)
        self.assertTrue(motivo.strip())


class GitNoLanzaNuncaHaciaArriba(unittest.TestCase):
    """`git()` devuelve un resultado, pase lo que pase.

    Un `OSError` subiendo desde aquí mataría el hilo de la corrida en mitad de
    una tarea, y el informe no se escribiría: la peor forma de fallar, porque
    no deja ni rastro de por qué.
    """

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="viogit_")
        self.addCleanup(shutil.rmtree, self.dir, True)

    def test_un_OSError_se_convierte_en_codigo_de_salida(self):
        with mock.patch("subprocess.run", side_effect=OSError("no se pudo crear el proceso")):
            r = verificar.git(self.dir, "status")

        self.assertNotEqual(r.returncode, 0)
        self.assertIn(b"no se pudo crear el proceso", r.stderr)

    def test_y_un_timeout_tambien(self):
        with mock.patch("subprocess.run",
                        side_effect=subprocess.TimeoutExpired(["git"], 60)):
            r = verificar.git(self.dir, "status")

        self.assertNotEqual(r.returncode, 0)


class ElCheckpointPerdidoSeDISTINGUE(unittest.TestCase):
    """Cadena vacía ya no puede significar dos cosas distintas."""

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="viogit_")
        self.addCleanup(shutil.rmtree, self.dir, True)
        verificar.asegurar_git(self.dir)

    def test_sin_cambios_no_hay_checkpoint_y_eso_es_normal(self):
        self.assertEqual(verificar.checkpoint(self.dir, "nada que guardar"), "")

    def test_con_cambios_devuelve_el_hash(self):
        (Path(self.dir) / "hola.txt").write_text("hola", encoding="utf-8")

        h = verificar.checkpoint(self.dir, "primer trabajo")

        self.assertTrue(h)
        self.assertNotIn("!", h)

    def test_si_git_no_arranca_el_checkpoint_lo_GRITA(self):
        # Antes devolvía "" y la tarea se marcaba verificada sin punto de
        # guardado, en silencio. Ahora el que lo lea sabe qué pasó.
        (Path(self.dir) / "hola.txt").write_text("hola", encoding="utf-8")
        with mock.patch.object(verificar, "git", side_effect=_falla_al_arrancar):
            h = verificar.checkpoint(self.dir, "con git roto")

        self.assertTrue(h.startswith("!"), h)
        self.assertIn("git", h.lower())


class DescartarDiceSiNoPudo(unittest.TestCase):
    """La otra red: revertir un intento fallido.

    Es la más peligrosa de las dos porque el fallo es invisible: si no
    revierte, el siguiente intento empieza encima de los ficheros rotos del
    anterior creyendo que parte de limpio.
    """

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="viogit_")
        self.addCleanup(shutil.rmtree, self.dir, True)
        verificar.asegurar_git(self.dir)

    def test_revierte_de_verdad_y_lo_confirma(self):
        (Path(self.dir) / "roto.txt").write_text("basura del intento", encoding="utf-8")

        ok = verificar.descartar_cambios(self.dir)

        self.assertTrue(ok)
        self.assertFalse((Path(self.dir) / "roto.txt").exists())

    def test_si_git_no_arranca_devuelve_False_en_vez_de_mentir(self):
        (Path(self.dir) / "roto.txt").write_text("basura del intento", encoding="utf-8")
        with mock.patch.object(verificar, "git", side_effect=_falla_al_arrancar):
            ok = verificar.descartar_cambios(self.dir)

        self.assertFalse(ok)
        self.assertTrue((Path(self.dir) / "roto.txt").exists(),
                        "no revirtió, que es justo lo que hay que poder saber")


class LaCorridaNoEmpiezaSinGit(unittest.TestCase):
    """El cierre que evita la corrida de dos horas sin redes."""

    def test_correr_se_niega_y_explica(self):
        from core import gauntlet, gauntlet_contrato as gc
        d = tempfile.mkdtemp(prefix="viogauntsingit_")
        self.addCleanup(shutil.rmtree, d, True)
        antes = os.environ.get("VIOLETA_GAUNTLETS")
        os.environ["VIOLETA_GAUNTLETS"] = d
        self.addCleanup(lambda: os.environ.__setitem__("VIOLETA_GAUNTLETS", antes)
                        if antes else os.environ.pop("VIOLETA_GAUNTLETS", None))

        m = gc.nuevo_manifiesto("una app de notas", "todos los tests pasan", gid="G000")
        with mock.patch.object(verificar, "git_vivo", return_value=(False, "git no arranca (0xc0000142)")):
            r = gauntlet.correr(m, router=None)

        self.assertFalse(r["success"])
        self.assertIn("git", r["error"].lower())


if __name__ == "__main__":
    unittest.main()

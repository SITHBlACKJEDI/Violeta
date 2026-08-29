"""Deshacer: la red de seguridad antes de dejar que Violeta escriba en serio.

Sin poder deshacer, un solo error malo cuesta el proyecto. Y es el prerequisito
real de la autoprogramación: no la posponemos por falta de tests, la
posponemos por falta de rollback.

Toda escritura pasa por core/filesystem.py, así que el guardado se engancha ahí
y no en el loop del agente: así también protege lo que se escribe desde la API
o desde el panel, no solo lo que hace el modelo.
"""
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from core import versiones
from core.filesystem import write_file, edit_file, delete
from core.versiones import deshacer_ultimo, listar_versiones

# C:/AI es raíz del sandbox, así que los temporales van bajo el proyecto.
PADRE = Path(__file__).parent.parent


class BaseVersiones(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="viodeshacer_", dir=PADRE))
        self.almacen = self.dir / "_versiones"
        p = patch.object(versiones, "DIR_VERSIONES", self.almacen)
        p.start()
        self.addCleanup(p.stop)
        self.addCleanup(shutil.rmtree, self.dir, True)

    def archivo(self, nombre="hola.py"):
        return self.dir / nombre


class TestSeGuardaAntesDePisar(BaseVersiones):

    def test_crear_un_archivo_nuevo_deja_constancia_de_que_no_existia(self):
        write_file(str(self.archivo()), "print('uno')\n")

        v = listar_versiones()
        self.assertEqual(len(v), 1)
        self.assertFalse(v[0]["existia"])
        self.assertEqual(v[0]["accion"], "escribir")

    def test_sobrescribir_guarda_el_contenido_anterior(self):
        write_file(str(self.archivo()), "print('uno')\n")
        write_file(str(self.archivo()), "print('dos')\n", overwrite=True)

        v = listar_versiones()
        self.assertEqual(len(v), 2)
        self.assertEqual(v[0]["contenido_anterior"], "print('uno')\n")

    def test_editar_guarda_el_contenido_anterior(self):
        write_file(str(self.archivo()), "print('uno')\n")
        edit_file(str(self.archivo()), "uno", "dos")

        self.assertEqual(listar_versiones()[0]["accion"], "editar")
        self.assertEqual(listar_versiones()[0]["contenido_anterior"], "print('uno')\n")

    def test_borrar_guarda_el_contenido_para_poder_recuperarlo(self):
        write_file(str(self.archivo()), "print('importante')\n")
        delete(str(self.archivo()), confirm=True)

        v = listar_versiones()[0]
        self.assertEqual(v["accion"], "borrar")
        self.assertEqual(v["contenido_anterior"], "print('importante')\n")


class TestDeshacer(BaseVersiones):

    def test_deshacer_una_sobrescritura_devuelve_el_contenido_viejo(self):
        write_file(str(self.archivo()), "print('uno')\n")
        write_file(str(self.archivo()), "print('dos')\n", overwrite=True)

        r = deshacer_ultimo()

        self.assertTrue(r["success"])
        self.assertEqual(self.archivo().read_text(encoding="utf-8"), "print('uno')\n")

    def test_deshacer_una_creacion_borra_el_archivo(self):
        write_file(str(self.archivo()), "print('uno')\n")

        r = deshacer_ultimo()

        self.assertTrue(r["success"])
        self.assertFalse(self.archivo().exists())

    def test_deshacer_un_borrado_resucita_el_archivo(self):
        write_file(str(self.archivo()), "print('importante')\n")
        delete(str(self.archivo()), confirm=True)

        deshacer_ultimo()

        self.assertTrue(self.archivo().exists())
        self.assertEqual(self.archivo().read_text(encoding="utf-8"), "print('importante')\n")

    def test_se_puede_deshacer_varias_veces_hacia_atras(self):
        write_file(str(self.archivo()), "uno\n")
        write_file(str(self.archivo()), "dos\n", overwrite=True)
        write_file(str(self.archivo()), "tres\n", overwrite=True)

        deshacer_ultimo()
        self.assertEqual(self.archivo().read_text(encoding="utf-8"), "dos\n")
        deshacer_ultimo()
        self.assertEqual(self.archivo().read_text(encoding="utf-8"), "uno\n")

    def test_deshacer_sin_nada_pendiente_lo_dice_claro(self):
        r = deshacer_ultimo()

        self.assertFalse(r["success"])
        self.assertIn("nada", r["error"].lower())

    def test_lo_deshecho_no_se_puede_volver_a_deshacer(self):
        write_file(str(self.archivo()), "uno\n")
        deshacer_ultimo()

        r = deshacer_ultimo()

        self.assertFalse(r["success"])


class TestHistorial(BaseVersiones):

    def test_lo_mas_reciente_va_primero(self):
        write_file(str(self.archivo("a.py")), "a\n")
        write_file(str(self.archivo("b.py")), "b\n")

        v = listar_versiones()

        self.assertTrue(v[0]["path"].endswith("b.py"))
        self.assertTrue(v[1]["path"].endswith("a.py"))

    def test_cada_version_dice_de_forma_legible_que_paso(self):
        write_file(str(self.archivo()), "uno\n")

        self.assertIn("hola.py", listar_versiones()[0]["humano"])


if __name__ == "__main__":
    unittest.main()

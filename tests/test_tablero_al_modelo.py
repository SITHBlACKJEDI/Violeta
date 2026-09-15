# -*- coding: utf-8 -*-
"""Lo que el modelo LEE del tablero tiene que ser lo que hay en el tablero.

Alfa, 15 de septiembre, preguntando al chat qué tareas tenía. Violeta contestó:

    «Leí el tablero de tareas, dos veces, y sigue igual: todo sigue en
    pendiente. No hay nada marcado como hecho o verificado. […] Los 15 siguen
    sin empezar.»

Había 32 tareas, 4 en revisión y 1 en curso. Las dos mitades de la frase eran
falsas y ninguna la inventó el modelo: se las dio `TareasVer.para_modelo`, que
cortaba a 15 sin avisar y aplastaba los cinco estados a dos.

Un informe falso que suena seguro es peor que un error: no se nota. Por eso
esto se prueba desde el lado del modelo —lo que llega al prompt—, que es donde
vivía el fallo, y no desde `listar()`, que siempre estuvo bien.
"""
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

from core import tareas  # noqa: E402
from core.herramientas.varias import TareasVer  # noqa: E402


class ElTableroQueLeeElModelo(unittest.TestCase):

    # Se aísla parcheando `tareas.ARCHIVO`, igual que test_tareas_tools, y no
    # tocando `sys.modules`. Lo probé al revés y rompí dos pruebas suyas: al
    # sacar `core.tareas` del registro, el reimport crea un módulo NUEVO; el
    # suyo seguía parcheando el viejo y la herramienta leía el nuevo, así que
    # veían el tablero vacío por algo que no era cosa suya. Dos formas de
    # aislar lo mismo se pisan; una sola, no.
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="viotablero_"))
        p = patch.object(tareas, "ARCHIVO", self.dir / "tareas.json")
        p.start()
        self.addCleanup(p.stop)
        self.addCleanup(shutil.rmtree, self.dir, True)

    def _ver(self):
        return TareasVer().para_modelo({"success": True, **tareas.listar("", "")})

    def test_con_mas_de_40_dice_cuantas_no_caben(self):
        crear = tareas.crear
        for i in range(55):
            crear(f"tarea numero {i}", None, "normal", "")
        texto = self._ver()
        self.assertIn("55 en total", texto,
                      "corta la lista y no dice el total: el modelo afirmará "
                      "sobre 40 creyendo que las ha visto todas")
        # Se comprueba el NÚMERO, no la frase. La redacción se mudó a
        # `Herramienta.recorte()` para que las seis herramientas que recortan
        # digan lo mismo de la misma forma, y una prueba atada a la frase
        # literal se rompe en cada mejora de redacción sin que nada funcione
        # peor. Lo que no puede cambiar es que diga cuántas se dejó.
        self.assertIn("15", texto, "no dice cuántas tareas no enseña")

    def test_en_curso_no_se_presenta_como_pendiente(self):
        crear, mover = tareas.crear, tareas.mover
        r = crear("la que esta a medias", None, "normal", "")
        mover(r["tarea"]["id"], "en_curso")
        texto = self._ver()
        self.assertIn("en curso", texto,
                      "una tarea empezada sale como si no se hubiera tocado")

    def test_en_revision_tampoco(self):
        crear, mover = tareas.crear, tareas.mover
        r = crear("la que espera visto bueno", None, "normal", "")
        mover(r["tarea"]["id"], "en_revision")
        self.assertIn("revis", self._ver(),
                      "lo que espera revisión sale como sin empezar")

    def test_los_cinco_estados_tienen_nombre_propio(self):
        # La raíz del fallo: dos etiquetas para cinco estados. Si alguien
        # añade un sexto y no lo nombra, esto lo caza.
        ESTADOS, crear, mover = tareas.ESTADOS, tareas.crear, tareas.mover
        vistos = set()
        for e in ESTADOS:
            r = crear(f"una en {e}", None, "normal", "")
            mover(r["tarea"]["id"], e)
        texto = self._ver()
        ETI = tareas.ESTADO_ETIQUETA
        for e in ESTADOS:
            if f"[{ETI[e]}]" in texto:
                vistos.add(e)
        self.assertEqual(
            set(ESTADOS), vistos,
            f"estados que el modelo no puede distinguir: {set(ESTADOS)-vistos}")


if __name__ == "__main__":
    unittest.main()

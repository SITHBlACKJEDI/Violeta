# -*- coding: utf-8 -*-
"""El segundo cerebro: la estructura, la ingesta y la cola.

Alfa, 16 de septiembre de 2026: «hagamos tu recomendación primero CEREBRO DE
VIOLETA». Esto es el paso 1 de 4 del método de Karpathy adaptado a esta
máquina: crear el cerebro, meter documentos en `raw/`, y saber qué falta por
escribir. **Sin modelo.** Por eso se puede probar entero en milisegundos.

LAS TRES REGLAS SE PRUEBAN AQUÍ, y las tres están en el código y no en un
documento que alguien tenga que acordarse de leer:

1. `raw/` es sagrado. Ninguna función de escribir páginas llega ahí.
2. Cada afirmación lleva su cita. Sin citas no se guarda la página.
3. Todo cambio va al `log.md`.

POR QUÉ LA SEGUNDA ES LA IMPORTANTE. El 15 de septiembre Violeta, preguntada
por modelos, metió en una tabla dos que Alfa no tiene e inventó una diferencia
de velocidad entre dos que están medidos empatados. En un chat eso se corrige y
se olvida. **En una wiki se queda escrito, se reinyecta, y parece conocimiento
acumulado.** Una wiki con datos inventados es peor que no tener wiki.
"""
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))


class Base(unittest.TestCase):

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="viocereb_")
        self.datos = tempfile.mkdtemp(prefix="viodatos_")
        self._antes = (os.environ.get("VIOLETA_CEREBROS"),
                       os.environ.get("VIOLETA_DATA_DIR"))
        os.environ["VIOLETA_CEREBROS"] = self.dir
        os.environ["VIOLETA_DATA_DIR"] = self.datos
        self.addCleanup(self._restaurar)

        from core import cerebro_wiki
        self.cw = cerebro_wiki
        self.cw.crear("PRUEBA", sobre="Un cerebro de prueba.")

    def _restaurar(self):
        for clave, valor in zip(("VIOLETA_CEREBROS", "VIOLETA_DATA_DIR"), self._antes):
            if valor is None:
                os.environ.pop(clave, None)
            else:
                os.environ[clave] = valor
        shutil.rmtree(self.dir, ignore_errors=True)
        shutil.rmtree(self.datos, ignore_errors=True)

    def _doc(self, nombre="manual.md", texto=None):
        p = Path(self.dir) / nombre
        p.write_text(texto if texto is not None else (
            "# Manual\n\nTexto de entrada.\n\n"
            "## Valor intrínseco\n\nLo que la cosa vale por sí misma.\n\n"
            "## Margen de seguridad\n\nComprar por debajo de lo que vale.\n"
        ), encoding="utf-8")
        return str(p)


class Crear(Base):

    def test_deja_la_estructura_entera(self):
        base = Path(self.dir) / "PRUEBA"
        for sub in ("raw", "wiki/conceptos", "wiki/casos", "wiki/fuentes"):
            self.assertTrue((base / sub).is_dir(), sub)
        for f in ("VIOLETA.md", "wiki/index.md", "wiki/log.md"):
            self.assertTrue((base / f).is_file(), f)

    def test_las_reglas_estan_ESCRITAS_en_el_cerebro(self):
        # Para que Alfa las vea al abrir la boveda en Obsidian, y para que
        # sigan ahi cuando yo no este en la conversacion.
        t = (Path(self.dir) / "PRUEBA" / "VIOLETA.md").read_text(encoding="utf-8")
        self.assertIn("no consta", t.lower())
        self.assertIn("cita", t.lower())

    def test_no_pisa_uno_que_ya_existe(self):
        r = self.cw.crear("PRUEBA")
        self.assertFalse(r["success"])

    def test_NO_escribe_sobre_una_carpeta_que_ya_tiene_cosas(self):
        # Lo que casi pasa el 16 de septiembre: `C:/AI/BUNKER/VIOLETA` ya
        # existe y son 32 notas escritas a mano, con su propio VIOLETA.md. El
        # primer cerebro que habia que crear se llamaba «VIOLETA».
        d = Path(self.dir) / "MIAS"
        d.mkdir()
        (d / "VIOLETA.md").write_text("una nota de Alfa", encoding="utf-8")
        r = self.cw.crear("MIAS")
        self.assertFalse(r["success"])
        self.assertEqual((d / "VIOLETA.md").read_text(encoding="utf-8"),
                         "una nota de Alfa")

    def test_un_nombre_que_se_escapa_NO_se_escapa(self):
        # Un titulo lo propone el modelo. Uno que escriba `../../datos` no
        # esta atacando: esta repitiendo un patron que vio mil veces. Da igual
        # la intencion, el resultado seria el mismo.
        self.cw.crear("../fuera")
        self.assertFalse((Path(self.dir).parent / "fuera").exists())


class Ingerir(Base):

    def test_copia_a_raw_y_lo_deja_buscable(self):
        r = self.cw.ingerir("PRUEBA", self._doc())
        self.assertTrue(r["success"], r)
        self.assertTrue((Path(self.dir) / "PRUEBA" / "raw" / "manual.md").is_file())
        self.assertGreater(r["trozos"], 0)

    def test_el_ORIGINAL_sigue_donde_estaba(self):
        origen = self._doc()
        self.cw.ingerir("PRUEBA", origen)
        self.assertTrue(Path(origen).is_file(), "se movio en vez de copiar")

    def test_el_mismo_documento_dos_veces_es_UNA_copia(self):
        o = self._doc()
        self.cw.ingerir("PRUEBA", o)
        r = self.cw.ingerir("PRUEBA", o)
        self.assertTrue(r["success"])
        self.assertTrue(r["ya_estaba"])
        self.assertEqual(len(list((Path(self.dir) / "PRUEBA" / "raw").glob("*"))), 1)

    def test_pero_una_version_DISTINTA_no_se_pisa_sola(self):
        # Pisar el original en silencio es perderlo, y `raw/` existe justo
        # para que eso no pase.
        self.cw.ingerir("PRUEBA", self._doc())
        r = self.cw.ingerir("PRUEBA", self._doc(texto="# Otro\n\nOtra cosa.\n"))
        self.assertFalse(r["success"])
        self.assertIn("reemplazar", r["error"])

    def test_y_con_reemplazar_SI(self):
        self.cw.ingerir("PRUEBA", self._doc())
        r = self.cw.ingerir("PRUEBA", self._doc(texto="# Otro\n\nOtra cosa.\n"),
                            reemplazar=True)
        self.assertTrue(r["success"], r)

    def test_lo_que_no_da_texto_NO_deja_rastro_en_raw(self):
        # Un raw/ con un archivo ilegible es una fuente que parece existir.
        p = Path(self.dir) / "vacio.md"
        p.write_text("", encoding="utf-8")
        r = self.cw.ingerir("PRUEBA", str(p))
        self.assertFalse(r["success"])
        self.assertEqual(list((Path(self.dir) / "PRUEBA" / "raw").glob("*")), [])

    def test_lo_que_no_existe_lo_dice(self):
        r = self.cw.ingerir("PRUEBA", "C:/no/existe.md")
        self.assertFalse(r["success"])


class LaCola(Base):

    def test_sale_de_los_TITULOS_y_no_de_adivinar(self):
        self.cw.ingerir("PRUEBA", self._doc())
        titulos = {p["titulo"] for p in self.cw.pendientes("PRUEBA")}
        self.assertIn("Valor intrínseco", titulos)
        self.assertIn("Margen de seguridad", titulos)

    def test_lo_ya_escrito_SALE_de_la_cola(self):
        self.cw.ingerir("PRUEBA", self._doc())
        antes = len(self.cw.pendientes("PRUEBA"))
        self.cw.escribir_pagina("PRUEBA", "Valor intrínseco",
                                "Lo que vale por sí misma[^1].", ["manual.md"])
        self.assertEqual(len(self.cw.pendientes("PRUEBA")), antes - 1)

    def test_lo_que_sale_en_VARIOS_documentos_va_primero(self):
        # Probado con los 35 documentos reales de Violeta el 16 de septiembre:
        # 288 candidatos, y arriba «Lo que se arreglo» — un titulo de seccion
        # de una bitacora. A 45 s por pagina, tres horas y media escribiendo
        # basura bien citada.
        #
        # La señal es mecanica y no se equivoca: un titulo en varios
        # documentos es un concepto; uno en un solo documento es una seccion.
        self.cw.ingerir("PRUEBA", self._doc("uno.md", texto=(
            "# Uno\n\n## Valor intrínseco\n\nAlgo.\n\n"
            "## Lo que pasó el martes\n\nUn diario.\n")))
        self.cw.ingerir("PRUEBA", self._doc("dos.md", texto=(
            "# Dos\n\n## Valor intrínseco\n\nOtra vez.\n\n"
            "## Notas sueltas\n\nNada.\n")))
        cola = self.cw.pendientes("PRUEBA")
        self.assertEqual(cola[0]["titulo"], "Valor intrínseco")
        self.assertEqual(cola[0]["en"], 2)

    def test_pero_NO_se_tira_lo_de_un_solo_documento(self):
        # Puede ser perfectamente valido. Lo que no puede es salir antes.
        self.cw.ingerir("PRUEBA", self._doc())
        titulos = {p["titulo"] for p in self.cw.pendientes("PRUEBA")}
        self.assertIn("Margen de seguridad", titulos)

    def test_la_cola_NO_baila_entre_dos_llamadas(self):
        self.cw.ingerir("PRUEBA", self._doc())
        a = [p["titulo"] for p in self.cw.pendientes("PRUEBA")]
        b = [p["titulo"] for p in self.cw.pendientes("PRUEBA")]
        self.assertEqual(a, b)

    def test_la_hoja_de_la_fuente_se_declara_AUTOMATICA(self):
        # Es un inventario mecanico, no un resumen. Si no lo dijera, alguien
        # la leeria como si Violeta hubiera entendido el documento.
        self.cw.ingerir("PRUEBA", self._doc())
        t = (Path(self.dir) / "PRUEBA" / "wiki" / "fuentes" / "manual.md"
             ).read_text(encoding="utf-8")
        self.assertIn("automatico: true", t)
        self.assertIn("no lo ha leído nadie", t)


class LaCitaObligatoria(Base):
    """La regla que no se negocia."""

    def test_una_pagina_SIN_CITAS_no_se_guarda(self):
        r = self.cw.escribir_pagina("PRUEBA", "Inventada",
                                    "Esto suena muy bien y no lo dice nadie.",
                                    ["manual.md"])
        self.assertFalse(r["success"])
        self.assertIn("cita", r["error"].lower())
        self.assertFalse((Path(self.dir) / "PRUEBA" / "wiki" / "conceptos"
                          / "Inventada.md").exists())

    def test_una_cita_SIN_FUENTE_detras_tampoco(self):
        # Es peor que ninguna: parece comprobada.
        r = self.cw.escribir_pagina("PRUEBA", "Valor", "Vale mucho[^3].",
                                    ["manual.md"])
        self.assertFalse(r["success"])
        self.assertIn("[3]", r["error"])

    def test_con_su_cita_SI(self):
        r = self.cw.escribir_pagina("PRUEBA", "Valor",
                                    "Lo que la cosa vale por sí misma[^1].",
                                    ["manual.md, sección «Valor intrínseco»"])
        self.assertTrue(r["success"], r)
        t = self.cw.leer_pagina("PRUEBA", "Valor")["texto"]
        self.assertIn("[^1]: manual.md", t)

    def test_y_NO_CONSTA_tambien_pasa(self):
        # El hueco declarado es el precio de la regla, y es lo que la hace
        # util: una pagina que dice lo que no sabe se puede leer entera.
        r = self.cw.escribir_pagina("PRUEBA", "Hueco",
                                    "De las fuentes no consta nada sobre esto.",
                                    [])
        self.assertTrue(r["success"], r)

    def test_una_pagina_vacia_no(self):
        self.assertFalse(self.cw.escribir_pagina("PRUEBA", "X", "   ", ["a"])["success"])


class RawEsSagrado(Base):

    def test_no_se_puede_escribir_una_pagina_DENTRO_de_raw(self):
        r = self.cw.escribir_pagina("PRUEBA", "cualquiera", "Texto[^1].",
                                    ["f"], carpeta="raw")
        self.assertFalse(r["success"])

    def test_ni_saliendose_por_el_titulo(self):
        self.cw.ingerir("PRUEBA", self._doc())
        antes = (Path(self.dir) / "PRUEBA" / "raw" / "manual.md").read_text(encoding="utf-8")
        self.cw.escribir_pagina("PRUEBA", "../raw/manual", "Pisado[^1].", ["f"])
        self.assertEqual(
            (Path(self.dir) / "PRUEBA" / "raw" / "manual.md").read_text(encoding="utf-8"),
            antes, "se colo en raw/ por el titulo")


class ElIndice(Base):
    """Lo único que entra en el prompt."""

    def test_se_REGENERA_al_escribir_una_pagina(self):
        self.cw.escribir_pagina("PRUEBA", "Valor",
                                "Lo que la cosa vale por sí misma[^1].", ["m"])
        self.assertIn("[[Valor]]", self.cw.indice("PRUEBA"))

    def test_lleva_UNA_LINEA_de_que_tiene_cada_pagina(self):
        # Sin eso el indice dice que la pagina existe y no para que sirve, y
        # entonces hay que abrirlas todas — que es el problema del que se huia.
        self.cw.escribir_pagina("PRUEBA", "Valor",
                                "Lo que la cosa vale por sí misma[^1].", ["m"])
        linea = [l for l in self.cw.indice("PRUEBA").splitlines()
                 if "[[Valor]]" in l][0]
        self.assertIn("vale por sí misma", linea)

    def test_no_arrastra_el_frontmatter_ni_el_titulo(self):
        self.cw.escribir_pagina("PRUEBA", "Valor", "Prosa de verdad[^1].", ["m"])
        linea = [l for l in self.cw.indice("PRUEBA").splitlines()
                 if "[[Valor]]" in l][0]
        self.assertNotIn("cerebro:", linea)
        self.assertNotIn("actualizada", linea)
        self.assertIn("Prosa de verdad", linea)

    def test_una_pagina_BORRADA_desaparece_del_indice(self):
        # Un indice que manda a abrir paginas que no existen es peor que
        # ninguno.
        self.cw.escribir_pagina("PRUEBA", "Valor", "Texto[^1].", ["m"])
        (Path(self.dir) / "PRUEBA" / "wiki" / "conceptos" / "Valor.md").unlink()
        self.cw.escribir_pagina("PRUEBA", "Otra", "Texto[^1].", ["m"])
        self.assertNotIn("[[Valor]]", self.cw.indice("PRUEBA"))

    def test_es_PEQUEÑO(self):
        # Es lo que hace que el metodo funcione: si el indice no cabe en el
        # prompt, no hay metodo.
        for i in range(40):
            self.cw.escribir_pagina("PRUEBA", f"Concepto {i}",
                                    f"Explicación número {i} de algo[^1].", ["m"])
        self.assertLess(len(self.cw.indice("PRUEBA")), 4000,
                        "el indice ya no cabe en un prompt")


class ElRegistro(Base):

    def _log(self):
        return (Path(self.dir) / "PRUEBA" / "wiki" / "log.md").read_text(encoding="utf-8")

    def test_la_ingesta_queda_anotada(self):
        self.cw.ingerir("PRUEBA", self._doc())
        self.assertIn("manual.md", self._log())

    def test_y_la_pagina_tambien_diciendo_si_era_nueva(self):
        self.cw.escribir_pagina("PRUEBA", "Valor", "Texto[^1].", ["m"])
        self.cw.escribir_pagina("PRUEBA", "Valor", "Texto mejor[^1].", ["m"])
        log = self._log()
        self.assertIn("escrita [[Valor]]", log)
        self.assertIn("revisada [[Valor]]", log)

    def test_anotar_NUNCA_rompe_lo_que_registra(self):
        r = self.cw.anotar("no-existe-este-cerebro", "algo")
        self.assertIsNone(r)


class Estado(Base):

    def test_dice_lo_que_hay_y_que_sigue(self):
        self.cw.ingerir("PRUEBA", self._doc())
        e = self.cw.estado("PRUEBA")
        self.assertTrue(e["success"])
        self.assertEqual(e["documentos"], 1)
        self.assertEqual(e["paginas"], 0)
        self.assertGreater(e["pendientes"], 0)
        self.assertTrue(e["siguientes"])

    def test_de_uno_que_no_existe_lo_dice(self):
        self.assertFalse(self.cw.estado("NINGUNO")["success"])


if __name__ == "__main__":
    unittest.main()

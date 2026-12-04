"""Violeta escribe ofimatica, no solo la lee.

EL AGUJERO QUE TAPA ESTO (auditoria del 3 de diciembre de 2026): Violeta lee
.docx, .pdf, .xlsx y .pptx desde septiembre con `anydoc`, y no sabe escribir
ninguno. Solo .txt y .md. Para el papel de secretaria ese es el agujero mas
grande que tiene: una secretaria que lee contratos y no sabe mandar una carta.

LA FORMA QUE SE ELIGE: una sola herramienta, `ofi_escribir(ruta, contenido)`,
donde el contenido es MARKDOWN y el formato sale de la extension.

  * Es simetrico con lo que ya hay: `anydoc` convierte ofimatica -> markdown
    para leerla; esto convierte markdown -> ofimatica para escribirla. La misma
    moneda por las dos caras.
  * El modelo ya escribe markdown bien, todo el dia. Pedirle `{"filas": [...],
    "estilos": {...}}` es pedirle que acierte un esquema nuevo por cada formato,
    y con un modelo local de 30B eso se paga en fallos.
  * Son cuatro formatos y UNA herramienta mas en la lista, no cuatro. Ya hay 43.

LA PRUEBA DE VERDAD ES EL VIAJE DE IDA Y VUELTA. Comprobar que el archivo es un
zip con `word/` dentro solo dice que no es un .txt disfrazado. Un .docx puede
ser un zip perfecto con el XML roto, y entonces Word dice que esta danado y no
hay forma de saberlo desde aqui. Asi que lo que se comprueba es que `anydoc`
--la MISMA libreria con la que Violeta lo leera despues-- le saca el texto.

Si Violeta no puede leer lo que Violeta escribe, no esta escrito.
"""
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))


def _texto_de(ruta):
    """Lo lee con la misma libreria con la que lo leera Violeta."""
    import anydoc
    return anydoc.to_markdown(str(ruta))


class VIOLETA_ESCRIBE_UN_DOCX(unittest.TestCase):

    def setUp(self):
        try:
            import anydoc  # noqa: F401
        except ImportError:
            self.skipTest("anydoc no instalado")
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)

    def escribir(self, nombre, contenido):
        from core.ofimatica import escribir
        destino = self.dir / nombre
        r = escribir(str(destino), contenido)
        self.assertTrue(r.get("success"), r.get("error"))
        return destino

    def test_una_carta_con_su_texto_dentro(self):
        f = self.escribir("carta.docx",
                          "Estimada senora Ruiz:\n\n"
                          "Confirmamos el pedido 4471.")

        self.assertIn("Confirmamos el pedido 4471", _texto_de(f))

    def test_es_un_docx_de_verdad_y_no_un_txt_con_ese_nombre(self):
        f = self.escribir("carta.docx", "Hola")

        with zipfile.ZipFile(f) as z:
            dentro = z.namelist()
        self.assertIn("word/document.xml", dentro)
        self.assertIn("[Content_Types].xml", dentro)

    def test_el_xml_de_dentro_esta_bien_formado(self):
        """Un zip perfecto con el XML roto es un archivo que Word da por
        danado, y desde fuera parece correcto."""
        f = self.escribir("informe.docx", "# Informe\n\nTodo en orden.")

        with zipfile.ZipFile(f) as z:
            for parte in z.namelist():
                if parte.endswith(".xml") or parte.endswith(".rels"):
                    ET.fromstring(z.read(parte))

    def test_los_titulos_llegan_al_otro_lado(self):
        f = self.escribir("informe.docx",
                          "# Informe de diciembre\n\n"
                          "## Gastos\n\nTodo dentro del presupuesto.")

        texto = _texto_de(f)
        self.assertIn("Informe de diciembre", texto)
        self.assertIn("Gastos", texto)

    def test_una_lista_no_se_queda_por_el_camino(self):
        f = self.escribir("tareas.docx",
                          "Pendiente:\n\n- Pedir presupuestos\n"
                          "- Llamar a Marta\n- Cerrar el pedido")

        texto = _texto_de(f)
        for linea in ("Pedir presupuestos", "Llamar a Marta",
                      "Cerrar el pedido"):
            self.assertIn(linea, texto)

    def test_una_tabla_conserva_sus_celdas(self):
        f = self.escribir("gastos.docx",
                          "| Concepto | Importe |\n|---|---|\n"
                          "| Papeleria | 45 |\n| Mensajeria | 120 |")

        texto = _texto_de(f)
        self.assertIn("Papeleria", texto)
        self.assertIn("120", texto)

    def test_los_acentos_y_las_enes_llegan_enteros(self):
        """Es una secretaria espanola. Si esto falla, no sirve para nada."""
        f = self.escribir("carta.docx",
                          "Estimado señor Muñoz: le adjunto la información "
                          "del día 15 de enero.")

        self.assertIn("señor Muñoz", _texto_de(f))

    def test_un_ampersand_no_revienta_el_archivo(self):
        """EL FALLO CLASICO DE ESCRIBIR XML A MANO. Un `&` sin escapar deja un
        .docx que Word se niega a abrir, y el nombre del cliente es `Lopez &
        Hijos`. Pasa el primer dia."""
        f = self.escribir("carta.docx",
                          "Para Lopez & Hijos, S.L. <urgente> "
                          'y la clausula "tercera".')

        texto = _texto_de(f)
        self.assertIn("Lopez & Hijos", texto)
        self.assertIn("<urgente>", texto)

    def test_el_negrita_es_negrita_y_no_asteriscos_impresos(self):
        """Si no se interpreta el markdown, la carta sale con `**` a la vista
        y parece escrita por una maquina rota.

        ESTE SE MIRA POR DENTRO Y NO POR EL VIAJE DE IDA Y VUELTA, que es lo
        que se hace en todos los demas. `anydoc` devuelve markdown, asi que
        una negrita DE VERDAD le vuelve como `**4471**`: por ese lado no hay
        forma de distinguir «lo puso en negrita» de «imprimio los asteriscos».
        Hay que abrir el XML."""
        f = self.escribir("carta.docx",
                          "El pedido **4471** queda confirmado.")

        with zipfile.ZipFile(f) as z:
            doc = z.read("word/document.xml").decode("utf-8")

        self.assertIn("<w:b/>", doc)
        self.assertNotIn("**", doc)


class Y_CUANDO_NO_PUEDE_LO_DICE(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)

    def test_una_extension_que_no_sabe_no_deja_basura(self):
        """Peor que no escribirlo es dejar un archivo con ese nombre que
        luego nadie puede abrir."""
        from core.ofimatica import escribir
        destino = self.dir / "cosa.rtf"

        r = escribir(str(destino), "Hola")

        self.assertFalse(r.get("success"))
        self.assertFalse(destino.exists())

    def test_un_documento_vacio_no_se_escribe(self):
        """Un .docx en blanco parece que salio bien. Se descubre cuando ya se
        ha mandado."""
        from core.ofimatica import escribir
        destino = self.dir / "carta.docx"

        r = escribir(str(destino), "   \n\n  ")

        self.assertFalse(r.get("success"))
        self.assertFalse(destino.exists())

    def test_crea_la_carpeta_si_no_esta(self):
        """Michelle dira «guardalo en Clientes/Lopez». Que falle por una
        carpeta es ruido."""
        from core.ofimatica import escribir
        destino = self.dir / "Clientes" / "Lopez" / "carta.docx"

        r = escribir(str(destino), "Hola")

        self.assertTrue(r.get("success"), r.get("error"))
        self.assertTrue(destino.exists())

    def test_dice_donde_lo_dejo(self):
        """La respuesta tiene que llevar la ruta: el modelo se la repite a
        Michelle y ella tiene que poder abrirla."""
        from core.ofimatica import escribir
        destino = self.dir / "carta.docx"

        r = escribir(str(destino), "Hola")

        self.assertIn("carta.docx", str(r.get("ruta", "")))


if __name__ == "__main__":
    unittest.main(verbosity=2)


class Y_ESTA_ENCHUFADA(unittest.TestCase):
    """La mitad que este proyecto ha dejado suelta DIECISIETE veces.

    «La pieza esta construida y no esta enchufada»: un parser que nunca se
    importaba, un handoff que nunca ejecutaba, un modo agente de solo lectura.
    `core/ofimatica.py` puede ser perfecto y no servir de nada si el modelo no
    tiene una herramienta con la que llamarlo. Esto comprueba el cable.
    """

    def setUp(self):
        self.banco = RAIZ / "PruebaDespacho" / "enchufe"
        self.addCleanup(self._limpiar)

    def _limpiar(self):
        import shutil
        shutil.rmtree(RAIZ / "PruebaDespacho", ignore_errors=True)

    def herramienta(self):
        import core.herramientas.propias  # noqa: F401  (registra todas)
        from core.herramientas import buscar
        return buscar("ofi_escribir")

    def test_la_herramienta_existe_en_el_registro(self):
        self.assertIsNotNone(self.herramienta(),
                             "ofi_escribir no esta registrada")

    def test_y_el_modelo_la_VE_en_la_lista_que_lee(self):
        """Estar en el registro no basta: `herramientas_todas()` es lo que se
        le manda al modelo, y es otra funcion."""
        from core.agent_mode import herramientas_todas

        nombres = [t["name"] for t in herramientas_todas()]

        self.assertIn("ofi_escribir", nombres)

    def test_pide_permiso_antes_de_escribir(self):
        """Deja un archivo en el disco. Como fs_write."""
        self.assertTrue(self.herramienta().pide_permiso)

    def test_el_aviso_de_permiso_dice_DONDE_lo_va_a_dejar(self):
        """Es lo unico que Michelle ve antes de decir que si."""
        aviso = self.herramienta().para_humano(
            {"ruta": "C:/Trabajo/carta.docx", "contenido": "Hola"})

        self.assertIn("carta.docx", aviso)

    def test_escribe_de_verdad_cuando_se_la_llama(self):
        destino = self.banco / "carta.docx"

        r = self.herramienta().ejecutar(
            {"ruta": str(destino), "contenido": "# Carta\n\nConfirmado."},
            str(RAIZ))

        self.assertTrue(r.get("success"), r.get("error"))
        with zipfile.ZipFile(destino) as z:
            self.assertIn("word/document.xml", z.namelist())

    def test_NO_escribe_fuera_del_sandbox(self):
        """`core/ofimatica.py` no sabe nada de sandbox a proposito: es un
        modulo de formatos. El limite lo pone la herramienta, y si alguien se
        lo quita, esta prueba es la que avisa."""
        fuera = Path(tempfile.gettempdir()) / "violeta_se_escapo.docx"
        fuera.unlink(missing_ok=True)

        r = self.herramienta().ejecutar(
            {"ruta": str(fuera), "contenido": "Hola"}, str(RAIZ))

        self.assertFalse(r.get("success"))
        self.assertFalse(fuera.exists())


class VIOLETA_ESCRIBE_UN_XLSX(unittest.TestCase):
    """s4. Una hoja de calculo sale de una tabla de markdown.

    LA DIFERENCIA CON EL .docx, y es la que importa: en Word todo es texto;
    en Excel un numero que entra como texto NO SUMA. Y no avisa: la celda se
    ve igual, con el numero dentro, y la suma da cero o da menos de lo que
    toca. Para una secretaria que esta cuadrando gastos ese es el peor fallo
    posible, porque el resultado es creible.
    """

    def setUp(self):
        try:
            import anydoc  # noqa: F401
        except ImportError:
            self.skipTest("anydoc no instalado")
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)

    def escribir(self, nombre, contenido):
        from core.ofimatica import escribir
        destino = self.dir / nombre
        r = escribir(str(destino), contenido)
        self.assertTrue(r.get("success"), r.get("error"))
        return destino

    def hoja(self, f, n=1):
        with zipfile.ZipFile(f) as z:
            return z.read(f"xl/worksheets/sheet{n}.xml").decode("utf-8")

    def test_una_tabla_se_convierte_en_hoja(self):
        f = self.escribir("gastos.xlsx",
                          "| Concepto | Importe |\n|---|---|\n"
                          "| Papeleria | 45 |\n| Mensajeria | 120 |")

        texto = _texto_de(f)
        self.assertIn("Papeleria", texto)
        self.assertIn("Mensajeria", texto)

    def test_es_un_xlsx_de_verdad(self):
        f = self.escribir("gastos.xlsx", "| a | b |\n|---|---|\n| 1 | 2 |")

        with zipfile.ZipFile(f) as z:
            dentro = z.namelist()
        self.assertIn("xl/workbook.xml", dentro)
        self.assertIn("xl/worksheets/sheet1.xml", dentro)

    def test_el_xml_de_dentro_esta_bien_formado(self):
        f = self.escribir("gastos.xlsx",
                          "# Gastos\n\n| Concepto | Importe |\n|---|---|\n"
                          "| Papeleria | 45 |")

        with zipfile.ZipFile(f) as z:
            for parte in z.namelist():
                if parte.endswith(".xml") or parte.endswith(".rels"):
                    ET.fromstring(z.read(parte))

    def test_UN_NUMERO_ENTRA_COMO_NUMERO_Y_NO_COMO_TEXTO(self):
        """El fallo que hace que la suma de menos de lo que toca sin avisar."""
        f = self.escribir("gastos.xlsx",
                          "| Concepto | Importe |\n|---|---|\n"
                          "| Papeleria | 45 |")

        xml = self.hoja(f)

        # Una celda de texto lleva t="inlineStr"; una numerica no lleva `t`.
        self.assertIn("<v>45</v>", xml)
        self.assertNotIn('t="inlineStr"><is><t>45<', xml)

    def test_y_un_importe_con_coma_tambien_es_numero(self):
        """Es una secretaria espanola: escribe 45,50 y no 45.50."""
        f = self.escribir("gastos.xlsx",
                          "| Concepto | Importe |\n|---|---|\n"
                          "| Papeleria | 45,50 |")

        self.assertIn("<v>45.5</v>", self.hoja(f))

    def test_pero_un_importe_CON_MONEDA_se_queda_como_texto(self):
        """«45,00 EUR» no es un numero. Convertirlo a medias seria inventarse
        el dato, que es peor que dejarlo como lo escribieron."""
        f = self.escribir("gastos.xlsx",
                          "| Concepto | Importe |\n|---|---|\n"
                          "| Papeleria | 45,00 EUR |")

        self.assertIn("45,00 EUR", self.hoja(f))

    def test_una_formula_en_espanol_funciona_en_Excel(self):
        """El modelo escribe `=SUMA(...)` porque habla espanol. Excel guarda
        las funciones SIEMPRE en ingles dentro del archivo y las traduce al
        ensenarlas. Si se escribe SUMA tal cual, Michelle abre la hoja y ve
        #NOMBRE? donde tendria que estar el total."""
        f = self.escribir("gastos.xlsx",
                          "| Concepto | Importe |\n|---|---|\n"
                          "| Papeleria | 45 |\n| Total | =SUMA(B2:B2) |")

        xml = self.hoja(f)

        self.assertIn("<f>SUM(B2:B2)</f>", xml)
        self.assertNotIn("SUMA(", xml)

    def test_el_texto_de_fuera_de_la_tabla_no_se_pierde(self):
        """Un titulo o una nota sobre la tabla es informacion. Tirarla en
        silencio es la clase de fallo que se descubre tarde."""
        f = self.escribir("gastos.xlsx",
                          "# Gastos de diciembre\n\n"
                          "| Concepto | Importe |\n|---|---|\n| Papeleria | 45 |")

        self.assertIn("Gastos de diciembre", self.hoja(f))

    def test_los_acentos_llegan_enteros(self):
        f = self.escribir("gastos.xlsx",
                          "| Concepto | Importe |\n|---|---|\n"
                          "| Papelería y café | 45 |")

        self.assertIn("Papelería y café", _texto_de(f))

    def test_un_ampersand_no_revienta_la_hoja(self):
        f = self.escribir("gastos.xlsx",
                          "| Cliente | Importe |\n|---|---|\n"
                          "| Lopez & Hijos | 45 |")

        self.assertIn("Lopez & Hijos", _texto_de(f))

    def test_sin_ninguna_tabla_se_queja_en_vez_de_dejar_una_hoja_vacia(self):
        """Una hoja en blanco con el nombre correcto parece que salio bien."""
        from core.ofimatica import escribir
        destino = self.dir / "gastos.xlsx"

        r = escribir(str(destino), "Esto es un parrafo y ya.")

        self.assertFalse(r.get("success"))
        self.assertIn("tabla", (r.get("error") or "").lower())
        self.assertFalse(destino.exists())


class UNA_FORMULA_APUNTA_A_DONDE_EL_MODELO_CREE(unittest.TestCase):
    """El fallo que salio al abrir la hoja con un lector de Excel de verdad.

    El modelo escribe una tabla en markdown y una formula dentro. Pero NO
    PUEDE SABER en que fila de la hoja va a caer esa tabla: Violeta pone el
    titulo arriba y una fila en blanco de separacion. Para acertar tendria que
    simular el algoritmo de maquetado, que no conoce.

    Resultado medido: `=SUMA(C3:C6)` --escrito contando la tabla-- apuntaba al
    titulo y a tres filas corridas. El total salia MAL, con pinta de bien.

    LA REGLA, y va en la descripcion de la herramienta para que el modelo la
    lea: dentro de una tabla las referencias cuentan LA TABLA, con la cabecera
    como fila 1. Con `$` delante se refiere a la hoja de verdad.
    """

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)

    def hoja(self, contenido):
        from core.ofimatica import escribir
        destino = self.dir / "gastos.xlsx"
        r = escribir(str(destino), contenido)
        self.assertTrue(r.get("success"), r.get("error"))
        with zipfile.ZipFile(destino) as z:
            return z.read("xl/worksheets/sheet1.xml").decode("utf-8")

    def test_la_formula_se_corre_con_la_tabla(self):
        # Titulo (fila 1), blanco (2), cabecera (3), datos (4 y 5), total (6).
        xml = self.hoja("# Gastos\n\n| Concepto | Importe |\n|---|---|\n"
                        "| Papeleria | 45 |\n| Cafe | 18 |\n"
                        "| Total | =SUMA(B2:B3) |")

        self.assertIn("<f>SUM(B4:B5)</f>", xml)

    def test_sin_nada_delante_la_tabla_empieza_arriba_y_no_se_toca(self):
        xml = self.hoja("| Concepto | Importe |\n|---|---|\n"
                        "| Papeleria | 45 |\n| Total | =SUMA(B2:B2) |")

        self.assertIn("<f>SUM(B2:B2)</f>", xml)

    def test_con_dolar_se_refiere_a_la_hoja_tal_cual(self):
        """La salida de emergencia, por si alguna vez hace falta apuntar a una
        celda concreta de la hoja."""
        xml = self.hoja("# Gastos\n\n| Concepto | Importe |\n|---|---|\n"
                        "| Papeleria | 45 |\n| Total | =SUMA($B$4:$B$4) |")

        self.assertIn("<f>SUM($B$4:$B$4)</f>", xml)

    def test_la_hoja_trae_su_estilo_por_defecto(self):
        """Sin `cellStyles` el lector avisa de que al libro le falta el estilo
        por defecto. Un aviso al abrir un archivo que acaba de llegar hace que
        parezca roto aunque no lo este."""
        from core.ofimatica import escribir
        destino = self.dir / "g.xlsx"
        escribir(str(destino), "| a | b |\n|---|---|\n| 1 | 2 |")

        with zipfile.ZipFile(destino) as z:
            estilos = z.read("xl/styles.xml").decode("utf-8")

        self.assertIn("cellStyles", estilos)
        self.assertIn('builtinId="0"', estilos)


class EL_PAQUETE_ESTA_ENTERO(unittest.TestCase):
    """Word y Excel dicen «el archivo esta danado» y NO dicen por que.

    Escribiendo el paquete a mano hay dos formas de llegar a ese aviso, y las
    dos son invisibles mirando el archivo por fuera:

      1. `[Content_Types].xml` declara una parte que no esta en el zip.
      2. Una `Relationship` apunta a un `Target` que no existe.

    Las dos dan el mismo mensaje, y la primera vez que pasen va a ser en el
    ordenador de Michelle, con un documento que hay que mandar. Asi que se
    comprueban aqui, abriendo el paquete y siguiendo los cables.
    """

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)

    def revisar(self, nombre, contenido):
        import posixpath
        from core.ofimatica import escribir
        destino = self.dir / nombre
        r = escribir(str(destino), contenido)
        self.assertTrue(r.get("success"), r.get("error"))

        with zipfile.ZipFile(destino) as z:
            partes = set(z.namelist())

            tipos = ET.fromstring(z.read("[Content_Types].xml"))
            extensiones, declaradas = set(), set()
            for hijo in tipos:
                if hijo.tag.endswith("Default"):
                    extensiones.add(hijo.get("Extension").lower())
                elif hijo.tag.endswith("Override"):
                    parte = hijo.get("PartName").lstrip("/")
                    declaradas.add(parte)
                    self.assertIn(parte, partes,
                                  f"[Content_Types] nombra {parte}, que no esta")

            for parte in partes:
                if parte == "[Content_Types].xml" or parte in declaradas:
                    continue
                ext = parte.rsplit(".", 1)[-1].lower()
                self.assertIn(ext, extensiones,
                              f"{parte} esta en el paquete y nadie dice que es")

            for rels in [p for p in partes if p.endswith(".rels")]:
                base = rels.rsplit("_rels/", 1)[0]
                for rel in ET.fromstring(z.read(rels)):
                    objetivo = rel.get("Target", "")
                    if objetivo.startswith("http"):
                        continue
                    ruta = posixpath.normpath(base + objetivo)
                    self.assertIn(ruta, partes,
                                  f"{rels} apunta a {ruta}, que no esta")

    def test_el_docx_no_tiene_cables_sueltos(self):
        self.revisar("carta.docx",
                     "# Carta\n\nHola.\n\n- uno\n- dos\n\n"
                     "| a | b |\n|---|---|\n| 1 | 2 |")

    def test_el_xlsx_no_tiene_cables_sueltos(self):
        self.revisar("gastos.xlsx",
                     "# Gastos\n\n| Concepto | Importe |\n|---|---|\n"
                     "| Papeleria | 45 |\n| Total | =SUMA(B2:B2) |")

    def test_el_pptx_no_tiene_cables_sueltos(self):
        """El mas delicado de los tres: tres diapositivas, un patron, una
        disposicion y un tema, todos enlazados entre si. Diez partes y catorce
        cables, y si falta uno PowerPoint abre diciendo que lo ha reparado."""
        self.revisar("charla.pptx",
                     "# Uno\n\n- a\n- b\n\n# Dos\n\nTexto.\n\n# Tres\n")


class VIOLETA_ESCRIBE_UN_PPTX(unittest.TestCase):
    """s5. Una presentacion sale de markdown: cada titulo es una diapositiva.

    LA REGLA TIENE QUE SER PREDECIBLE porque la aplica el modelo a ciegas: un
    encabezado (#, ## o ###) abre una diapositiva y le da su titulo; lo que
    venga debajo --parrafos y vinetas-- es su cuerpo. Sin ningun encabezado no
    hay presentacion que valga, y se dice, en vez de dejar una diapositiva
    sola con todo el texto encima.

    POWERPOINT ES EL MAS ESTRICTO DE LOS TRES. Un .docx se abre con el
    documento y poco mas; un .pptx exige ademas un patron, una disposicion y
    un tema, los tres enlazados. Si falta un cable, abre diciendo que lo ha
    reparado --y eso, en una reunion, es peor que no llevar nada.
    """

    def setUp(self):
        try:
            import anydoc  # noqa: F401
        except ImportError:
            self.skipTest("anydoc no instalado")
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)

    def escribir(self, contenido, nombre="charla.pptx"):
        from core.ofimatica import escribir
        destino = self.dir / nombre
        r = escribir(str(destino), contenido)
        self.assertTrue(r.get("success"), r.get("error"))
        return destino

    TRES = ("# Estado del proyecto\n\nResumen de diciembre.\n\n"
            "# Lo hecho\n\n- Word y Excel\n- La bateria\n\n"
            "# Lo que falta\n\n- Agenda\n- Correo\n")

    def test_cada_titulo_es_una_diapositiva(self):
        f = self.escribir(self.TRES)

        with zipfile.ZipFile(f) as z:
            hojas = [n for n in z.namelist()
                     if n.startswith("ppt/slides/slide")
                     and n.endswith(".xml")]

        self.assertEqual(len(hojas), 3)

    def test_es_un_pptx_de_verdad_con_su_patron_y_su_tema(self):
        f = self.escribir(self.TRES)

        with zipfile.ZipFile(f) as z:
            dentro = z.namelist()
        self.assertIn("ppt/presentation.xml", dentro)
        self.assertIn("ppt/slideMasters/slideMaster1.xml", dentro)
        self.assertIn("ppt/slideLayouts/slideLayout1.xml", dentro)
        self.assertIn("ppt/theme/theme1.xml", dentro)

    def test_el_xml_de_dentro_esta_bien_formado(self):
        f = self.escribir(self.TRES)

        with zipfile.ZipFile(f) as z:
            for parte in z.namelist():
                if parte.endswith(".xml") or parte.endswith(".rels"):
                    ET.fromstring(z.read(parte))

    def test_los_titulos_y_las_vinetas_llegan_al_otro_lado(self):
        f = self.escribir(self.TRES)

        texto = _texto_de(f)
        for trozo in ("Estado del proyecto", "Lo hecho", "Lo que falta",
                      "Word y Excel", "Agenda", "Correo"):
            self.assertIn(trozo, texto)

    def test_los_acentos_y_el_ampersand_llegan_enteros(self):
        f = self.escribir("# Reunión con López & Hijos\n\n"
                          "- Revisión del año\n- Café y <pendientes>\n")

        texto = _texto_de(f)
        self.assertIn("Reunión con López & Hijos", texto)
        self.assertIn("Revisión del año", texto)

    def test_sin_ningun_titulo_se_queja_en_vez_de_hacer_una_sola(self):
        from core.ofimatica import escribir
        destino = self.dir / "charla.pptx"

        r = escribir(str(destino), "Un parrafo suelto y ya.")

        self.assertFalse(r.get("success"))
        self.assertIn("titulo", (r.get("error") or "").lower())
        self.assertFalse(destino.exists())

    def test_un_parrafo_NO_sale_con_vineta_y_una_lista_SI(self):
        """Salio generando una de verdad: la linea de fecha de la portada
        llevaba un punto gordo delante, como si fuera un apartado. Una
        presentacion con viñetas donde no van parece un borrador."""
        f = self.escribir("# Violeta\n\nEstado a 3 de diciembre\n\n"
                          "- Un punto\n- Otro punto\n")

        with zipfile.ZipFile(f) as z:
            xml = z.read("ppt/slides/slide1.xml").decode("utf-8")

        self.assertEqual(xml.count("buChar"), 2,
                         "las vinetas no coinciden con las lineas de lista")
        self.assertIn("Estado a 3 de diciembre", xml)

    def test_una_diapositiva_sin_cuerpo_tampoco_rompe(self):
        """Una portada es un titulo y nada mas, y es lo normal."""
        f = self.escribir("# Violeta\n\n# Lo que hace\n\n- Cosas\n")

        self.assertIn("Violeta", _texto_de(f))

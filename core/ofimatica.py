"""Violeta escribe ofimatica, no solo la lee.

EL AGUJERO QUE TAPA ESTO (auditoria del 3 de diciembre de 2026): Violeta lee
.docx, .pdf, .xlsx y .pptx desde septiembre con `anydoc`, y no sabe escribir
ninguno; solo .txt y .md. Para el papel de secretaria ese es el agujero mas
grande que tiene: una secretaria que lee contratos y no sabe mandar una carta.

LA ENTRADA ES MARKDOWN, Y LA EXTENSION DECIDE EL FORMATO.

  * Es simetrico con lo que ya hay. `anydoc` convierte ofimatica -> markdown
    para leerla; esto convierte markdown -> ofimatica para escribirla. La
    misma moneda por las dos caras, y el viaje de ida y vuelta se puede medir:
    si Violeta no puede leer lo que Violeta escribe, no esta escrito.
  * El modelo ya escribe markdown todo el dia. Pedirle un esquema distinto por
    cada formato es pedirle que acierte cuatro cosas nuevas, y con un modelo
    local eso se paga en fallos que ve Michelle, no nosotros.
  * Es UNA herramienta mas en la lista, no cuatro. Ya hay 43.

CERO DEPENDENCIAS NUEVAS, Y NO POR ahorrar. Un .docx es una carpeta comprimida
con XML dentro: `zipfile` y `re`, de la biblioteca estandar, bastan. La
alternativa era `python-docx`, que arrastra `lxml` --extension compilada-- y
Violeta se instala en el portatil de Michelle, donde una rueda que no exista
para su Python la deja sin cartas y sin saber por que. La regla de las cinco
dependencias del SPEC no se toca por esto.

LO QUE SE ESCAPA Y POR QUE. Escribir XML a mano se rompe SIEMPRE por lo mismo:
un `&` sin escapar deja un archivo que Word da por danado. El cliente se llama
«Lopez & Hijos». Por eso todo el texto pasa por `esc()`, incluidos los
caracteres de control, que XML prohibe y que llegan en cualquier copia y pega.

ESTO ES LA MITAD DE SALIDA de la Fase S: s3 (.docx) esta; s4 (.xlsx) y s5
(.pptx, pdf) entran aqui al lado, por la misma puerta y con la misma prueba.
"""
from __future__ import annotations

import re
import zipfile
from pathlib import Path

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
CT = "http://schemas.openxmlformats.org/package/2006/content-types"
PR = "http://schemas.openxmlformats.org/package/2006/relationships"
OFI = "application/vnd.openxmlformats-officedocument"

_CABECERA = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'

# --------------------------------------------------------------- el markdown

_TITULO = re.compile(r"^(#{1,6})\s+(.*)$")
_VINETA = re.compile(r"^\s*[-*+]\s+(.*)$")
_NUMERO = re.compile(r"^\s*\d+[.)]\s+(.*)$")
_FILA = re.compile(r"^\s*\|(.+)\|\s*$")
_SEPARADOR = re.compile(r"^\s*\|[\s:|-]+\|\s*$")
_REGLA = re.compile(r"^\s*([-*_])\1{2,}\s*$")


def bloques(texto: str) -> list[tuple]:
    """Markdown -> bloques. Un bloque es (que es, su contenido).

    Las lineas sueltas de un parrafo se unen con un espacio, como manda
    markdown: un salto de linea en el .md no es un salto en el documento.
    """
    salida: list[tuple] = []
    lineas = (texto or "").replace("\r\n", "\n").split("\n")
    parrafo: list[str] = []
    i = 0

    def cerrar():
        if parrafo:
            salida.append(("p", " ".join(parrafo)))
            parrafo.clear()

    while i < len(lineas):
        linea = lineas[i]
        if not linea.strip() or _REGLA.match(linea):
            cerrar()
            i += 1
            continue

        m = _TITULO.match(linea)
        if m:
            cerrar()
            salida.append((f"h{min(len(m.group(1)), 3)}", m.group(2).strip()))
            i += 1
            continue

        if _FILA.match(linea):
            cerrar()
            filas = []
            while i < len(lineas) and _FILA.match(lineas[i]):
                if not _SEPARADOR.match(lineas[i]):
                    crudo = lineas[i].strip().strip("|")
                    filas.append([c.strip() for c in crudo.split("|")])
                i += 1
            if filas:
                salida.append(("tabla", filas))
            continue

        m = _VINETA.match(linea)
        if m:
            cerrar()
            salida.append(("vineta", m.group(1).strip()))
            i += 1
            continue

        m = _NUMERO.match(linea)
        if m:
            cerrar()
            salida.append(("numero", m.group(1).strip()))
            i += 1
            continue

        parrafo.append(linea.strip())
        i += 1

    cerrar()
    return salida


# El guion bajo queda FUERA a proposito: en este proyecto los nombres lo
# llevan --agent_mode, fs_write-- y la cursiva con guiones bajos se comeria
# media linea cada vez que el modelo nombre un archivo.
_TROZOS = re.compile(
    r"(\*\*(?!\s).+?(?<!\s)\*\*|`[^`]+`|\*(?!\s)[^*]+?(?<!\s)\*)")


def trozos(texto: str) -> list[tuple[str, str]]:
    """Texto -> [(texto, estilo)], con estilo en '', 'b', 'i' o 'c'."""
    salida = []
    for t in _TROZOS.split(texto or ""):
        if not t:
            continue
        if t.startswith("**") and t.endswith("**"):
            salida.append((t[2:-2], "b"))
        elif t.startswith("`") and t.endswith("`"):
            salida.append((t[1:-1], "c"))
        elif t.startswith("*") and t.endswith("*"):
            salida.append((t[1:-1], "i"))
        else:
            salida.append((t, ""))
    return salida or [("", "")]


# XML prohibe los caracteres de control, y llegan en cualquier copia y pega.
# Un .docx con uno dentro no lo abre nada, y el aviso de Word no dice cual es.
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")


def esc(t: str) -> str:
    t = _CONTROL.sub("", str(t or ""))
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# -------------------------------------------------------------------- el docx

def _run(texto: str, estilo: str) -> str:
    rpr = ""
    if estilo == "b":
        rpr = "<w:rPr><w:b/></w:rPr>"
    elif estilo == "i":
        rpr = "<w:rPr><w:i/></w:rPr>"
    elif estilo == "c":
        rpr = '<w:rPr><w:rFonts w:ascii="Consolas" w:hAnsi="Consolas"/></w:rPr>'
    return f'<w:r>{rpr}<w:t xml:space="preserve">{esc(texto)}</w:t></w:r>'


def _p(texto: str, estilo: str = "", lista: int = 0) -> str:
    partes = []
    if estilo:
        partes.append(f'<w:pStyle w:val="{estilo}"/>')
    if lista:
        partes.append('<w:numPr><w:ilvl w:val="0"/>'
                      f'<w:numId w:val="{lista}"/></w:numPr>')
    ppr = "<w:pPr>" + "".join(partes) + "</w:pPr>" if partes else ""
    runs = "".join(_run(t, e) for t, e in trozos(texto))
    return f"<w:p>{ppr}{runs}</w:p>"


def _tabla(filas: list[list[str]]) -> str:
    ancho = max(len(f) for f in filas)
    lados = ("top", "left", "bottom", "right", "insideH", "insideV")
    bordes = "<w:tblBorders>" + "".join(
        f'<w:{lado} w:val="single" w:sz="4" w:space="0" w:color="BFBFBF"/>'
        for lado in lados) + "</w:tblBorders>"
    trs = []
    for n, fila in enumerate(filas):
        tcs = []
        for j in range(ancho):
            texto = fila[j] if j < len(fila) else ""
            # La primera fila es la cabecera, y va en negrita como en
            # cualquier tabla que haya hecho una persona.
            if n == 0 and texto and not texto.startswith("**"):
                texto = f"**{texto}**"
            tcs.append('<w:tc><w:tcPr><w:tcW w:w="0" w:type="auto"/></w:tcPr>'
                       + _p(texto) + "</w:tc>")
        trs.append("<w:tr>" + "".join(tcs) + "</w:tr>")
    pr = '<w:tblPr><w:tblW w:w="5000" w:type="pct"/>' + bordes + "</w:tblPr>"
    # Word EXIGE un parrafo despues de una tabla. Sin el, el documento abre
    # con el aviso de reparacion y parece roto aunque el texto este entero.
    return "<w:tbl>" + pr + "".join(trs) + "</w:tbl><w:p/>"


def _estilos() -> str:
    hs = ""
    for n, (tam, color) in enumerate(((32, "1F3864"), (26, "2F5496"),
                                      (24, "44546A")), 1):
        hs += (f'<w:style w:type="paragraph" w:styleId="Heading{n}">'
               f'<w:name w:val="heading {n}"/><w:basedOn w:val="Normal"/>'
               f'<w:pPr><w:keepNext/><w:outlineLvl w:val="{n - 1}"/>'
               '<w:spacing w:before="280" w:after="120"/></w:pPr>'
               f'<w:rPr><w:b/><w:sz w:val="{tam}"/>'
               f'<w:color w:val="{color}"/></w:rPr></w:style>')
    return (_CABECERA + f'<w:styles xmlns:w="{W}">'
            '<w:docDefaults><w:rPrDefault><w:rPr>'
            '<w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Calibri"/>'
            '<w:sz w:val="22"/></w:rPr></w:rPrDefault>'
            '<w:pPrDefault><w:pPr><w:spacing w:after="160" w:line="259" '
            'w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>'
            '<w:style w:type="paragraph" w:default="1" w:styleId="Normal">'
            '<w:name w:val="Normal"/></w:style>' + hs +
            '<w:style w:type="paragraph" w:styleId="ListParagraph">'
            '<w:name w:val="List Paragraph"/><w:basedOn w:val="Normal"/>'
            '<w:pPr><w:contextualSpacing/></w:pPr></w:style>'
            '</w:styles>')


def _numeracion() -> str:
    """Listas DE VERDAD, no una vineta escrita a mano delante del texto.

    Importa porque Michelle va a editar la carta: con una lista de verdad,
    pulsar Enter al final de un punto le da el siguiente. Con una vineta de
    mentira le da una linea suelta, y la herramienta parece rota.
    """
    def nivel(formato, texto):
        return ('<w:lvl w:ilvl="0"><w:start w:val="1"/>'
                f'<w:numFmt w:val="{formato}"/>'
                f'<w:lvlText w:val="{texto}"/><w:lvlJc w:val="left"/>'
                '<w:pPr><w:ind w:left="720" w:hanging="360"/></w:pPr></w:lvl>')

    return (_CABECERA + f'<w:numbering xmlns:w="{W}">'
            '<w:abstractNum w:abstractNumId="0">'
            + nivel("bullet", "&#8226;") + "</w:abstractNum>"
            '<w:abstractNum w:abstractNumId="1">'
            + nivel("decimal", "%1.") + "</w:abstractNum>"
            '<w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num>'
            '<w:num w:numId="2"><w:abstractNumId w:val="1"/></w:num>'
            "</w:numbering>")


def _cuerpo(bs: list[tuple]) -> str:
    fuera = []
    for que, dato in bs:
        if que == "tabla":
            fuera.append(_tabla(dato))
        elif que.startswith("h"):
            fuera.append(_p(dato, estilo="Heading" + que[1]))
        elif que == "vineta":
            fuera.append(_p(dato, estilo="ListParagraph", lista=1))
        elif que == "numero":
            fuera.append(_p(dato, estilo="ListParagraph", lista=2))
        else:
            fuera.append(_p(dato))
    return "".join(fuera)


def _escribir_docx(destino: Path, contenido: str) -> None:
    documento = (_CABECERA + f'<w:document xmlns:w="{W}"><w:body>'
                 + _cuerpo(bloques(contenido)) +
                 '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/>'
                 '<w:pgMar w:top="1134" w:right="1134" w:bottom="1134" '
                 'w:left="1134"/></w:sectPr></w:body></w:document>')
    tipos = (_CABECERA + f'<Types xmlns="{CT}">'
             '<Default Extension="rels" ContentType="application/'
             'vnd.openxmlformats-package.relationships+xml"/>'
             '<Default Extension="xml" ContentType="application/xml"/>'
             f'<Override PartName="/word/document.xml" ContentType="{OFI}.'
             'wordprocessingml.document.main+xml"/>'
             f'<Override PartName="/word/styles.xml" ContentType="{OFI}.'
             'wordprocessingml.styles+xml"/>'
             f'<Override PartName="/word/numbering.xml" ContentType="{OFI}.'
             'wordprocessingml.numbering+xml"/></Types>')
    raiz = (_CABECERA + f'<Relationships xmlns="{PR}">'
            f'<Relationship Id="rId1" Type="{R}/officeDocument" '
            'Target="word/document.xml"/></Relationships>')
    suyas = (_CABECERA + f'<Relationships xmlns="{PR}">'
             f'<Relationship Id="rId1" Type="{R}/styles" Target="styles.xml"/>'
             f'<Relationship Id="rId2" Type="{R}/numbering" '
             'Target="numbering.xml"/></Relationships>')

    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", tipos)
        z.writestr("_rels/.rels", raiz)
        z.writestr("word/document.xml", documento)
        z.writestr("word/_rels/document.xml.rels", suyas)
        z.writestr("word/styles.xml", _estilos())
        z.writestr("word/numbering.xml", _numeracion())


# -------------------------------------------------------------------- el xlsx

S = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"

# Excel guarda las funciones SIEMPRE en ingles dentro del archivo y las traduce
# al ensenarlas. El modelo habla espanol y escribe `=SUMA(...)`. Si se guarda
# tal cual, Michelle abre la hoja y ve #NOMBRE? donde tendria que estar el
# total --y el resto de la hoja esta bien, que es lo que hace que cueste verlo.
_FUNCIONES = {
    "SUMA": "SUM", "PROMEDIO": "AVERAGE", "CONTARA": "COUNTA",
    "CONTAR.SI": "COUNTIF", "SUMAR.SI": "SUMIF", "CONTAR": "COUNT",
    "MAXIMO": "MAX", "MINIMO": "MIN", "REDONDEAR": "ROUND",
    "CONCATENAR": "CONCATENATE", "BUSCARV": "VLOOKUP",
    "HOY": "TODAY", "AHORA": "NOW", "SI": "IF",
}

_ENTERO = re.compile(r"-?\d+(,\d+)?")
_DECIMAL = re.compile(r"-?\d+(\.\d+)?")
_MILES = re.compile(r"-?\d{1,3}(\.\d{3})+(,\d+)?")


class NoSePuede(Exception):
    """El contenido no sirve para este formato. No es un fallo: es un aviso."""


# Una referencia de celda: A1, $B$4, AA12. El `(?<![A-Za-z0-9_])` de delante y
# el `(?![A-Za-z0-9_(])` de detras son para no destrozar nombres de funcion:
# sin ellos, `LOG10(` se leeria como la celda LOG10 y saldria `LOG12(`.
_REF = re.compile(
    r"(?<![A-Za-z0-9_])(\$?)([A-Za-z]{1,3})(\$?)(\d+)(?![A-Za-z0-9_(])")


def _formula(f: str, desplazamiento: int = 0) -> str:
    """La formula de una celda, lista para el archivo.

    DOS COSAS, Y LAS DOS SE DESCUBRIERON ABRIENDO LA HOJA, no leyendo codigo.

    1. Excel guarda las funciones en INGLES. El modelo escribe `=SUMA(...)`
       porque habla espanol, y Michelle veria #NOMBRE? donde va el total.

    2. Dentro de una tabla, las referencias cuentan LA TABLA. El modelo
       escribe la tabla en markdown y no puede saber en que fila de la hoja
       va a caer --Violeta le pone el titulo encima y una fila en blanco--,
       asi que si contara la hoja acertaria solo por casualidad. Con la
       cabecera como fila 1, lo que escribe es lo que ve. Con `$` delante,
       se refiere a la hoja tal cual: la salida de emergencia.
    """
    for es in sorted(_FUNCIONES, key=len, reverse=True):
        f = re.sub(r"\b" + re.escape(es) + r"\s*\(",
                   _FUNCIONES[es] + "(", f, flags=re.IGNORECASE)

    if not desplazamiento:
        return f

    def correr(m):
        fila = m.group(4) if m.group(3) else str(int(m.group(4)) + desplazamiento)
        return f"{m.group(1)}{m.group(2)}{m.group(3)}{fila}"

    return _REF.sub(correr, f)


def celda(texto: str, desplazamiento: int = 0) -> tuple[str, str]:
    """Texto de una celda -> ('n'|'f'|'s', valor ya listo para el XML).

    LO QUE SE DECIDE AQUI ES SI UNA SUMA VA A DAR BIEN. En Excel un numero que
    entra como texto no suma, y no avisa: la celda se ve igual, con el numero
    dentro, y el total sale corto. Para quien esta cuadrando gastos ese es el
    peor fallo que hay, porque el resultado es creible.

    Y AL REVES, se es conservador a proposito: «45,00 EUR» NO es un numero.
    Adivinar que queria decir 45 seria inventarse el dato.
    """
    t = (texto or "").strip()
    if t.startswith("="):
        return ("f", _formula(t[1:], desplazamiento))
    if not t:
        return ("s", "")

    crudo = t.replace(" ", "")
    if _MILES.fullmatch(crudo):            # 1.234,56 -> 1234.56
        candidato = crudo.replace(".", "").replace(",", ".")
    elif _ENTERO.fullmatch(crudo):         # 45  o  45,50
        candidato = crudo.replace(",", ".")
    elif _DECIMAL.fullmatch(crudo):        # 45.50
        candidato = crudo
    else:
        return ("s", t)

    try:
        n = float(candidato)
    except ValueError:
        return ("s", t)
    return ("n", str(int(n)) if n.is_integer() else repr(n))


def columna(n: int) -> str:
    """1 -> A, 27 -> AA."""
    letras = ""
    while n > 0:
        n, resto = divmod(n - 1, 26)
        letras = chr(65 + resto) + letras
    return letras


def _c(ref: str, texto: str, negrita: bool = False,
       desplazamiento: int = 0) -> str:
    estilo = ' s="1"' if negrita else ""
    que, valor = celda(texto, desplazamiento)
    if que == "f":
        return f'<c r="{ref}"{estilo}><f>{esc(valor)}</f></c>'
    if que == "n":
        return f'<c r="{ref}"{estilo}><v>{valor}</v></c>'
    if not valor:
        return f'<c r="{ref}"{estilo}/>'
    return (f'<c r="{ref}"{estilo} t="inlineStr"><is><t xml:space="preserve">'
            f"{esc(valor)}</t></is></c>")


def _llano(texto: str) -> str:
    """El texto sin las marcas de markdown: en una celda `**45**` no es nada."""
    return "".join(t for t, _ in trozos(texto))


def _filas_de(bs: list[tuple]) -> list[tuple[list[str], bool, int]]:
    """Bloques -> filas de la hoja, (celdas, es_cabecera).

    TODO VA EN UNA SOLA HOJA, en el orden en que viene. Dos tablas bajo dos
    titulos salen una debajo de otra con su titulo delante, que es como se lee
    de un vistazo. Repartirlas en pestanas obliga a ir buscando.

    Y EL TEXTO DE FUERA DE LAS TABLAS NO SE TIRA. Un titulo o una nota es
    informacion; tirarla en silencio es de la clase de fallos que se descubren
    tarde y por casualidad.
    """
    filas: list[tuple[list[str], bool, int]] = []
    hubo_tabla = False
    for que, dato in bs:
        if que == "tabla":
            if filas:
                filas.append(([], False, 0))
            # La fila de la hoja donde va a caer la CABECERA de esta tabla.
            # Es lo que hace que una formula escrita contando la tabla acabe
            # apuntando a las celdas de verdad.
            base = len(filas) + 1
            for n, fila in enumerate(dato):
                filas.append(([_llano(c) for c in fila], n == 0, base))
            hubo_tabla = True
        elif que in ("vineta", "numero"):
            filas.append(([_llano(dato)], False, 0))
        elif que.startswith("h"):
            if filas:
                filas.append(([], False, 0))
            filas.append(([_llano(dato)], True, 0))
        else:
            filas.append(([_llano(dato)], False, 0))

    if not hubo_tabla:
        raise NoSePuede(
            "Para una hoja de calculo necesito al menos una tabla de markdown, "
            "con sus barras verticales: | Concepto | Importe | y debajo "
            "|---|---| y las filas. Si lo que quieres es un texto, pideme un "
            ".docx.")
    return filas


def _estilos_xlsx() -> str:
    return (_CABECERA + f'<styleSheet xmlns="{S}">'
            '<fonts count="2">'
            '<font><sz val="11"/><name val="Calibri"/></font>'
            '<font><b/><sz val="11"/><name val="Calibri"/></font></fonts>'
            # Excel EXIGE dos rellenos y que el segundo sea gray125. Sin eso
            # abre el archivo diciendo que lo ha tenido que reparar.
            '<fills count="2">'
            '<fill><patternFill patternType="none"/></fill>'
            '<fill><patternFill patternType="gray125"/></fill></fills>'
            '<borders count="1"><border/></borders>'
            '<cellStyleXfs count="1"><xf/></cellStyleXfs>'
            '<cellXfs count="2"><xf xfId="0"/>'
            '<xf xfId="0" fontId="1" applyFont="1"/></cellXfs>'
            # Sin esto el lector avisa de que al libro le falta el estilo por
            # defecto, y un aviso al abrir un archivo recien llegado hace que
            # parezca roto aunque no lo este.
            '<cellStyles count="1">'
            '<cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>'
            "</styleSheet>")


def _escribir_xlsx(destino: Path, contenido: str) -> None:
    filas = _filas_de(bloques(contenido))
    ancho = max((len(f) for f, _, _ in filas), default=1) or 1

    xml_filas = []
    for n, (celdas, cabecera, base) in enumerate(filas, 1):
        if not celdas:
            continue                      # fila en blanco: se salta el <row>
        corre = base - 1 if base else 0
        cs = "".join(_c(f"{columna(j)}{n}", c, cabecera, corre)
                     for j, c in enumerate(celdas, 1))
        xml_filas.append(f'<row r="{n}">{cs}</row>')

    hoja = (_CABECERA + f'<worksheet xmlns="{S}">'
            f'<cols><col min="1" max="{ancho}" width="20" '
            'customWidth="1"/></cols>'
            "<sheetData>" + "".join(xml_filas) + "</sheetData></worksheet>")

    # `fullCalcOnLoad`: las formulas se guardan SIN su resultado, asi que sin
    # esto Excel ensena las celdas de total en blanco hasta que alguien toca
    # algo. Parece que la formula no funciona.
    libro = (_CABECERA + f'<workbook xmlns="{S}" xmlns:r="{R}">'
             '<sheets><sheet name="Hoja1" sheetId="1" r:id="rId1"/></sheets>'
             '<calcPr calcId="0" fullCalcOnLoad="1"/></workbook>')
    tipos = (_CABECERA + f'<Types xmlns="{CT}">'
             '<Default Extension="rels" ContentType="application/'
             'vnd.openxmlformats-package.relationships+xml"/>'
             '<Default Extension="xml" ContentType="application/xml"/>'
             f'<Override PartName="/xl/workbook.xml" ContentType="{OFI}.'
             'spreadsheetml.sheet.main+xml"/>'
             f'<Override PartName="/xl/worksheets/sheet1.xml" ContentType='
             f'"{OFI}.spreadsheetml.worksheet+xml"/>'
             f'<Override PartName="/xl/styles.xml" ContentType="{OFI}.'
             'spreadsheetml.styles+xml"/></Types>')
    raiz = (_CABECERA + f'<Relationships xmlns="{PR}">'
            f'<Relationship Id="rId1" Type="{R}/officeDocument" '
            'Target="xl/workbook.xml"/></Relationships>')
    suyas = (_CABECERA + f'<Relationships xmlns="{PR}">'
             f'<Relationship Id="rId1" Type="{R}/worksheet" '
             'Target="worksheets/sheet1.xml"/>'
             f'<Relationship Id="rId2" Type="{R}/styles" '
             'Target="styles.xml"/></Relationships>')

    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", tipos)
        z.writestr("_rels/.rels", raiz)
        z.writestr("xl/workbook.xml", libro)
        z.writestr("xl/_rels/workbook.xml.rels", suyas)
        z.writestr("xl/worksheets/sheet1.xml", hoja)
        z.writestr("xl/styles.xml", _estilos_xlsx())


# -------------------------------------------------------------------- el pptx

A = "http://schemas.openxmlformats.org/drawingml/2006/main"
P = "http://schemas.openxmlformats.org/presentationml/2006/main"

# Una diapositiva 16:9, en EMU, que es la unidad de OOXML (914.400 por pulgada).
_ANCHO, _ALTO = 12192000, 6858000


def _diapositivas(bs: list[tuple]) -> list[tuple[str, list[tuple[bool, str]]]]:
    """Bloques -> [(titulo, lineas del cuerpo)].

    UN ENCABEZADO ABRE UNA DIAPOSITIVA. La regla la aplica el modelo a ciegas,
    asi que tiene que ser de las que se dicen en una linea y no fallan: #, ##
    o ### empiezan una diapositiva y le dan el titulo; lo de debajo es su
    cuerpo.

    Lo que venga ANTES del primer encabezado no se tira --tirar texto en
    silencio es de los fallos que se descubren tarde-- sino que se le pone de
    entrada a la primera.
    """
    slides: list[tuple[str, list[tuple[bool, str]]]] = []
    antes: list[tuple[bool, str]] = []
    cuerpo: list[tuple[bool, str]] = []
    titulo = None

    def cerrar():
        if titulo is not None:
            slides.append((titulo, list(cuerpo)))
        cuerpo.clear()

    for que, dato in bs:
        if que.startswith("h"):
            cerrar()
            titulo = _llano(dato)
            if not slides and antes:
                cuerpo.extend(antes)
                antes.clear()
            continue
        # LA VINETA SOLO DONDE HABIA LISTA. Ponersela a todo deja la linea
        # de fecha de una portada con un punto gordo delante, como si fuera
        # un apartado, y la presentacion parece un borrador.
        if que == "tabla":
            # Una tabla de verdad en PowerPoint es otro bloque entero de XML.
            # Aqui se pone en texto, con sus barras, que se lee igual y no
            # finge ser algo que no es.
            lineas = [(True, " | ".join(_llano(c) for c in fila))
                      for fila in dato]
        else:
            lineas = [(que in ("vineta", "numero"), _llano(dato))]
        (cuerpo if titulo is not None else antes).extend(
            (v, t) for v, t in lineas if t)
    cerrar()

    if not slides:
        raise NoSePuede(
            "Para una presentacion necesito al menos un titulo con almohadilla: "
            "cada «# Lo que sea» abre una diapositiva, y lo que pongas debajo "
            "es su contenido. Si lo que quieres es un texto corrido, pideme un "
            ".docx.")
    return slides


def _parrafo_pptx(texto: str, vineta: bool, tam: int) -> str:
    ppr = ('<a:pPr marL="285750" indent="-285750">'
           '<a:buChar char="&#8226;"/></a:pPr>') if vineta else "<a:pPr/>"
    return (f"<a:p>{ppr}<a:r>"
            f'<a:rPr lang="es-ES" sz="{tam}" dirty="0"/>'
            f"<a:t>{esc(texto)}</a:t></a:r></a:p>")


def _caja(ident: int, nombre: str, x: int, y: int, cx: int, cy: int,
          parrafos: str) -> str:
    return (f"<p:sp><p:nvSpPr>"
            f'<p:cNvPr id="{ident}" name="{nombre}"/>'
            f"<p:cNvSpPr><a:spLocks noGrp=\"1\"/></p:cNvSpPr><p:nvPr/>"
            f"</p:nvSpPr><p:spPr>"
            f'<a:xfrm><a:off x="{x}" y="{y}"/>'
            f'<a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
            f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr>'
            f'<p:txBody><a:bodyPr wrap="square"><a:normAutofit/></a:bodyPr>'
            f"<a:lstStyle/>{parrafos}</p:txBody></p:sp>")


def _hoja_pptx(titulo: str, lineas: list[tuple[bool, str]]) -> str:
    cabecera = (f'<a:p><a:pPr/><a:r><a:rPr lang="es-ES" sz="3600" b="1"/>'
                f"<a:t>{esc(titulo)}</a:t></a:r></a:p>")
    cuerpo = "".join(_parrafo_pptx(t, v, 2000)
                     for v, t in lineas) or "<a:p/>"
    vacio = ('<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/>'
             "</p:nvGrpSpPr><p:grpSpPr/>")
    return (_CABECERA + f'<p:sld xmlns:a="{A}" xmlns:r="{R}" xmlns:p="{P}">'
            "<p:cSld><p:spTree>" + vacio
            + _caja(2, "Titulo", 838200, 457200, 10515600, 1143000, cabecera)
            + _caja(3, "Cuerpo", 838200, 1828800, 10515600, 4267200, cuerpo)
            + "</p:spTree></p:cSld>"
            "<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>")


def _tema() -> str:
    acentos = ("7C4DFF", "4A90D9", "5BB974", "F2B544", "E8734A", "9C5BD4")
    colores = "".join(f"<a:accent{n}><a:srgbClr val=\"{c}\"/></a:accent{n}>"
                      for n, c in enumerate(acentos, 1))
    tres = lambda x: x * 3   # noqa: E731
    return (_CABECERA + f'<a:theme xmlns:a="{A}" name="Violeta">'
            '<a:themeElements><a:clrScheme name="Violeta">'
            '<a:dk1><a:sysClr val="windowText" lastClr="000000"/></a:dk1>'
            '<a:lt1><a:sysClr val="window" lastClr="FFFFFF"/></a:lt1>'
            '<a:dk2><a:srgbClr val="1F3864"/></a:dk2>'
            '<a:lt2><a:srgbClr val="EEECE1"/></a:lt2>' + colores +
            '<a:hlink><a:srgbClr val="0563C1"/></a:hlink>'
            '<a:folHlink><a:srgbClr val="954F72"/></a:folHlink>'
            "</a:clrScheme>"
            '<a:fontScheme name="Violeta">'
            '<a:majorFont><a:latin typeface="Calibri Light"/>'
            '<a:ea typeface=""/><a:cs typeface=""/></a:majorFont>'
            '<a:minorFont><a:latin typeface="Calibri"/>'
            '<a:ea typeface=""/><a:cs typeface=""/></a:minorFont>'
            "</a:fontScheme>"
            # Los tres de cada lista no son decoracion: PowerPoint cuenta con
            # que haya exactamente tres y se queja si faltan.
            '<a:fmtScheme name="Violeta"><a:fillStyleLst>'
            + tres('<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>')
            + "</a:fillStyleLst><a:lnStyleLst>"
            + tres('<a:ln w="6350"><a:solidFill>'
                   '<a:schemeClr val="phClr"/></a:solidFill></a:ln>')
            + "</a:lnStyleLst><a:effectStyleLst>"
            + tres("<a:effectStyle><a:effectLst/></a:effectStyle>")
            + "</a:effectStyleLst><a:bgFillStyleLst>"
            + tres('<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>')
            + "</a:bgFillStyleLst></a:fmtScheme>"
            "</a:themeElements></a:theme>")


_MAPA_COLOR = ('<p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" '
               'accent1="accent1" accent2="accent2" accent3="accent3" '
               'accent4="accent4" accent5="accent5" accent6="accent6" '
               'hlink="hlink" folHlink="folHlink"/>')
_ARBOL_VACIO = ('<p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/>'
                "<p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr/>"
                "</p:spTree>")


def _escribir_pptx(destino: Path, contenido: str) -> None:
    slides = _diapositivas(bloques(contenido))
    n = len(slides)

    presentacion = (
        _CABECERA + f'<p:presentation xmlns:a="{A}" xmlns:r="{R}" '
        f'xmlns:p="{P}">'
        f'<p:sldMasterIdLst><p:sldMasterId id="2147483648" '
        f'r:id="rId{n + 1}"/></p:sldMasterIdLst><p:sldIdLst>'
        + "".join(f'<p:sldId id="{255 + i}" r:id="rId{i}"/>'
                  for i in range(1, n + 1))
        + f'</p:sldIdLst><p:sldSz cx="{_ANCHO}" cy="{_ALTO}"/>'
        '<p:notesSz cx="6858000" cy="9144000"/></p:presentation>')

    rels_pres = (_CABECERA + f'<Relationships xmlns="{PR}">'
                 + "".join(f'<Relationship Id="rId{i}" Type="{R}/slide" '
                           f'Target="slides/slide{i}.xml"/>'
                           for i in range(1, n + 1))
                 + f'<Relationship Id="rId{n + 1}" Type="{R}/slideMaster" '
                 'Target="slideMasters/slideMaster1.xml"/>'
                 + f'<Relationship Id="rId{n + 2}" Type="{R}/theme" '
                 'Target="theme/theme1.xml"/></Relationships>')

    patron = (_CABECERA + f'<p:sldMaster xmlns:a="{A}" xmlns:r="{R}" '
              f'xmlns:p="{P}"><p:cSld>' + _ARBOL_VACIO + "</p:cSld>"
              + _MAPA_COLOR +
              '<p:sldLayoutIdLst><p:sldLayoutId id="2147483649" '
              'r:id="rId1"/></p:sldLayoutIdLst></p:sldMaster>')
    rels_patron = (_CABECERA + f'<Relationships xmlns="{PR}">'
                   f'<Relationship Id="rId1" Type="{R}/slideLayout" '
                   'Target="../slideLayouts/slideLayout1.xml"/>'
                   f'<Relationship Id="rId2" Type="{R}/theme" '
                   'Target="../theme/theme1.xml"/></Relationships>')

    disposicion = (_CABECERA + f'<p:sldLayout xmlns:a="{A}" xmlns:r="{R}" '
                   f'xmlns:p="{P}" type="titleOnly" preserve="1">'
                   '<p:cSld name="Titulo y contenido">' + _ARBOL_VACIO +
                   "</p:cSld><p:clrMapOvr><a:masterClrMapping/>"
                   "</p:clrMapOvr></p:sldLayout>")
    rels_disposicion = (_CABECERA + f'<Relationships xmlns="{PR}">'
                        f'<Relationship Id="rId1" Type="{R}/slideMaster" '
                        'Target="../slideMasters/slideMaster1.xml"/>'
                        "</Relationships>")
    rels_hoja = (_CABECERA + f'<Relationships xmlns="{PR}">'
                 f'<Relationship Id="rId1" Type="{R}/slideLayout" '
                 'Target="../slideLayouts/slideLayout1.xml"/></Relationships>')

    tipos = (_CABECERA + f'<Types xmlns="{CT}">'
             '<Default Extension="rels" ContentType="application/'
             'vnd.openxmlformats-package.relationships+xml"/>'
             '<Default Extension="xml" ContentType="application/xml"/>'
             f'<Override PartName="/ppt/presentation.xml" ContentType='
             f'"{OFI}.presentationml.presentation.main+xml"/>'
             f'<Override PartName="/ppt/slideMasters/slideMaster1.xml" '
             f'ContentType="{OFI}.presentationml.slideMaster+xml"/>'
             f'<Override PartName="/ppt/slideLayouts/slideLayout1.xml" '
             f'ContentType="{OFI}.presentationml.slideLayout+xml"/>'
             + "".join(f'<Override PartName="/ppt/slides/slide{i}.xml" '
                       f'ContentType="{OFI}.presentationml.slide+xml"/>'
                       for i in range(1, n + 1))
             + f'<Override PartName="/ppt/theme/theme1.xml" ContentType='
             f'"{OFI}.theme+xml"/></Types>')
    raiz = (_CABECERA + f'<Relationships xmlns="{PR}">'
            f'<Relationship Id="rId1" Type="{R}/officeDocument" '
            'Target="ppt/presentation.xml"/></Relationships>')

    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", tipos)
        z.writestr("_rels/.rels", raiz)
        z.writestr("ppt/presentation.xml", presentacion)
        z.writestr("ppt/_rels/presentation.xml.rels", rels_pres)
        z.writestr("ppt/slideMasters/slideMaster1.xml", patron)
        z.writestr("ppt/slideMasters/_rels/slideMaster1.xml.rels", rels_patron)
        z.writestr("ppt/slideLayouts/slideLayout1.xml", disposicion)
        z.writestr("ppt/slideLayouts/_rels/slideLayout1.xml.rels",
                   rels_disposicion)
        z.writestr("ppt/theme/theme1.xml", _tema())
        for i, (titulo, lineas) in enumerate(slides, 1):
            z.writestr(f"ppt/slides/slide{i}.xml", _hoja_pptx(titulo, lineas))
            z.writestr(f"ppt/slides/_rels/slide{i}.xml.rels", rels_hoja)


# ------------------------------------------------------------------ la puerta

FORMATOS = {".docx": _escribir_docx, ".xlsx": _escribir_xlsx,
            ".pptx": _escribir_pptx}


def escribir(ruta: str, contenido: str) -> dict:
    """Escribe `contenido` (markdown) en `ruta`. La extension elige formato."""
    p = Path(str(ruta or "").strip())
    if not str(ruta or "").strip() or not p.suffix:
        return {"success": False,
                "error": "Dame la ruta completa con su extension, por ejemplo "
                         "C:/Trabajo/carta.docx"}

    hacer = FORMATOS.get(p.suffix.lower())
    if not hacer:
        se = ", ".join(sorted(FORMATOS))
        return {"success": False,
                "error": f"Todavia no se escribir {p.suffix}. Hoy se: {se}. "
                         "Para texto plano (.md, .txt, .html, .svg) usa "
                         "fs_write."}

    # UN DOCUMENTO VACIO PARECE QUE SALIO BIEN. Se descubre cuando ya se ha
    # mandado, y entonces el error es de quien lo mando.
    if not (contenido or "").strip():
        return {"success": False,
                "error": "El documento esta vacio. Escribe el contenido en "
                         "markdown y vuelve a llamarme."}

    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        hacer(p, contenido)
    except NoSePuede as e:
        # El contenido no sirve para este formato. El mensaje es para el
        # modelo, que puede arreglarlo solo y volver a intentarlo.
        try:
            p.unlink(missing_ok=True)
        except Exception:
            pass
        return {"success": False, "error": str(e)}
    except Exception as e:
        # Medio archivo es peor que ninguno: tiene el nombre bueno y no abre,
        # asi que parece que la culpa es de Word.
        try:
            p.unlink(missing_ok=True)
        except Exception:
            pass
        return {"success": False, "error": f"No pude escribirlo: {e}"}

    return {"success": True, "ruta": str(p),
            "formato": p.suffix.lower().lstrip("."),
            "bytes": p.stat().st_size,
            "bloques": len(bloques(contenido))}

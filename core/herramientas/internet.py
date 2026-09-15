"""Las seis herramientas de internet, cada una en su sitio.

Migradas el 2026-09-07 desde las cinco cadenas de `agent_mode.py` (SPEC §5.1),
tercer y último lote junto con `ejecucion.py`. Misma regla: MISMO
COMPORTAMIENTO, MISMOS TEXTOS. Lo que hace cada una vive en `core/web.py`;
aquí solo está cómo se declara, cómo se muestra y cómo se resume.

Un detalle que se conserva a propósito en `web_cambio`: SIN DEFECTOS en `de` y
`a`. El 2026-09-02 el modelo la llamó sin argumentos y salió «1 USD = 3212.46
COP» con un tick verde: una respuesta segura a una pregunta que nadie había
hecho. El vacío tiene que fallar, no adivinar.
"""
from __future__ import annotations

from .base import Herramienta


def _r(resultado: dict) -> dict:
    return resultado.get("result", resultado) if isinstance(resultado, dict) else {}


class WebBuscar(Herramienta):
    nombre = "web_buscar"
    descripcion = ("Busca INFORMACION fuera de esta maquina. Es la que se usa "
                   "cuando Alfa dice 'busca' y lo que sigue no es un archivo "
                   "suyo. No confundir con fs_search, que solo busca nombres "
                   "de archivo en su disco.\n"
                   "TIENES VARIAS FUENTES: si en una no encuentras, PRUEBA "
                   "OTRA antes de rendirte.\n"
                   "  marginalia  buscador web, lo general y lo tecnico\n"
                   "  wikipedia   enciclopedia (que es algo, quien fue alguien)\n"
                   "  codigo      Stack Overflow: dudas de programacion\n"
                   "  repos       GitHub: proyectos y librerias\n"
                   "  papers      arXiv: articulos cientificos\n"
                   "  paquete     PyPI: version exacta de un paquete Python\n"
                   "Sin 'fuente' las prueba en cadena. Con web_fuentes ves "
                   "todas y cuales estan configuradas.")
    args = {"consulta": "string",
            "fuente": "vacio para automatico, o una de la lista de arriba",
            "maximo": "int opcional (1-10, por defecto 5)"}
    icono = "🔎"

    def ejecutar(self, args, cwd):
        from ..web import buscar
        return buscar(args.get("consulta", ""), args.get("maximo", 5),
                      args.get("fuente", ""))

    def para_humano(self, args):
        donde = args.get("fuente") or ""
        return f"Buscar{' en ' + donde if donde else ''}: {args.get('consulta', '?')}"

    def para_modelo(self, resultado, tope=800):
        r = _r(resultado)
        res = r.get("resultados", [])
        if not res:
            return f"(sin resultados para '{r.get('consulta', '')}')"
        cabecera = f"[fuente: {r.get('fuente', '?')}]"
        if r.get("aviso"):
            cabecera += "\n" + r["aviso"]
        cuerpo = "\n\n".join(
            f"{x['titulo']}\n{x['url']}\n{x['resumen'][:200]}" for x in res)
        return cabecera + "\n" + cuerpo

    def resumen(self, resultado):
        r = _r(resultado)
        return f"{r.get('total', 0)} resultado(s) de {r.get('fuente', '?')}"


class WebFuentes(Herramienta):
    nombre = "web_fuentes"
    descripcion = ("Que fuentes tienes para buscar, para que sirve cada una y "
                   "cuales estan configuradas. Miralo cuando en una fuente no "
                   "encuentres algo, para saber donde mas puedes probar.")
    args = {}
    icono = "🔎"

    def ejecutar(self, args, cwd):
        from ..web import fuentes
        return {"success": True, "fuentes": fuentes()}

    def para_humano(self, args):
        return "Ver que fuentes tiene para buscar"

    def para_modelo(self, resultado, tope=800):
        fs = _r(resultado).get("fuentes", [])
        return "\n".join(
            f"- {f['nombre']}: {f['para']}"
            + ("" if f["disponible"] else " [SIN CONFIGURAR]")
            for f in fs)

    def resumen(self, resultado):
        fs = _r(resultado).get("fuentes", [])
        return f"{sum(1 for f in fs if f['disponible'])} de {len(fs)} fuentes listas"


class WebCambio(Herramienta):
    nombre = "web_cambio"
    descripcion = ("Cuanto vale una cosa en otra, HOY y exacto: divisas, "
                   "ORO y PLATA, y cripto. 'a cuanto esta el dolar' -> "
                   "de=USD a=COP. 'el XAUUSD' o 'el precio del oro' -> "
                   "de=XAU a=USD. Bitcoin -> de=BTC a=USD. Tambien XAG "
                   "plata, XPT platino, XPD paladio, ETH, SOL, XRP, DOGE. "
                   "Esto NO se busca: se consulta, y sale el numero de "
                   "verdad. No la llames sin 'de' y 'a'.")
    args = {"de": "USD | XAU | BTC ...", "a": "COP | USD ...",
            "cantidad": "numero opcional"}
    icono = "💱"

    def ejecutar(self, args, cwd):
        from ..web import cambio
        # Sin defectos: ver la cabecera del módulo.
        return cambio(args.get("de", ""), args.get("a", ""), args.get("cantidad", 1))

    def para_humano(self, args):
        return f"Consultar {args.get('de', '?')} a {args.get('a', '?')}"

    def para_modelo(self, resultado, tope=800):
        r = _r(resultado)
        que = f" [{r.get('que')}]" if r.get("que") else ""
        cuando = f" Dato de {r.get('fecha')}." if r.get("fecha") else ""
        return (f"{r.get('cantidad')} {r.get('de')}{que} = {r.get('total'):.2f} "
                f"{r.get('a')} (1 {r.get('de')} = {r.get('valor'):.4f} "
                f"{r.get('a')}).{cuando} Fuente {r.get('fuente')}.")

    def resumen(self, resultado):
        r = _r(resultado)
        return f"1 {r.get('de')} = {r.get('valor', 0):.2f} {r.get('a')}"


class WebNoticias(Herramienta):
    nombre = "web_noticias"
    descripcion = ("Titulares de hoy sobre un tema, o los generales si no se "
                   "dice tema. Para actualidad usa esto: buscar no sirve, "
                   "porque el buscador no indexa noticias de hoy.")
    args = {"tema": "string opcional", "maximo": "int opcional"}
    icono = "📰"

    def ejecutar(self, args, cwd):
        from ..web import noticias
        return noticias(args.get("tema", ""), args.get("maximo", 8))

    def para_humano(self, args):
        return f"Ver noticias de {args.get('tema') or 'hoy'}"

    def para_modelo(self, resultado, tope=800):
        ns = _r(resultado).get("noticias", [])
        if not ns:
            return "(sin noticias)"
        # Solo titular y fecha: ocho URLs completas se comian el techo de
        # tokens del remate y la respuesta salia cortada a mitad.
        lineas = [f"- {x['titulo']} ({x.get('fecha', '')[:16]})" for x in ns]
        return self.recorte(lineas, 5, "titulares", _r(resultado).get("total", 0))

    def resumen(self, resultado):
        return f"{_r(resultado).get('total', 0)} titular(es)"


class WebTiempo(Herramienta):
    nombre = "web_tiempo"
    descripcion = "Que tiempo hace en un sitio, ahora mismo."
    args = {"lugar": "Bogota, Madrid, Medellin..."}
    icono = "🌤️"

    def ejecutar(self, args, cwd):
        from ..web import tiempo
        return tiempo(args.get("lugar", ""))

    def para_humano(self, args):
        return f"Consultar el tiempo en {args.get('lugar', '?')}"

    def para_modelo(self, resultado, tope=800):
        r = _r(resultado)
        return f"{r.get('resumen', '')} (fuente {r.get('fuente', '')})"

    def resumen(self, resultado):
        return _r(resultado).get("resumen", "")


class WebLeer(Herramienta):
    nombre = "web_leer"
    descripcion = ("Abre una pagina de internet y devuelve su texto. Usala "
                   "despues de web_buscar para leer un resultado, o cuando "
                   "Alfa te de una direccion.")
    args = {"url": "string (http o https)", "max_chars": "int opcional"}
    icono = "🌐"

    def ejecutar(self, args, cwd):
        from ..web import leer
        return leer(args.get("url", ""), args.get("max_chars", 6000))

    def para_humano(self, args):
        return f"Leer {args.get('url', '?')}"

    def para_modelo(self, resultado, tope=800):
        r = _r(resultado)
        cola = "\n... (cortado)" if r.get("truncado") else ""
        return f"{r.get('titulo', '')}\n{r.get('texto', '')}{cola}"

    def resumen(self, resultado):
        r = _r(resultado)
        return f"leida: {r.get('titulo') or r.get('url', '')}"


TODAS = [WebBuscar(), WebFuentes(), WebCambio(), WebNoticias(), WebTiempo(), WebLeer()]

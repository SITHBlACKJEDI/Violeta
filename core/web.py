"""Los ojos de Violeta fuera de esta máquina.

Sin internet, una secretaria que no puede consultar nada tiene el techo muy
bajo. Pero antes de escribir esto se midió qué funciona de verdad desde la
máquina de Alfa (2026-09-01):

    ddg lite / ddg html   202 y página anti-bot
    mojeek                200 y <title>Captcha</title>
    searx.be              200 y "Verifying your browser…"
    api.duckduckgo.com    200 pero vacío para consultas normales
    Wikipedia API         200 y 5 resultados

Conclusión: raspar buscadores generales no funciona, y saltarse un captcha no
es una opción —ni técnica ni de las otras—. Así que:

  - Wikipedia funciona HOY, sin clave, y cubre lo enciclopédico, que es una
    buena parte de lo que se pregunta.
  - La búsqueda general se hace con la API de un buscador. Pide clave (Brave
    tiene 2000 consultas al mes gratis). En cuanto haya una en data/web.json,
    se usa esa y Wikipedia pasa a ser el respaldo.
  - `leer` funciona siempre, con cualquier URL.

Dos límites que no son negociables: no entrar en la red local de Alfa desde una
URL, y no tragarse una página de 200 MB.
"""
from __future__ import annotations

import ipaddress
import json
import os
import re
import socket
from datetime import datetime, timedelta
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

import requests

_POR_DEFECTO = Path(__file__).parent.parent / "data" / "web.json"
_CENTINELA = object()
CONFIG = _CENTINELA

# Cache de busquedas. Es la mitad de la respuesta a "y si me paso de las 2000
# consultas al mes": preguntar dos veces lo mismo no puede costar dos.
CACHE = _CENTINELA
CACHE_HORAS = 6          # pasado eso, una busqueda ya no vale como respuesta de hoy
CACHE_TOPE = 300

ESPERA = 20                  # segundos por petición
TOPE_DESCARGA = 2_000_000    # 2 MB: una página de texto nunca pesa más
TOPE_TEXTO = 6000            # lo que se le pasa al modelo por defecto

AGENTE = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
          "(KHTML, like Gecko) Chrome/120.0 Safari/537.36")


def _config() -> dict:
    if CONFIG is not _CENTINELA:
        return dict(CONFIG or {})
    base = os.environ.get("VIOLETA_DATA_DIR")
    ruta = Path(base) / "web.json" if base else _POR_DEFECTO
    try:
        return json.loads(ruta.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _clave_buscador() -> str:
    return (_config().get("brave_api_key") or "").strip()


# --- Seguridad ------------------------------------------------------------

def url_permitida(url: str) -> tuple[bool, str]:
    """Una URL puede apuntar a la red de casa. Violeta sale a internet; no
    entra al router de Alfa, ni a su NAS, ni a su propio servidor."""
    try:
        p = urlparse((url or "").strip())
    except Exception:
        return False, "URL ilegible"
    if p.scheme not in ("http", "https"):
        return False, f"Solo http y https, no '{p.scheme or 'nada'}'"
    if not p.hostname:
        return False, "La URL no tiene servidor"

    host = p.hostname.lower()
    if host in ("localhost", "localhost.localdomain") or host.endswith(".local"):
        return False, "Es una dirección de tu propia máquina"
    try:
        # Se resuelve el nombre: un dominio puede apuntar a 127.0.0.1 a
        # propósito, y comprobar solo el texto no sirve de nada.
        for info in socket.getaddrinfo(host, None):
            ip = ipaddress.ip_address(info[4][0])
            if (ip.is_private or ip.is_loopback or ip.is_link_local
                    or ip.is_reserved or ip.is_multicast):
                return False, f"{host} apunta a tu red local ({ip})"
    except ValueError:
        return False, "Dirección ilegible"
    except Exception:
        pass   # No resuelve: ya fallará la petición, y con su propio error
    return True, ""


# --- Extraer el texto de una página ---------------------------------------

class _SacaTexto(HTMLParser):
    """Saca el texto visible. Sin BeautifulSoup, que no está instalado y en
    este proyecto no se añaden dependencias."""

    IGNORAR = {"script", "style", "noscript", "svg", "head", "nav", "footer"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.trozos = []
        self.titulo = ""
        self._saltando = 0
        self._en_titulo = False

    def handle_starttag(self, tag, attrs):
        if tag in self.IGNORAR:
            self._saltando += 1
        elif tag == "title":
            self._en_titulo = True

    def handle_endtag(self, tag):
        if tag in self.IGNORAR and self._saltando:
            self._saltando -= 1
        elif tag == "title":
            self._en_titulo = False
        elif tag in ("p", "div", "br", "li", "h1", "h2", "h3", "tr"):
            self.trozos.append("\n")

    def handle_data(self, dato):
        if self._en_titulo:
            self.titulo += dato
        elif not self._saltando:
            self.trozos.append(dato)


def _sin_html(html: str) -> tuple[str, str]:
    p = _SacaTexto()
    try:
        p.feed(html)
    except Exception:
        pass
    texto = "".join(p.trozos)
    texto = re.sub(r"[ \t\r\f\v]+", " ", texto)
    texto = re.sub(r"\n\s*\n\s*\n+", "\n\n", texto)
    return texto.strip(), p.titulo.strip()


def _limpiar_resumen(t: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", t or "")).strip()


# --- Cache ----------------------------------------------------------------

def _cache_ruta() -> Path:
    if CACHE is not _CENTINELA:
        return Path(CACHE)
    base = os.environ.get("VIOLETA_DATA_DIR")
    return (Path(base) if base else _POR_DEFECTO.parent) / "web_cache.json"


def _cache_leer(clave: str):
    try:
        datos = json.loads(_cache_ruta().read_text(encoding="utf-8"))
    except Exception:
        return None
    entrada = datos.get(clave)
    if not entrada:
        return None
    try:
        cuando = datetime.fromisoformat(entrada["cuando"])
    except Exception:
        return None
    if datetime.now() - cuando > timedelta(hours=CACHE_HORAS):
        return None
    return entrada.get("valor")


def _cache_guardar(clave: str, valor: dict) -> None:
    ruta = _cache_ruta()
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
    except Exception:
        datos = {}
    datos[clave] = {"cuando": datetime.now().isoformat(), "valor": valor}
    if len(datos) > CACHE_TOPE:
        # Fuera las mas viejas: la cache es un ahorro, no un archivo historico.
        orden = sorted(datos.items(), key=lambda x: x[1].get("cuando", ""))
        datos = dict(orden[-CACHE_TOPE:])
    try:
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass


# --- Datos que cambian a diario -------------------------------------------
# Un buscador te da PAGINAS que hablan del dolar; lo que se quiere es el
# numero. Para lo que tiene fuente autorizada y gratuita, se va a la fuente:
# sale exacto, no gasta cuota, y no depende de que el modelo interprete bien
# un resumen de busqueda.

# Lo que NO es una divisa pero se pregunta igual. El 2026-09-02 Alfa pidio
# el XAU/USD y se llevo catorce pasos de tanteo y un "no puedo": la fuente de
# divisas no tiene metales, asi que hay que ir a otra parte.
METALES = {"XAU": "oro", "XAG": "plata", "XPT": "platino", "XPD": "paladio",
           "ORO": "oro", "PLATA": "plata", "GOLD": "oro", "SILVER": "plata"}
_A_METAL = {"oro": "XAU", "plata": "XAG", "platino": "XPT", "paladio": "XPD"}

# Y las de siempre en cripto, que se preguntan como se pregunta el dolar.
CRIPTO = {"BTC": "BTC-USD", "BITCOIN": "BTC-USD", "ETH": "ETH-USD",
          "ETHEREUM": "ETH-USD", "SOL": "SOL-USD", "XRP": "XRP-USD",
          "ADA": "ADA-USD", "DOGE": "DOGE-USD"}

_FUT_METAL = {"XAU": "GC=F", "XAG": "SI=F", "XPT": "PL=F", "XPD": "PA=F"}


def _yahoo(ticker: str) -> dict:
    """Un precio de Yahoo Finance. Gratis, sin clave, sin registro."""
    r = requests.get(
        f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}",
        params={"interval": "1d", "range": "1d"},
        headers={"User-Agent": AGENTE}, timeout=ESPERA)
    m = (r.json().get("chart", {}).get("result") or [{}])[0].get("meta") or {}
    precio = m.get("regularMarketPrice")
    if not precio:
        raise ValueError(f"Yahoo no da precio para {ticker}")
    return {"precio": float(precio), "moneda": m.get("currency", "USD"),
            "nombre": m.get("shortName") or ticker}


def _en_usd(simbolo: str) -> dict:
    """Cuanto vale una onza de metal, o una unidad de cripto, en dolares.

    Dos fuentes porque son datos que Alfa va a mirar de verdad: gold-api da el
    SPOT, que es lo que significa "XAUUSD"; Yahoo da el futuro mas cercano,
    que no es lo mismo pero se parece y sirve cuando la primera se cae. Lo que
    sale dice de donde sale, para que un futuro no pase por spot.
    """
    if simbolo in _FUT_METAL:
        try:
            r = requests.get(f"https://api.gold-api.com/price/{simbolo}",
                             headers={"User-Agent": AGENTE}, timeout=ESPERA)
            d = r.json()
            if d.get("price"):
                return {"precio": float(d["price"]), "moneda": "USD",
                        "nombre": f"{METALES[simbolo]} (spot, onza troy)",
                        "fecha": d.get("updatedAt", ""), "fuente": "gold-api.com"}
        except Exception:
            pass
        y = _yahoo(_FUT_METAL[simbolo])
        return {"precio": y["precio"], "moneda": y["moneda"],
                "nombre": f"{METALES[simbolo]} ({y['nombre']}, futuro)",
                "fecha": "", "fuente": "Yahoo Finance"}
    y = _yahoo(CRIPTO[simbolo])
    return {"precio": y["precio"], "moneda": y["moneda"],
            "nombre": y["nombre"], "fecha": "", "fuente": "Yahoo Finance"}


def _normalizar(m: str) -> str:
    """'oro' y 'gold' son XAU. 'bitcoin' es BTC. Alfa escribe como habla."""
    m = (m or "").strip().upper()
    if m in METALES:
        return _A_METAL[METALES[m]]
    if m in CRIPTO:
        return m if m in _FUT_METAL else next(
            k for k, v in CRIPTO.items() if v == CRIPTO[m] and len(k) <= 4)
    return m


def cambio(de: str, a: str, cantidad: float = 1) -> dict:
    """Cuanto vale una cosa en otra: divisas, metales y cripto.

    Divisas por open.er-api.com; oro, plata y cripto por otra fuente, porque
    la de divisas no los tiene y hasta hoy eso acababa en un "no puedo".
    """
    de, a = _normalizar(de), _normalizar(a)
    # "XAUUSD" es como se escribe un par en los mercados, y es como lo escribio
    # Alfa. Si llega de una pieza, se parte por la mitad en vez de rechazarlo.
    if not a and len(de) == 6 and de.isalpha():
        de, a = de[:3], de[3:]
    elif not de and len(a) == 6 and a.isalpha():
        de, a = a[:3], a[3:]
    if not de or not a:
        return {"success": False,
                "error": ("Hacen falta las dos: 'de' y 'a'. Ej: de='USD', "
                          "a='COP'. Para el oro: de='XAU', a='USD'.")}
    try:
        cantidad = float(cantidad or 1)
    except Exception:
        cantidad = 1

    # Metal o cripto en cualquiera de los dos lados: pasa por su fuente y,
    # si hace falta, se convierte con el cambio de divisas.
    especial_de = de in _FUT_METAL or de in CRIPTO
    especial_a = a in _FUT_METAL or a in CRIPTO
    if especial_de and especial_a:
        return {"success": False,
                "error": f"No convierto {de} a {a} directamente. Pasa por USD."}
    if especial_de or especial_a:
        simbolo = de if especial_de else a
        try:
            d = _en_usd(simbolo)
        except Exception as e:
            return {"success": False,
                    "error": f"No pude consultar el precio de {simbolo}: {e}"}
        otra = a if especial_de else de
        precio = d["precio"]          # simbolo -> USD
        if otra != d["moneda"]:
            puente = cambio(d["moneda"], otra)
            if not puente.get("success"):
                return puente
            precio *= puente["valor"]
        if especial_a:                # al reves: cuanto de simbolo compra 1 otra
            precio = 1 / precio
        return {"success": True, "de": de, "a": a, "cantidad": cantidad,
                "valor": precio, "total": precio * cantidad,
                "que": d["nombre"], "fecha": d.get("fecha", ""),
                "fuente": d["fuente"]}

    try:
        r = requests.get(f"https://open.er-api.com/v6/latest/{de}",
                         headers={"User-Agent": AGENTE}, timeout=ESPERA)
        datos = r.json()
    except Exception as e:
        return {"success": False, "error": f"No pude consultar el cambio: {e}"}

    tasas = datos.get("rates") or {}
    # Culpar a la moneda equivocada manda al modelo a dar vueltas. Cuando la
    # fuente no acepta el punto de PARTIDA, se dice eso y no "no conozco USD".
    if not tasas:
        return {"success": False,
                "error": (f"No manejo '{de}' como moneda de partida "
                          f"({datos.get('error-type', 'no reconocida')}).")}
    if a not in tasas:
        return {"success": False,
                "error": f"No conozco '{a}' como moneda de destino."}
    tasa = float(tasas[a])
    return {"success": True, "de": de, "a": a, "cantidad": cantidad,
            "valor": tasa, "total": tasa * cantidad,
            # La fecha importa: sin ella un dato de ayer parece de hoy.
            "fecha": datos.get("time_last_update_utc", ""),
            "fuente": "open.er-api.com"}


def tiempo(lugar: str) -> dict:
    """El tiempo de un sitio. Gratis y sin clave (wttr.in)."""
    lugar = (lugar or "").strip()
    if not lugar:
        return {"success": False, "error": "Hace falta un sitio."}
    try:
        r = requests.get(f"https://wttr.in/{lugar}",
                         params={"format": "%l:+%c+%t+%h+%w", "lang": "es"},
                         headers={"User-Agent": "curl/8"}, timeout=ESPERA)
        texto = (r.text or "").strip()
    except Exception as e:
        return {"success": False, "error": f"No pude consultar el tiempo: {e}"}
    # wttr.in contesta 200 con el error DENTRO del cuerpo: "location not
    # found: location not found". Buscar solo "Unknown location" dejaba pasar
    # eso como si fuera el parte del tiempo.
    bajo = texto.lower()
    if (not texto or len(texto) > 200
            or "not found" in bajo or "unknown location" in bajo
            or "error" in bajo[:20]):
        return {"success": False, "error": f"No encuentro el sitio '{lugar}'."}
    return {"success": True, "lugar": lugar, "resumen": texto, "fuente": "wttr.in"}


# --- Buscar ---------------------------------------------------------------

def _buscar_tavily(consulta: str, maximo: int, clave: str) -> dict:
    """Tavily. Es el mejor para esto: 1000 al mes gratis, SIN tarjeta, y
    devuelve ademas una respuesta ya redactada con sus fuentes, que le ahorra
    una vuelta al modelo."""
    r = requests.post(
        "https://api.tavily.com/search",
        headers={"Authorization": f"Bearer {clave}",
                 "Content-Type": "application/json"},
        json={"query": consulta, "max_results": maximo,
              "search_depth": "basic", "include_answer": True,
              "topic": "general"},
        timeout=ESPERA)
    datos = r.json()
    resultados = [{
        "titulo": _limpiar_resumen(x.get("title")),
        "url": x.get("url", ""),
        "resumen": _limpiar_resumen(x.get("content")),
    } for x in (datos.get("results") or [])[:maximo]]
    return {"success": True, "fuente": "tavily", "consulta": consulta,
            "resultados": resultados, "total": len(resultados),
            "respuesta": _limpiar_resumen(datos.get("answer"))}


def _buscar_brave(consulta: str, maximo: int, clave: str) -> dict:
    """Brave. OJO: quito el plan gratuito en febrero de 2026; hoy pide tarjeta
    y cobra por uso. Se mantiene por si Alfa la tiene, no como recomendacion."""
    cfg = _config()
    r = requests.get(
        "https://api.search.brave.com/res/v1/web/search",
        params={"q": consulta, "count": min(maximo, 20),
                # Sin esto los resultados salen en ingles y de fuera.
                "country": cfg.get("pais", "CO"),
                "search_lang": cfg.get("idioma", "es"),
                "safesearch": "moderate"},
        headers={"X-Subscription-Token": clave, "Accept": "application/json"},
        timeout=ESPERA)
    datos = r.json()
    resultados = [{
        "titulo": _limpiar_resumen(x.get("title")),
        "url": x.get("url", ""),
        "resumen": _limpiar_resumen(x.get("description")),
    } for x in datos.get("web", {}).get("results", [])[:maximo]]
    return {"success": True, "fuente": "brave", "consulta": consulta,
            "resultados": resultados, "total": len(resultados)}


def _buscar_searxng(consulta: str, maximo: int, base: str) -> dict:
    """Una instancia propia de SearXNG. Sin cuota, sin clave y sin tarjeta: la
    opcion de coste cero para siempre, a cambio de hospedarla el."""
    r = requests.get(f"{base.rstrip('/')}/search",
                     params={"q": consulta, "format": "json",
                             "language": _config().get("idioma", "es")},
                     headers={"User-Agent": AGENTE}, timeout=ESPERA)
    datos = r.json()
    resultados = [{
        "titulo": _limpiar_resumen(x.get("title")),
        "url": x.get("url", ""),
        "resumen": _limpiar_resumen(x.get("content")),
    } for x in (datos.get("results") or [])[:maximo]]
    return {"success": True, "fuente": "searxng", "consulta": consulta,
            "resultados": resultados, "total": len(resultados)}


def _buscar_wikipedia(consulta: str, maximo: int, idioma: str = "es") -> dict:
    """La ultima red: siempre esta, no pide clave y no cuesta nada. Cubre lo
    enciclopedico, que es una buena parte de lo que se pregunta."""
    r = requests.get(
        f"https://{idioma}.wikipedia.org/w/api.php",
        params={"action": "query", "list": "search", "srsearch": consulta,
                "format": "json", "srlimit": maximo},
        headers={"User-Agent": AGENTE}, timeout=ESPERA)
    datos = r.json()
    resultados = [{
        "titulo": x.get("title", ""),
        "url": f"https://{idioma}.wikipedia.org/wiki/"
               + x.get("title", "").replace(" ", "_"),
        "resumen": _limpiar_resumen(x.get("snippet")),
    } for x in datos.get("query", {}).get("search", [])[:maximo]]
    return {"success": True, "fuente": "wikipedia", "consulta": consulta,
            "resultados": resultados, "total": len(resultados),
            # Sin buscador configurado solo hay enciclopedia. Si no se dice, el
            # modelo resume lo que sea que haya salido como si respondiera: a
            # "precio del dolar hoy" contesto sobre un personaje de telenovela.
            # Y tiene que decir las DOS cosas: la primera version solo decia lo
            # que Wikipedia no cubre, y acabo negando que supiera buscar
            # despues de haber buscado cuatro veces.
            "aviso": ("SI puedes buscar, y esto salio de Wikipedia. Lo que Wikipedia "
                      "NO tiene son datos de hoy: precios, cotizaciones, noticias. "
                      "Para cotizaciones usa web_cambio y para el tiempo web_tiempo, "
                      "que si los tienen. Si los resultados no vienen a cuento, dilo "
                      "en vez de resumirlos.")}


def _buscar_marginalia(consulta: str, maximo: int) -> dict:
    """Marginalia: buscador web independiente, con indice propio, clave publica
    y sin cuenta. Lo mantiene una persona de su bolsillo, asi que la cache de
    arriba no es solo por ahorro: es por respeto a quien lo paga.

    Va bien para lo tecnico y academico —foros, apuntes, tesis, documentacion—
    y no para actualidad ni cosas comerciales. Para noticias esta `noticias()`.
    """
    from urllib.parse import quote
    r = requests.get(f"https://api.marginalia.nu/public/search/{quote(consulta)}",
                     headers={"User-Agent": AGENTE}, timeout=ESPERA + 10)
    datos = r.json()
    resultados = [{
        "titulo": _limpiar_resumen(x.get("title")),
        "url": x.get("url", ""),
        "resumen": _limpiar_resumen(x.get("description")),
    } for x in (datos.get("results") or [])[:maximo]]
    return {"success": True, "fuente": "marginalia", "consulta": consulta,
            "resultados": resultados, "total": len(resultados)}


def noticias(tema: str = "", maximo: int = 8) -> dict:
    """Titulares de hoy, por RSS. Gratis, sin cuenta y al dia.

    Ni Marginalia ni Wikipedia sirven para actualidad: una indexa contenido no
    comercial y la otra es una enciclopedia. Esto si.
    """
    import xml.etree.ElementTree as ET
    tema = (tema or "").strip()
    try:
        if tema:
            r = requests.get("https://news.google.com/rss/search",
                             params={"q": tema, "hl": "es-419", "gl": "CO", "ceid": "CO:es-419"},
                             headers={"User-Agent": AGENTE}, timeout=ESPERA)
        else:
            r = requests.get("https://news.google.com/rss",
                             params={"hl": "es-419", "gl": "CO", "ceid": "CO:es-419"},
                             headers={"User-Agent": AGENTE}, timeout=ESPERA)
        raiz = ET.fromstring(r.text)
    except Exception as e:
        return {"success": False, "tema": tema,
                "error": f"No pude leer las noticias: {e}"}

    items = []
    for item in raiz.iter("item"):
        titulo = (item.findtext("title") or "").strip()
        if not titulo:
            continue
        items.append({
            "titulo": titulo,
            "url": (item.findtext("link") or "").strip(),
            # Sin fecha, una noticia de hace un año parece de hoy.
            "fecha": (item.findtext("pubDate") or "").strip(),
            "resumen": _limpiar_resumen(item.findtext("description"))[:200],
        })
        if len(items) >= max(1, min(int(maximo or 8), 20)):
            break

    if not items:
        return {"success": False, "tema": tema,
                "error": "No encontre noticias de eso."}
    return {"success": True, "tema": tema, "noticias": items,
            "total": len(items), "fuente": "Google News (RSS)"}


def _buscar_codigo(consulta: str, maximo: int) -> dict:
    """Stack Overflow. Sin cuenta, 300 consultas al dia. Para dudas de
    programacion vale mas una respuesta votada que diez paginas."""
    r = requests.get("https://api.stackexchange.com/2.3/search/advanced",
                     params={"order": "desc", "sort": "relevance", "q": consulta,
                             "site": "stackoverflow", "pagesize": maximo},
                     headers={"User-Agent": AGENTE}, timeout=ESPERA)
    datos = r.json()
    resultados = []
    for x in (datos.get("items") or [])[:maximo]:
        # El voto dice mas que el orden, y si esta respondida mas todavia.
        marca = f"[{x.get('score', 0)} votos"
        marca += ", resuelta]" if x.get("is_answered") else "]"
        resultados.append({
            "titulo": _limpiar_resumen(x.get("title")),
            "url": x.get("link", ""),
            "resumen": f"{marca} {_limpiar_resumen(x.get('body'))[:180]}".strip(),
        })
    return {"success": True, "fuente": "codigo", "consulta": consulta,
            "resultados": resultados, "total": len(resultados)}


def _buscar_repos(consulta: str, maximo: int) -> dict:
    """GitHub. Sin cuenta son 60 peticiones por hora, de sobra."""
    r = requests.get("https://api.github.com/search/repositories",
                     params={"q": consulta, "sort": "stars", "per_page": maximo},
                     headers={"User-Agent": AGENTE,
                              "Accept": "application/vnd.github+json"},
                     timeout=ESPERA)
    datos = r.json()
    resultados = [{
        "titulo": x.get("full_name", ""),
        "url": x.get("html_url", ""),
        "resumen": (f"[{x.get('stargazers_count', 0)} estrellas, "
                    f"{x.get('language') or 'sin lenguaje'}] "
                    f"{_limpiar_resumen(x.get('description'))}"),
    } for x in (datos.get("items") or [])[:maximo]]
    return {"success": True, "fuente": "repos", "consulta": consulta,
            "resultados": resultados, "total": len(resultados)}


def _buscar_papers(consulta: str, maximo: int) -> dict:
    """arXiv. Devuelve XML, no JSON, y no pide nada."""
    import xml.etree.ElementTree as ET
    r = requests.get("http://export.arxiv.org/api/query",
                     params={"search_query": f"all:{consulta}",
                             "max_results": maximo, "sortBy": "relevance"},
                     headers={"User-Agent": AGENTE}, timeout=ESPERA + 10)
    raiz = ET.fromstring(r.text)

    # Sin fijar el namespace: arXiv sirve Atom, y el prefijo de Atom es un
    # detalle del feed, no de la informacion. Mirando solo el final de la
    # etiqueta esto aguanta que lo cambien o lo quiten.
    def hijo(elemento, nombre):
        for h in elemento:
            if h.tag.rsplit("}", 1)[-1] == nombre:
                return (h.text or "").strip()
        return ""

    resultados = []
    for e in raiz.iter():
        if e.tag.rsplit("}", 1)[-1] != "entry":
            continue
        titulo = _limpiar_resumen(hijo(e, "title"))
        if not titulo:
            continue
        resultados.append({
            "titulo": titulo,
            "url": hijo(e, "id"),
            "resumen": (f"[{hijo(e, 'published')[:10]}] "
                        f"{_limpiar_resumen(hijo(e, 'summary'))[:220]}"),
        })
        if len(resultados) >= maximo:
            break
    return {"success": True, "fuente": "papers", "consulta": consulta,
            "resultados": resultados, "total": len(resultados)}


def _buscar_paquete(consulta: str, maximo: int) -> dict:
    """PyPI. "Cual es la ultima version de X" no se busca: se consulta."""
    nombre = consulta.strip().split()[0] if consulta.strip() else ""
    r = requests.get(f"https://pypi.org/pypi/{nombre}/json",
                     headers={"User-Agent": AGENTE}, timeout=ESPERA)
    info = (r.json() or {}).get("info") or {}
    if not info.get("version"):
        return {"success": True, "fuente": "paquete", "consulta": consulta,
                "resultados": [], "total": 0}
    return {"success": True, "fuente": "paquete", "consulta": consulta,
            "resultados": [{
                "titulo": info.get("name", nombre),
                "url": f"https://pypi.org/project/{info.get('name', nombre)}/",
                "resumen": (f"version {info.get('version')} — "
                            f"{_limpiar_resumen(info.get('summary'))}"),
            }], "total": 1}


# Todas las puertas que tiene Violeta para mirar fuera, con para que sirve cada
# una. Alfa lo pidio asi: que sepa cuantas opciones tiene, para que cuando en
# una no encuentre pruebe en otra en vez de rendirse.
FUENTES = {
    "marginalia": ("_buscar_marginalia", "Buscador web independiente. Lo general, "
                   "y sobre todo lo tecnico y academico. Sin cuenta."),
    "wikipedia": ("_buscar_wikipedia_dos_idiomas", "Enciclopedia: que es algo, quien "
                  "fue alguien. Prueba español y luego ingles."),
    "codigo": ("_buscar_codigo", "Stack Overflow: dudas de programacion, errores, "
               "como se hace tal cosa en tal lenguaje."),
    "repos": ("_buscar_repos", "GitHub: proyectos, librerias, codigo de otros."),
    "papers": ("_buscar_papers", "arXiv: articulos cientificos, sobre todo de IA."),
    "paquete": ("_buscar_paquete", "PyPI: la version exacta de un paquete de Python."),
    "tavily": ("_buscar_tavily_auto", "Buscador para agentes: los mejores resultados "
               "generales y ademas redacta la respuesta."),
    "brave": ("_buscar_brave_auto", "Buscador general."),
    "searxng": ("_buscar_searxng_auto", "Tu propia instancia de SearXNG."),
}

COMO_ACTIVAR = {
    "tavily": ("Gratis y sin tarjeta, pero pide crear cuenta con un correo en "
               "tavily.com. Luego: python configurar_buscador.py tavily TU_CLAVE"),
    "brave": ("Quito el plan gratuito en febrero de 2026: hoy pide tarjeta. "
              "Si la tienes: python configurar_buscador.py brave TU_CLAVE"),
    "searxng": ("Coste cero para siempre, pero la hospedas tu (docker). Luego: "
                "python configurar_buscador.py searxng http://localhost:8888"),
}


def _buscar_tavily_auto(consulta: str, maximo: int) -> dict:
    return _buscar_tavily(consulta, maximo, _config().get("tavily_api_key", "").strip())


def _buscar_brave_auto(consulta: str, maximo: int) -> dict:
    return _buscar_brave(consulta, maximo, _config().get("brave_api_key", "").strip())


def _buscar_searxng_auto(consulta: str, maximo: int) -> dict:
    return _buscar_searxng(consulta, maximo, _config().get("searxng_url", "").strip())


def _disponible(nombre: str) -> bool:
    cfg = _config()
    if nombre == "tavily":
        return bool((cfg.get("tavily_api_key") or "").strip())
    if nombre == "brave":
        return bool((cfg.get("brave_api_key") or "").strip())
    if nombre == "searxng":
        return bool((cfg.get("searxng_url") or "").strip())
    return True      # las demas no piden nada


def fuentes() -> list:
    """Que fuentes hay, para que sirve cada una y cual esta disponible."""
    return [{"nombre": n, "para": info[1], "disponible": _disponible(n),
             "como": COMO_ACTIVAR.get(n, "")}
            for n, info in FUENTES.items()]


def _proveedores() -> list:
    """Los que estan configurados, en orden. Wikipedia siempre al final.

    El orden no es un gusto: es lo que cuesta cada uno. Primero lo que Alfa
    tiene contratado o montado, y de ultima red Wikipedia, que no falla nunca y
    no cuesta nada.

    GITHUB ENTRO EN LA CADENA EL 2026-09-10, y por un fallo medido. Alfa
    pregunto por «Qwen3.8» y la cadena devolvio el articulo generico de
    Wikipedia sobre Qwen: marginalia no encontro nada, y Wikipedia —que casi
    siempre encuentra ALGO para un nombre propio— corto la busqueda con una
    respuesta inutil. Mientras tanto, GitHub tenia el repositorio oficial
    `QwenLM/Qwen3.8` con 4.095 estrellas, y solo se llegaba a el nombrando la
    fuente a mano.

    En un proyecto sobre modelos locales, media web util esta en GitHub. Va
    DESPUES de marginalia —que es buscador general— y ANTES de Wikipedia,
    porque un repositorio con estrellas dice mas de algo nuevo que una
    enciclopedia que todavia no lo ha escrito.
    """
    cfg = _config()
    lista = []
    if (cfg.get("tavily_api_key") or "").strip():
        lista.append(("tavily", lambda c, m: _buscar_tavily(c, m, cfg["tavily_api_key"].strip())))
    if (cfg.get("brave_api_key") or "").strip():
        lista.append(("brave", lambda c, m: _buscar_brave(c, m, cfg["brave_api_key"].strip())))
    if (cfg.get("searxng_url") or "").strip():
        lista.append(("searxng", lambda c, m: _buscar_searxng(c, m, cfg["searxng_url"].strip())))
    # Marginalia no pide nada: ni clave, ni cuenta, ni tarjeta. Asi que va
    # SIEMPRE, y antes de Wikipedia porque es buscador web de verdad.
    lista.append(("marginalia", _buscar_marginalia))
    lista.append(("repos", _buscar_repos))
    lista.append(("wikipedia", _buscar_wikipedia_dos_idiomas))
    return lista


def _buscar_wikipedia_dos_idiomas(consulta: str, maximo: int) -> dict:
    """Espanol y, si ahi no hay nada, ingles. Lo tecnico casi siempre tiene
    mucho mas en ingles, y rendirse en el primer idioma es rendirse pronto."""
    r = _buscar_wikipedia(consulta, maximo, "es")
    if r.get("resultados"):
        return r
    return _buscar_wikipedia(consulta, maximo, "en")


# Como se configura cada uno. Va aqui y no en un README para que Violeta pueda
# decirselo a Alfa cuando le pregunte por que no encuentra algo.
COMO_CONFIGURAR = {
    "tavily": ("1000 busquedas al mes, gratis y SIN tarjeta. La mejor opcion hoy. "
               "Saca la clave en tavily.com y ponla en data/web.json como "
               '{"tavily_api_key": "tvly-..."}'),
    "brave": ("Quito el plan gratuito en febrero de 2026: hoy pide tarjeta y cobra "
              "por uso. Si la tienes: {\"brave_api_key\": \"...\"}"),
    "searxng": ("Coste cero para siempre, pero la hospedas tu (docker en WSL2). "
                # 127.0.0.1 y no localhost tambien en el consejo: si Alfa
                # copia esto tal cual, cada busqueda le costaria 2 segundos
                # de mas en Windows. Ver tests/test_localhost.py.
                'Luego: {"searxng_url": "http://127.0.0.1:8888"}'),
    "wikipedia": "",
    "marginalia": "",
}


def buscadores() -> list:
    """Que buscadores hay, cual esta activo y como se pone el que falta."""
    activos = {nombre for nombre, _ in _proveedores()}
    return [{"nombre": n, "activo": n in activos, "como": COMO_CONFIGURAR.get(n, "")}
            for n in ("marginalia", "wikipedia", "tavily", "searxng", "brave")]


def buscar(consulta: str, maximo: int = 5, fuente: str = "") -> dict:
    """Busca fuera, con el primer proveedor que responda.

    Se prueban en orden y el primero que devuelva algo gana. No es paranoia:
    el 2026-09-02 Brave elimino su plan gratuito de un mes para otro. El precio
    de buscar cambia cada pocos meses, asi que Violeta no se ata a nadie.
    """
    consulta = (consulta or "").strip()
    if not consulta:
        return {"success": False, "error": "Hace falta algo que buscar."}
    maximo = max(1, min(int(maximo or 5), 10))

    # Fuente elegida a mano: se usa ESA y solo esa. Es lo que convierte un
    # callejon en una segunda oportunidad —si en una no encontro, prueba otra—
    # y antes no se podia: la cadena paraba en el primero que devolviera algo.
    fuente = (fuente or "").strip().lower()
    if fuente and fuente != "auto":
        if fuente not in FUENTES:
            return {"success": False, "consulta": consulta,
                    "error": (f"No tengo una fuente llamada '{fuente}'. "
                              f"Las que tengo: {', '.join(FUENTES)}.")}
        if not _disponible(fuente):
            return {"success": False, "consulta": consulta,
                    "error": (f"La fuente '{fuente}' no esta configurada. "
                              f"{COMO_ACTIVAR.get(fuente, '')}")}
        marca = f"buscar:{fuente}:{maximo}:{consulta.lower()}"
        guardado = _cache_leer(marca)
        if guardado:
            return {**guardado, "de_cache": True}
        try:
            r = globals()[FUENTES[fuente][0]](consulta, maximo)
        except Exception as e:
            return {"success": False, "consulta": consulta, "fuente": fuente,
                    "error": f"{fuente} no pudo: {e}"}
        if not r.get("resultados"):
            return {"success": False, "consulta": consulta, "fuente": fuente,
                    "error": (f"En {fuente} no hay nada sobre eso. Puedes probar "
                              f"otra fuente: {', '.join(n for n in FUENTES if _disponible(n) and n != fuente)}.")}
        _cache_guardar(marca, r)
        return r

    # La cache antes que la red: la misma pregunta dos veces no gasta dos
    # consultas de la cuota mensual.
    marca = f"buscar:{maximo}:{consulta.lower()}"
    guardado = _cache_leer(marca)
    if guardado:
        return {**guardado, "de_cache": True}

    fallos = []
    for nombre, buscarlo in _proveedores():
        try:
            r = buscarlo(consulta, maximo)
        except Exception as e:
            fallos.append(f"{nombre}: {e}")
            continue
        if r.get("resultados"):
            _cache_guardar(marca, r)
            return r
        fallos.append(f"{nombre}: sin resultados")

    return {"success": False, "consulta": consulta,
            "error": "No pude buscar. " + "; ".join(fallos[:3])}


# --- Leer -----------------------------------------------------------------

def _articulo_wikipedia(url: str) -> tuple[str, str]:
    """(idioma, titulo) si la URL es un articulo de Wikipedia; ('','') si no."""
    try:
        p = urlparse(url)
    except Exception:
        return "", ""
    host = (p.hostname or "").lower()
    if not host.endswith(".wikipedia.org") or "/wiki/" not in p.path:
        return "", ""
    from urllib.parse import unquote
    return host.split(".")[0], unquote(p.path.split("/wiki/", 1)[1])


def _leer_wikipedia(idioma: str, titulo: str, tope: int) -> dict:
    """Por la API, no raspando la pagina.

    Leyendo el HTML, lo primero que le llegaba al modelo era "Ir al contenido
    Buscar Buscar 33 idiomas العربية تۆرکجه...": la barra lateral comiendose el
    contexto. La API devuelve el articulo y nada mas.
    """
    r = requests.get(
        f"https://{idioma}.wikipedia.org/w/api.php",
        params={"action": "query", "prop": "extracts", "explaintext": 1,
                "redirects": 1, "format": "json", "titles": titulo},
        headers={"User-Agent": AGENTE}, timeout=ESPERA)
    paginas = r.json().get("query", {}).get("pages", {})
    pagina = next(iter(paginas.values()), {})
    texto = (pagina.get("extract") or "").strip()
    if not texto:
        raise ValueError("sin extracto")
    return {"success": True,
            "url": f"https://{idioma}.wikipedia.org/wiki/{titulo}",
            "titulo": pagina.get("title", titulo),
            "texto": texto[:tope], "truncado": len(texto) > tope,
            "chars": len(texto)}


def leer(url: str, max_chars: int = TOPE_TEXTO) -> dict:
    """Descarga una página y devuelve su texto."""
    url = (url or "").strip()
    vale, motivo = url_permitida(url)
    if not vale:
        return {"success": False, "url": url, "error": f"No puedo abrir esa URL: {motivo}"}

    tope = max(200, int(max_chars or TOPE_TEXTO))

    idioma, titulo = _articulo_wikipedia(url)
    if idioma:
        try:
            return _leer_wikipedia(idioma, titulo, tope)
        except Exception:
            pass    # Respaldo: mejor el articulo con ruido que ningun articulo

    try:
        r = requests.get(url, headers={"User-Agent": AGENTE,
                                       "Accept-Language": "es-ES,es;q=0.9,en;q=0.8"},
                         timeout=ESPERA, stream=True)
        # Con tope: una descarga sin límite puede llenarle la RAM a Alfa.
        crudo = b""
        for trozo in r.iter_content(8192):
            crudo += trozo
            if len(crudo) > TOPE_DESCARGA:
                break
        html = crudo.decode(getattr(r, "encoding", None) or "utf-8", errors="replace")
    except Exception as e:
        return {"success": False, "url": url, "error": f"No pude abrirla: {e}"}

    texto, titulo = _sin_html(html)
    if not texto.strip():
        return {"success": False, "url": url, "titulo": titulo,
                "error": "La página no tiene texto legible (puede ser un captcha "
                         "o necesitar JavaScript)."}

    truncado = len(texto) > tope
    return {"success": True, "url": url, "titulo": titulo,
            "texto": texto[:tope], "truncado": truncado, "chars": len(texto)}

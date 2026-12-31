"""Datos de la solapa Tesoro Nacional: vencimientos de deuda y resultado fiscal.

Arma el bloque TES_DATA de index.html con fuentes oficiales:
  - Secretaría de Finanzas, planilla trimestral de deuda: stock por instrumento y perfil de vencimientos.
  - Secretaría de Finanzas, resultados de licitaciones y conversiones posteriores a esa planilla:
    «VNO Total en Circulación» de cada instrumento.
  - Secretaría de Finanzas, boletín mensual (hoja A.4): emisiones y cancelaciones por instrumento. Con eso se
    detectan las operaciones que no pasan por una licitación (canjes con el BCRA, entregas a contratistas).
  - Secretaría de Hacienda: resultado primario, intereses y financiero (API de datos.gob.ar y, para los
    meses que la API todavía no trae, la planilla IMIG que acompaña cada comunicado).

Los depósitos del Tesoro no pasan por acá: la página los lee en vivo de la API del BCRA.

Uso:
  python scripts/tesoro.py            # baja todo, controla y reescribe el bloque de index.html
  python scripts/tesoro.py --ver      # muestra el resultado sin tocar index.html

Termina con código 1 (sin tocar nada) si algún control no cierra.
Necesita openpyxl.
"""
import argparse
import datetime as dt
import html
import io
import json
import pathlib
import re
import sys
import time
import urllib.request

import openpyxl

RAIZ = pathlib.Path(__file__).resolve().parent.parent
WEB = "https://www.argentina.gob.ar"
TRIM = WEB + "/economia/finanzas/datos-trimestrales-de-la-deuda"
INI, FIN = "// TES_DATA:INICIO", "// TES_DATA:FIN"
MES = {m: i + 1 for i, m in enumerate("enero febrero marzo abril mayo junio julio agosto septiembre octubre "
                                      "noviembre diciembre".split())}


def bajar(url, binario=False):
    for k in range(4):
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=90)
            d = r.read()
            return d if binario else d.decode("utf-8", "ignore")
        except Exception as e:
            if getattr(e, "code", None) == 404 or k == 3:
                raise
            time.sleep(3 * (k + 1))


# Canjes en los que el boletín mensual no abre por instrumento (LELINK): montos de la resolución.
# (fecha de liquidación, ticker, millones de VNO, fuente). El control de LELINK de cada mes avisa si falta uno.
AJUSTES = [
    ("2026-11-27", "D15E7", 1000.0, "Res. Conj. 67/2026, canje con el BCRA"),
    ("2026-11-27", "D29E7", 2000.0, "Res. Conj. 67/2026, canje con el BCRA"),
]


def renglones(pagina):
    s = re.sub(r"(?s)<(script|style).*?</\1>", "", pagina)
    s = re.sub(r"(?i)</t[dh]>", "\n", s)
    s = re.sub(r"(?i)<(br|/p|/tr|/li|/h\d)[^>]*>", "\n", s)
    s = html.unescape(re.sub(r"<[^>]+>", "", s))
    return [x for x in (re.sub(r"\s+", " ", y).strip() for y in s.split("\n")) if x]


def fecha_nota(ls):
    for l in ls:
        m = re.fullmatch(r"(\d+) de (\w+) de (\d{4})", l)
        if m and m[2] in MES:
            return f"{m[3]}-{MES[m[2]]:02d}-{int(m[1]):02d}"
    return None


def numero(x):
    m = re.match(r"^(?:\$|USD)\s*([\d.]+(?:,\d+)?)", x)
    return float(m[1].replace(".", "").replace(",", ".")) if m else None


# ── Bonos del modelo ─────────────────────────────────────────────────────────────────────────────
def bonos_modelo(s):
    i = s.index("var BONDS=[")
    out = []
    for l in s[i:s.index("\n];", i)].split("\n"):
        m = re.search(r"id:'(\w+)',type:'(\w+)',mat:'([\d-]+)'", l)
        if m and "feedId" not in l:
            out.append({"id": m[1], "tipo": m[2], "mat": m[3], "flujos": "flujos:" in l})
    return out


def clase(txt):
    t = txt.upper()
    if "DUAL TAMAR" in t and "DÓLAR" in t or "TAMAR" in t:
        return "TAMAR"
    if "DÓLAR" in t and "VINCULAD" in t:
        return "DL"
    if "CER" in re.sub(r"CERO", "", t):
        return "CER"
    if "CAPITALIZABLE" in t:
        return "TF"
    return None


def emisiones(s):
    """Fecha de emisión por ticker (para el ajuste por CER del boletín)."""
    i = s.index("var BONDS=[")
    out = {}
    for l in s[i:s.index("\n];", i)].split("\n"):
        m = re.search(r"id:'(\w+)'", l)
        e = re.search(r"(?:cupAnterior|emision):'([\d-]+)'", l)
        if m and e:
            out[m[1]] = e[1]
    return out


# ── Planilla trimestral ──────────────────────────────────────────────────────────────────────────
def planilla():
    links = re.findall(r'href="([^"]*deuda_publica_(\d\d)-(\d\d)-(\d{4})[^"]*\.xlsx)"', bajar(TRIM))
    url, d, m, a = max(links, key=lambda x: (x[3], x[2], x[1]))
    url = url if url.startswith("http") else WEB + url
    wb = openpyxl.load_workbook(io.BytesIO(bajar(url, True)), read_only=True, data_only=True)
    return url, f"{a}-{m}-{d}", {ws.title: [list(r) for r in ws.iter_rows(values_only=True)] for ws in wb}


def stock_base(hojas, tc, bonos):
    """VNO por ticker a la fecha de la planilla, en millones de $ (o de USD para dólar linked)."""
    out, caps = {}, {}
    for h in ("A.1.7", "A.1.8"):
        for r in hojas[h]:
            c = [x for x in r if x is not None]
            if len(c) < 6 or not isinstance(c[1], str):
                continue
            n = c[1]
            f = re.search(r"/(\d\d?)-(\d\d?)-(\d{4})", n)
            if not f:
                continue
            mat = f"{f[3]}-{int(f[2]):02d}-{int(f[1]):02d}"
            if re.match(r"BONCAP|LECAP|LETAMAR", n):
                tipo = "TAMAR" if "/TAMAR" in n.upper() else "TF"
            elif "/DLK/" in n and "DUAL/29" not in n:
                tipo = "DL"
            elif "DUAL" in n and "CER" in n:
                tipo = "TAMAR"
            elif re.match(r"(BONCER|LECER)/\$\+CER/\d\d-", n):
                tipo = "CER"
            else:
                continue
            nums = [x for x in c[2:] if isinstance(x, (int, float))]
            vno = nums[-2]                       # valor nominal residual, en miles de USD
            for b in bonos:
                if b["tipo"] == tipo and b["mat"] == mat and not b["flujos"]:
                    out[b["id"]] = vno / 1000 * (1 if tipo == "DL" else tc)
                    caps[b["id"]] = nums[-1] / vno if tipo in ("TF", "TAMAR") and vno else 1
    return out, caps


def tabla(filas):
    """[(rótulo, [valores])] y encabezados de una hoja de perfil de vencimientos."""
    cab, out = None, []
    for r in filas:
        v = [x for x in r if x is not None]
        if cab is None:
            # el encabezado son fechas (meses) o años; en la planilla de septiembre la hoja mensual
            # del año en curso trae solo oct-dic + el total del año (4 columnas)
            if len(v) >= 3 and all(isinstance(x, (dt.datetime, int, float)) for x in v[:5]):
                cab = [(i, x) for i, x in enumerate(r) if x is not None]
            continue
        nom = next((x.strip() for x in r if isinstance(x, str) and x.strip()), None)
        if nom:
            out.append((nom, {(c.strftime("%Y-%m") if isinstance(c, dt.datetime) else str(int(c))): float(r[i] or 0)
                              for i, c in cab if (isinstance(c, dt.datetime) or (isinstance(c, (int, float)) and c > 2000))
                              and i < len(r) and isinstance(r[i], (int, float, type(None)))}))
    return out


# Renglones de la planilla que NO son bonos del modelo, por grupo. El resto de la deuda en moneda
# extranjera va a «otros», por diferencia contra el total, para que la suma cierre siempre.
USD = [("bonos", r"^BONO (GLOBAL|R\.A\.)/|^(BONAR|BONTE)/U\$S|^Par/(U\$S|EUR|JPY)|^Discount/JPY"),
       ("intra", r"^LETRA INTRANSFERIBLE"),
       ("fmi", r"^\. FMI$")]
PES_CER = r"^Discount/\$|^Par/\$|^CUASIPAR|^BONCER/\$\+CER/2,25|^BONCER/\$/2,50"
PES_TF = r"^BONTE/\$|^BONTE /\$|^BONAR/\$"


def perfil(filas):
    t = tabla(filas)
    per = list(t[0][1])

    def suma(pat):
        z = dict.fromkeys(per, 0.0)
        for n, v in t:
            if re.search(pat, n):
                for p in per:
                    z[p] += v.get(p, 0)
        return z

    def fila(pat, k=0):
        x = [v for n, v in t if re.search(pat, n)]
        return x[k] if len(x) > k else dict.fromkeys(per, 0.0)

    me = fila(r"^TOTAL DEUDA EN MONEDA EXTRANJERA")
    g = {k: suma(p) for k, p in USD}
    oi = fila(r"^Organismos Internacionales$")
    g["org"] = {p: oi[p] - g["fmi"][p] for p in per}
    # letras del Tesoro en dólares: hoy es una sola, colocada dentro del propio sector público
    i0 = next((i for i, (n, _) in enumerate(t) if n.startswith("LETRAS DEL TESORO")), None)
    if i0 is not None:
        for n, v in t[i0 + 1:i0 + 4]:
            if n.strip(". ").startswith("En moneda extranjera"):
                g["intra"] = {p: g["intra"][p] + v.get(p, 0) for p in per}
                break
    g["otros"] = {p: me[p] - sum(g[k][p] for k in ("bonos", "intra", "fmi", "org")) for p in per}
    cer = suma(PES_CER)
    for n in (r"^Préstamos Garantizados$", r"^Pagar[ée]s( del Tesoro)?$"):
        f = fila(n)
        cer = {p: cer[p] + f[p] for p in per}
    fijo = suma(PES_TF)
    bocon = [i for i, (n, _) in enumerate(t) if re.search(r"No ajustable por CER", n) and "·" in n]
    if bocon:
        f = t[bocon[0]][1]
        fijo = {p: fijo[p] + f.get(p, 0) for p in per}
    fuco = fila(r"^FUCO$")
    fijo = {p: fijo[p] + fuco[p] for p in per}
    return {"per": per, "usd": g, "pes": {"cer": cer, "fijo": fijo, "dual36": suma(r"^BONAR DUAL"),
                                          "at": fila(r"^ADELANTOS TRANSITORIOS")}, "me": me}


# ── Licitaciones y conversiones posteriores ──────────────────────────────────────────────────────
def notas(paginas=12):
    vistos = []
    for p in range(0, paginas):
        for u in re.findall(r'href="(/noticias/[^"]+)"', bajar(f"{WEB}/economia/finanzas/noticias?page={p}")):
            if u not in vistos:
                vistos.append(u)
    return vistos


def movimientos(urls, desde, bonos):
    """[(fecha, 'circ'|'suma', ticker, monto, adjudicado)] en orden cronológico."""
    porvto = {(b["tipo"], b["mat"]): b["id"] for b in bonos}
    ids = {b["id"] for b in bonos}
    out, leidas = [], []
    for u in urls:
        conv = "para-la-conversion" in u
        if not (re.search(r"/resultado-de-la-licitacion-(por-efectivo|de-instrumentos|para-la-conversion)", u)
                or "segunda-vuelta" in u):
            continue
        ls = renglones(bajar(WEB + u))
        f = fecha_nota(ls)
        if not f or f <= desde:
            continue
        leidas.append((f, u))
        for i, l in enumerate(ls):
            if not re.search(r"\((?:\w{4,5}\s*[-–]\s*)?(nueva|nuevo|reapertura)\)", l, re.I):
                continue
            full = l if re.match(r"(LETRA|BONO)", l) else (ls[i - 1] + " " + l)
            nums = []
            for x in ls[i + 1:i + 10]:
                if not re.match(r"^(\$|USD|[\d.,]+\s*%)", x):
                    break
                nums.append(x)
            if len(nums) < 3:
                continue
            tk = re.search(r"\((\w{4,5})\s*[-–]", l)
            v = re.search(r"(\d+) DE (\w+) DE (\d{4})", full.upper())
            mat = f"{v[3]}-{MES[v[2].lower()]:02d}-{int(v[1]):02d}" if v and v[2].lower() in MES else None
            idb = tk[1] if tk and (tk[1] in ids or tk[1] == "AO29") else porvto.get((clase(full), mat))
            if not idb and "31 DE OCTUBRE DE 2029" in full.upper() and "DOLARES" in full.upper():
                idb = "AO29"
            if not idb:
                continue
            val = numero(nums[1]) if conv else numero(nums[-1])
            if val:
                out.append((f, "suma" if conv else "circ", idb, val, numero(nums[1])))
    return sorted(out, key=lambda x: (x[0], x[1] == "circ")), sorted(leidas)


def licitaciones(s, urls):
    """[[fecha, valor efectivo adjudicado en billones de $]] de los últimos 15 meses, para marcarlas en el gráfico
    de caja. Las ya cargadas en index.html no se vuelven a bajar."""
    m = re.search(r'"lics":(\[\[.*?\]\])', s)
    d = {f: v for f, v in json.loads(m[1])} if m else {}
    lim = (dt.date.today() - dt.timedelta(days=460)).isoformat()
    if not d:
        urls = notas(45)
    ult = max(d) if d else lim
    for u in urls:
        if not re.search(r"/resultado-de-(la-)?licitacion", u) or "conversion-de-la" in u or "conversion-del" in u:
            continue
        ls = renglones(bajar(WEB + u))
        f = fecha_nota(ls)
        if not f or f <= ult:
            if f and d and f < ult:
                break
            continue
        v = next((x for x in (re.search(r"adjudic[óo][^$]*\$\s*([\d.,]+) billones", l) for l in ls) if x), None)
        if v:
            d[f] = round(d.get(f, 0) + float(v[1].rstrip(".,").replace(".", "").replace(",", ".")), 3)
    return [[f, d[f]] for f in sorted(d) if f >= lim]


# ── Boletín mensual: operaciones por fuera de las licitaciones ────────────────────────────────────
def serie_bcra(idv, desde, hasta):
    j = json.loads(bajar(f"https://api.bcra.gob.ar/estadisticas/v4.0/monetarias/{idv}?desde={desde}&hasta={hasta}&limit=3000"))
    return {x["fecha"]: x["valor"] for r in j["results"] for x in r["detalle"]}


def al(serie, f):
    return serie[max(k for k in serie if k <= f)]


def boletin():
    hoy = dt.date.today().replace(day=1)
    for _ in range(4):
        fin = hoy - dt.timedelta(days=1)
        u = f"{WEB}/sites/default/files/boletin_mensual_{fin:%d_%m_%Y}.xlsx"
        try:
            d = bajar(u, True)
            if d[:2] == b"PK":
                wb = openpyxl.load_workbook(io.BytesIO(d), read_only=True, data_only=True)
                return u, fin.isoformat(), [list(r) for r in wb["A.4"].iter_rows(values_only=True)]
        except Exception:
            pass
        hoy = fin.replace(day=1)
    raise SystemExit("No se encontró el boletín mensual de deuda")


def flujos_boletin(filas, desde, hasta):
    """{(mes, rótulo): [emitido, cancelado]} en millones de USD, para los meses posteriores a la planilla."""
    ab = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
    cab, cols, sec, out = None, {}, None, {}
    for r in filas:
        if cab is None:
            for i, c in enumerate(r):
                q = None
                if isinstance(c, dt.datetime):
                    q = c.strftime("%Y-%m")
                else:
                    m = re.match(r"(\w{3})-(\d\d)\b", str(c or ""))
                    if m and m[1] in ab:
                        q = f"20{m[2]}-{ab.index(m[1]) + 1:02d}"
                if q and desde[:7] < q <= hasta[:7]:
                    cols[i] = q
            if cols:
                cab = True
            continue
        n = next((c.strip() for c in r if isinstance(c, str) and c.strip()), None)
        if not n:
            continue
        if n.startswith("1 - Financiamiento"):
            sec = 0
        elif n.startswith("2 - Amortizaciones"):
            sec = 1
        elif re.match(r"(a\)|3 -|IV)", n):
            sec = None
        elif sec is not None:
            for i, q in cols.items():
                if i < len(r) and isinstance(r[i], (int, float)) and r[i]:
                    out.setdefault((q, n), [0.0, 0.0])[sec] += r[i]
    return out


def bono_de(rot, bonos):
    f = re.search(r"/(\d\d?)-(\d\d?)-(\d{2,4})$", rot)
    if not f:
        return None
    mat = f"{int(f[3]) % 100 + 2000}-{int(f[2]):02d}-{int(f[1]):02d}"
    if "TAMAR" in rot:
        tipo = "TAMAR"
    elif rot.startswith("BONCER/$/0%"):
        tipo = "CER"
    elif rot.startswith("BONCAP/$"):
        tipo = "TF"
    elif rot.startswith("BONTE/U$S"):
        tipo = "DL"
    else:
        return None
    return next((b["id"] for b in bonos if b["tipo"] == tipo and b["mat"] == mat and not b["flujos"]), None)


def por_fuera(flu, bonos, base, movs, emis, caps, corte, hasta):
    """Millones de VNO que cada bono sumó o perdió por fuera de licitaciones y conversiones, y todavía no
    están en su último «VNO en circulación». Devuelve también los avisos de los grupos sin abrir."""
    meses = sorted({q for q, _ in flu})
    fin = {q: (dt.date(int(q[:4]), int(q[5:]), 28) + dt.timedelta(days=4)).replace(day=1) - dt.timedelta(days=1) for q in meses}
    tcs = serie_bcra(5, "2026-01-01" if hasta < "2027" else f"{hasta[:4]}-01-01", hasta)
    cers = serie_bcra(30, min(emis.values()), hasta)
    neto = {}
    for (q, rot), (e, c) in flu.items():
        idb = bono_de(rot, bonos)
        if not idb:
            continue
        f = fin[q].isoformat()
        k = 1.0
        usd = idb in ("TMVE8",) or rot.startswith("BONTE/U$S")
        if not usd:
            k = al(tcs, f)
            if "CER" in rot:                       # el boletín ajusta con el CER de la emisión, sin los 10 hábiles
                k /= al(cers, f) / al(cers, emis[idb])
        # las bajas de los que capitalizan TAMAR vienen a valor actualizado (≈2,6 % por mes desde la planilla)
        kc = k
        if idb in caps and not usd and "CER" not in rot:
            kc = k / (caps[idb] * 1.026 ** ((int(q[:4]) - int(corte[:4])) * 12 + int(q[5:]) - int(corte[5:7])))
        neto[idb] = neto.get(idb, 0) + e * k - c * kc
    resto = {}
    for idb, v in neto.items():
        prev, embebido, adj = base.get(idb, 0), 0.0, 0.0
        for f, tipo, t, val, a in movs:
            if t != idb:
                continue
            adj += a if f <= hasta else 0
            if tipo == "circ":
                embebido += val - prev - a
                prev = val
            else:
                prev += val
        r = v - adj - embebido
        if abs(r) > max(0.02 * prev, 1):            # menos de 2 % es ruido de tipo de cambio y redondeo
            resto[idb] = r
    avisos = []
    for q in meses:
        em = sum(e for (m, n), (e, _) in flu.items() if m == q and n.startswith("LETES - U$S - Pagan"))
        # se liquida a los 2 días hábiles: la licitación de fin de mes cae casi siempre dentro del mismo mes
        ids = {b["id"] for b in bonos if b["id"][0] == "D"}
        t = sum(a for f, tipo, i, val, a in movs if f[:7] == q and i in ids)   # movs ya trae los AJUSTES
        if q == meses[-1] and abs(em - t) > max(5, 0.01 * em):
            avisos.append(f"LELINK {q}: el boletín informa USD {em:.0f} M emitidos y se explican {t:.0f}: falta una operación en AJUSTES")
    return resto, avisos


# ── Resultado fiscal ─────────────────────────────────────────────────────────────────────────────
def fiscal(urls):
    j = json.loads(bajar("https://apis.datos.gob.ar/series/api/series/?format=json&limit=1000&start_date=2023-01-01"
                         "&ids=452.3_RESULTADO_RIO_0_M_18_54,452.3_RESULTADO_ERO_0_M_20_25"))
    d = {r[0][:7]: [round(r[1], 1), round(r[2], 1)] for r in j["data"] if r[1] is not None and r[2] is not None}
    api = max(d)
    fuente = None
    for u in [x for x in urls if re.search(r"sector-publico-nacional", x)][:4]:
        m = re.search(r'href="([^"]*imig[^"]*\.xlsx)"', bajar(WEB + u), re.I)
        if not m:
            continue
        x = m[1] if m[1].startswith("http") else WEB + m[1]
        wb = openpyxl.load_workbook(io.BytesIO(bajar(x, True)), read_only=True, data_only=True)
        ws = next((w for w in wb if "ensual" in w.title), None)
        an = re.search(r"/(\d{4})/(\d\d)/", x)
        if not ws or not an:
            continue
        filas = {}
        for r in ws.iter_rows(values_only=True):
            v = [c for c in r if c is not None]
            if v and isinstance(v[0], str) and v[0].strip() in ("RESULTADO PRIMARIO", "RESULTADO FINANCIERO"):
                filas[v[0].strip()] = [c for c in v[1:] if isinstance(c, (int, float))][:12]
        if len(filas) < 2:
            continue
        anio = int(an[1]) - (1 if an[2] == "01" else 0)
        for k, (p, f) in enumerate(zip(filas["RESULTADO PRIMARIO"], filas["RESULTADO FINANCIERO"])):
            mm = f"{anio}-{k + 1:02d}"
            if mm in d and (abs(d[mm][0] - p) > 1 or abs(d[mm][1] - f) > 1):
                raise SystemExit(f"Fiscal {mm}: la API dice {d[mm]} y la planilla {p:.1f} / {f:.1f}")
            d.setdefault(mm, [round(p, 1), round(f, 1)])
        fuente = x
        break
    return [[k] + d[k] for k in sorted(d)], api, fuente


def tc_a3500(fecha):
    d = (dt.date.fromisoformat(fecha) - dt.timedelta(days=9)).isoformat()
    j = json.loads(bajar(f"https://api.bcra.gob.ar/estadisticas/v4.0/monetarias/5?desde={d}&hasta={fecha}"))
    return max((x["fecha"], x["valor"]) for x in j["results"][0]["detalle"])[1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ver", action="store_true")
    a = ap.parse_args()
    ruta = RAIZ / "index.html"
    s = ruta.read_text(encoding="utf-8")
    bonos = bonos_modelo(s)
    url, corte, hojas = planilla()
    tc = tc_a3500(corte)
    base, caps = stock_base(hojas, tc, bonos)
    urls = notas()
    movs, leidas = movimientos(urls, corte, bonos)
    movs = sorted(movs + [(f, "suma", i, v, v) for f, i, v, _ in AJUSTES if f > corte], key=lambda x: (x[0], x[1] == "circ"))
    stock = {k: [round(v, 1), corte] for k, v in base.items()}
    for f, tipo, idb, v, _ in movs:
        stock[idb] = [round(v if tipo == "circ" else stock.get(idb, [0])[0] + v, 1), f]
    urlb, cierre, a4 = boletin()
    resto, errores = por_fuera(flujos_boletin(a4, corte, cierre), bonos, base, movs, emisiones(s), caps, corte, cierre)
    for k, v in resto.items():
        stock[k] = [round(stock[k][0] + v, 1), max(cierre, stock[k][1]), 1]   # 1 = incluye canje, monto aproximado
    for b in bonos:
        if not b["flujos"] and b["id"] not in stock:
            errores.append(f"{b['id']}: sin monto en circulación")
    p = {k: perfil(hojas[k]) for k in ("A.3.2", "A.3.3", "A.3.4", "A.3.5", "A.3.7", "A.3.8")}

    def une(caps, ints, grupo, sub, periodos):
        out = {}
        for c, i in zip(caps, ints):
            for q in p[c]["per"]:
                if periodos(q):
                    v = [round(p[c][grupo][sub].get(q, 0), 2), round(p[i][grupo][sub].get(q, 0), 2)]
                    if any(abs(x) >= 0.05 for x in v):
                        out[q] = v
        return out

    mens = ("A.3.2", "A.3.4"), ("A.3.3", "A.3.5")
    anual = ("A.3.7",), ("A.3.8",)
    ofi = {}
    for grupo, subs in (("usd", ("bonos", "fmi", "org", "intra", "otros")), ("pes", ("cer", "fijo", "dual36", "at"))):
        ofi[grupo] = {x: {"m": une(*mens, grupo, x, lambda q: "-" in q), "a": une(*anual, grupo, x, lambda q: "-" not in q)}
                      for x in subs}
    # control: los meses del año siguiente suman lo que dice el perfil anual
    sig = str(int(corte[:4]) + (1 if corte[5:7] != "12" else 1))
    for grupo in ofi:
        for x, v in ofi[grupo].items():
            sm = sum(sum(c) for q, c in v["m"].items() if q[:4] == sig)
            sa = sum(v["a"].get(sig, [0, 0]))
            if abs(sm - sa) > max(1, abs(sa) * .005):
                errores.append(f"perfil {grupo}/{x} {sig}: meses {sm:.1f} contra año {sa:.1f}")
    fis, api, fuente = fiscal(urls)
    data = {"corte": corte, "boletin": cierre, "tc": tc, "planilla": url, "ultimaLic": leidas[-1][0] if leidas else corte,
            "ao29": stock.pop("AO29", None), "stock": stock, "lics": licitaciones(s, urls), "ofi": ofi, "fiscal": fis, "fiscalFuente": fuente}
    print("Planilla:", url, "· A3500", tc)
    print("Boletín mensual:", urlb)
    print("Por fuera de licitaciones (millones de VNO):", {k: round(v) for k, v in resto.items()} or "nada")
    print("Notas leídas:", len(leidas), "de", leidas[0][0] if leidas else "-", "a", data["ultimaLic"])
    for b in bonos:
        print(f"  {b['id']:6} {b['tipo']:5} {b['mat']}", stock.get(b["id"], "planilla (con cupones)" if b["flujos"] else "FALTA"))
    print("AO29", data["ao29"])
    print("Licitaciones:", len(data["lics"]), data["lics"][:1], data["lics"][-1:])
    print("Fiscal: API hasta", api, "· total hasta", fis[-1])
    if errores:
        print("ERRORES:\n  " + "\n  ".join(errores))
        return 1
    if a.ver:
        print(json.dumps(ofi, ensure_ascii=False)[:3000])
        return 0
    bloque = f"{INI} (lo escribe scripts/tesoro.py: no editar a mano)\nvar TES_DATA={json.dumps(data, ensure_ascii=False, separators=(',', ':'))};\n"
    i, k = s.index(INI), s.index(FIN)
    if s[i:k] != bloque:
        ruta.write_text(s[:i] + bloque + s[k:], encoding="utf-8")
        print("index.html actualizado")
    else:
        print("Sin cambios")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Datos de la solapa Banco Central: balance cambiario mensual del BCRA.

Arma el bloque BC_DATA de index.html con la API «Evolución del mercado de cambios» del BCRA
(/indicadorescambiarios/v1/balance y /mercado, un pedido por mes, desde enero de 2003).
También arma BC_SEC (quién vende y quién compra, desde enero de 2024) con /sectores: por mes, el neto de los
sectores 1 a 29, los dólares comprados para tarjeta (código 6000) y las compras del BCRA (serie 78).
Las reservas y las compras diarias no pasan por acá: la página las lee en vivo.

Uso:
  python scripts/bancocentral.py          # agrega los meses que falten (y vuelve a bajar los últimos 12, por revisiones)
  python scripts/bancocentral.py --todo   # baja todo de nuevo

La API devuelve ceros en los meses que todavía no cargó, aunque el informe del BCRA ya haya salido (se publica a fin
del mes siguiente). Para esos meses se usa la planilla del informe (ANEXO, hoja «Balance Cambiario»), que trae las
mismas cifras; cuando la API los publica, se reemplazan. Necesita openpyxl. Si no está en ninguna de las dos, no se carga.
Termina con código 1 (sin tocar nada) si en algún mes los conceptos no suman la variación de reservas (tolerancia: USD 10 M, por redondeos del BCRA).
"""
import argparse
import concurrent.futures as cf
import datetime as dt
import io
import json
import pathlib
import re
import sys
import time
import urllib.request

RAIZ = pathlib.Path(__file__).resolve().parent.parent
API = "https://api.bcra.gob.ar/indicadorescambiarios/v1"
ANEXO = "https://www.bcra.gob.ar/archivos/Pdfs/PublicacionesEstadisticas/informes/anexo-estadistico-mercado-cambios-balance-cambiario.xlsx"
INI, FIN = "// BC_DATA:INICIO", "// BC_DATA:FIN"
# códigos del balance, en el orden de las columnas; al final, viajes y tarjetas (9 y 25) del mercado de cambios
BAL = [1015, 1016, 1018, 1019, 1022, 1023, 1025, 1026, 1028, 1029, 2003, 3016, 3017, 3019, 3020, 3022, 3023, 3025, 3026,
       3028, 3029, 3031, 3032, 3033, 3034, 3035, 3036, 3037, 3038, 4001, 4002, 4003, 4004]
MER = [9, 25]
EGRESOS = {1016, 1019, 1023, 1026, 1029, 3017, 3020, 3023, 3026, 3029, 3032}
FUERA = {4002, 4003, 4004}


# columna de la planilla -> código de la API
HOJA = dict(zip("bal003 bal004 bal006 bal007 bal010 bal011 bal017 bal018 bal020 bal021 bal023 bal026 bal027 bal029 bal030 bal032 "
                "bal033 bal035 bal036 bal038 bal039 bal041 bal042 bal043 bal044 bal045 bal046 bal047 bal048 bal049 bal050 bal051 "
                "bal052 bal053".split(), BAL + [6000]))
VIAJES = "Viajes y otros pagos con tarjeta"


def pedir(ruta):
    for k in range(5):
        try:
            r = urllib.request.urlopen(urllib.request.Request(API + ruta, headers={"User-Agent": "Mozilla/5.0"}), timeout=60)
            j = json.loads(r.read())
            if "rubros" in j:
                return j
        except Exception:
            pass
        time.sleep(2 * (k + 1))
    raise SystemExit(f"La API del BCRA no respondió: {ruta}")


def plano(j):
    out = {}

    def f(n):
        out.setdefault(n["codigo"], float(n["monto"] or 0))
        for h in n.get("hijos") or []:
            f(h)
    for r in j["rubros"]:
        f(r)
    return out


def mes(q):
    p = q.replace("-", "")
    b = plano(pedir(f"/balance?periodo={p}"))
    if not any(b.values()):
        return q, None
    m = plano(pedir(f"/mercado?periodo={p}"))
    return q, [round(b.get(c, 0), 1) for c in BAL] + [round(m.get(c, 0), 1) for c in MER]


def planilla():
    """{mes: {código: monto}} con todos los meses de la planilla del informe"""
    import openpyxl
    r = urllib.request.urlopen(urllib.request.Request(ANEXO, headers={"User-Agent": "Mozilla/5.0"}), timeout=300)
    F = list(openpyxl.load_workbook(io.BytesIO(r.read()), read_only=True, data_only=True)["Balance Cambiario"].iter_rows(values_only=True, max_col=60))
    h = next(i for i, f in enumerate(F) if f[0] == "bal000")
    col = {c: i for i, c in enumerate(F[h]) if c}
    out = {}
    for f in F[h + 1:]:
        if isinstance(f[0], dt.datetime):
            out.setdefault(f[0].strftime("%Y-%m"), {k: float(f[col[c]] or 0) for c, k in HOJA.items()})
    return out


def leer_sectores(q):
    for k in range(5):
        try:
            u = f"{API}/sectores?periodo={q.replace('-', '')}"
            return json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=90).read())[0]["Sectores"]
        except Exception:
            time.sleep(2 * (k + 1))
    raise SystemExit(f"La API del BCRA no respondió los sectores de {q}")


def viajes(S):
    """ingresos y egresos por viajes y tarjetas, del detalle por sector (sector 0 = total)"""
    v = [0.0, 0.0]

    def f(n):
        if n["sector"] == 0 and n["descripción"].startswith(VIAJES) and not n.get("hijos"):
            v[0 if n["monto"] > 0 else 1] += n["monto"] / 1e6
        for h in n.get("hijos") or []:
            f(h)
    for r in S:
        f(r)
    return v


def compras():
    u = "https://api.bcra.gob.ar/estadisticas/v4.0/monetarias/78?desde=2024-01-01&limit=3000"
    r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60)
    out = {}
    for x in json.loads(r.read())["results"][0]["detalle"]:
        out[x["fecha"][:7]] = out.get(x["fecha"][:7], 0) + x["valor"]
    return out


def sectores(q, tarjeta=None):
    S = leer_sectores(q)
    v = [0.0] * 30
    for x in S:
        v[x["sector"]] += x["monto"] / 1e6
    m = plano(pedir(f"/mercado?periodo={q.replace('-', '')}"))
    if abs(sum(v[1:]) - v[0]) > 10 or (any(m.values()) and abs(v[0] - m[5000]) > 10) or not any(v):
        raise SystemExit(f"ERROR: los sectores de {q} no suman el total del mercado")
    return q, [round(x, 1) for x in v[1:]] + [round(m.get(6000) or tarjeta or 0, 1)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--todo", action="store_true")
    a = ap.parse_args()
    ruta = RAIZ / "index.html"
    s = ruta.read_text(encoding="utf-8")
    i, k = s.index(INI), s.index(FIN)
    m = re.search(r"var BC_DATA=(\{.*?\});\n", s[i:k])
    d = {} if a.todo or not m else {f[0]: f[1:] for f in json.loads(m[1])["m"]}
    hoy = dt.date.today()
    todos = [f"{y}-{n:02d}" for y in range(2003, hoy.year + 1) for n in range(1, 13) if (y, n) < (hoy.year, hoy.month)]
    ult = max(d) if d else None
    pedir_ = [q for q in todos if q not in d or (ult and q > f"{int(ult[:4]) - 1}{ult[4:]}")]
    sin = []  # meses que la API todavía no tiene
    with cf.ThreadPoolExecutor(4) as ex:
        for q, v in ex.map(mes, pedir_):
            if v:
                d[q] = v
            else:
                sin.append(q)
    extra = {}
    if sin:
        P, u = planilla(), max(q for q in d if q not in sin)
        dif = max(abs(P[u][c] - x) for c, x in zip(BAL, d[u]))  # control: tienen que coincidir en el último mes común
        if dif > 1:
            raise SystemExit(f"ERROR: la planilla y la API difieren en {u} (hasta {dif:.1f})")
        extra = {q: P[q] for q in sin if q in P}
    for q, b in extra.items():
        d[q] = [round(b[c], 1) for c in BAL] + [round(x, 1) for x in viajes(leer_sectores(q))]
        print("Tomado de la planilla del informe:", q)
    malos = []
    for q, v in d.items():
        t = sum(x * (-1 if c in EGRESOS else 1) for c, x in zip(BAL, v) if c not in FUERA)
        if abs(t - v[BAL.index(4002)]) > 10:
            malos.append(f"{q}: suma {t:.1f} contra {v[BAL.index(4002)]:.1f}")
    print("Meses:", len(d), "de", min(d), "a", max(d), "· pedidos", len(pedir_))
    faltan = [q for q in todos if q < max(d) and q not in d]
    if malos or faltan:
        print("ERRORES:", malos[:12], "faltan", faltan[:12])
        return 1
    m = re.search(r"var BC_SEC=(\[.*?\]);\n", s[i:k])
    sec = {} if a.todo or not m else {f[0]: f[1:31] for f in json.loads(m[1])}
    with cf.ThreadPoolExecutor(3) as ex:
        sec.update(ex.map(lambda q: sectores(q, extra.get(q, {}).get(6000)), [q for q in sorted(d) if q >= "2024-01" and (q not in sec or q in pedir_[-12:])]))
    com = compras()
    sec = [[q] + sec[q] + [round(com.get(q, 0), 1)] for q in sorted(sec)]
    print("Sectores:", len(sec), "meses de", sec[0][0], "a", sec[-1][0])
    dat = {"cod": BAL + MER, "m": [[q] + [int(x) if x == int(x) else x for x in d[q]] for q in sorted(d)]}
    bloque = f"{INI} (lo escribe scripts/bancocentral.py: no editar a mano)\nvar BC_DATA={json.dumps(dat, separators=(',', ':'))};\nvar BC_SEC={json.dumps(sec, separators=(',', ':'))};\n"
    if s[i:k] != bloque:
        ruta.write_text(s[:i] + bloque + s[k:], encoding="utf-8")
        print("index.html actualizado")
    else:
        print("Sin cambios")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Datos de la solapa Banco Central: balance cambiario mensual del BCRA.

Arma el bloque BC_DATA de index.html con la API «Evolución del mercado de cambios» del BCRA
(/indicadorescambiarios/v1/balance y /mercado, un pedido por mes, desde enero de 2003).
Las reservas y las compras diarias no pasan por acá: la página las lee en vivo.

Uso:
  python scripts/bancocentral.py          # agrega los meses que falten (y vuelve a bajar los últimos 12, por revisiones)
  python scripts/bancocentral.py --todo   # baja todo de nuevo

La API devuelve ceros en los meses que todavía no publicó: esos no se cargan.
Termina con código 1 (sin tocar nada) si en algún mes los conceptos no suman la variación de reservas (tolerancia: USD 10 M, por redondeos del BCRA).
"""
import argparse
import concurrent.futures as cf
import datetime as dt
import json
import pathlib
import re
import sys
import time
import urllib.request

RAIZ = pathlib.Path(__file__).resolve().parent.parent
API = "https://api.bcra.gob.ar/indicadorescambiarios/v1"
INI, FIN = "// BC_DATA:INICIO", "// BC_DATA:FIN"
# códigos del balance, en el orden de las columnas; al final, viajes y tarjetas (9 y 25) del mercado de cambios
BAL = [1015, 1016, 1018, 1019, 1022, 1023, 1025, 1026, 1028, 1029, 2003, 3016, 3017, 3019, 3020, 3022, 3023, 3025, 3026,
       3028, 3029, 3031, 3032, 3033, 3034, 3035, 3036, 3037, 3038, 4001, 4002, 4003, 4004]
MER = [9, 25]
EGRESOS = {1016, 1019, 1023, 1026, 1029, 3017, 3020, 3023, 3026, 3029, 3032}
FUERA = {4002, 4003, 4004}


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
    with cf.ThreadPoolExecutor(4) as ex:
        for q, v in ex.map(mes, pedir_):
            if v:
                d[q] = v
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
    dat = {"cod": BAL + MER, "m": [[q] + [int(x) if x == int(x) else x for x in d[q]] for q in sorted(d)]}
    bloque = f"{INI} (lo escribe scripts/bancocentral.py: no editar a mano)\nvar BC_DATA={json.dumps(dat, separators=(',', ':'))};\n"
    if s[i:k] != bloque:
        ruta.write_text(s[:i] + bloque + s[k:], encoding="utf-8")
        print("index.html actualizado")
    else:
        print("Sin cambios")
    return 0


if __name__ == "__main__":
    sys.exit(main())

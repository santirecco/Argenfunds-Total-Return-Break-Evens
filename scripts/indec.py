"""Datos del INDEC para la solapa Agregados monetarios (ecuación cuantitativa).

Arma dos bloques de index.html con las planillas oficiales del INDEC:
  - EMAE (Estimador mensual de actividad económica), sh_emae_mensual_base2004.xls: índice original y
    desestacionalizado, base 2004=100. Se guarda la serie entera de la última publicación, para no mezclar
    datos de informes distintos (el desestacionalizado se revisa hacia atrás en cada informe).
  - PBI trimestral, sh_oferta_demanda_MM_AA.xls (cuadros 1 y 8 del informe de avance del nivel de
    actividad): a precios corrientes y a precios de 2004. Son valores trimestrales a ritmo anual (el
    «Total» del año es su promedio).

La página no los puede leer en vivo: el INDEC no permite consultas desde otro sitio (CORS).

Uso:
  python scripts/indec.py          # baja todo, controla y reescribe los bloques de index.html
  python scripts/indec.py --ver    # muestra el resultado sin tocar index.html

Termina con código 1 (sin tocar nada) si algún control no cierra. Necesita xlrd.
"""
import argparse
import datetime as dt
import json
import pathlib
import sys
import time
import urllib.request

import xlrd

RAIZ = pathlib.Path(__file__).resolve().parent.parent
FTP = "https://www.indec.gob.ar/ftp/cuadros/economia/"
EMAE_XLS = FTP + "sh_emae_mensual_base2004.xls"
DESDE = "2016-01"   # primer mes guardado
MESES = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
INI_E, FIN_E = "//@@EMAE_INDEC", "//@@EMAE_INDEC_FIN"
INI_P, FIN_P = "//@@PIB_INDEC", "//@@PIB_INDEC_FIN"


def bajar(url):
    for k in range(4):
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=90)
            return r.read()
        except Exception as e:
            if getattr(e, "code", None) == 404 or k == 3:
                raise
            time.sleep(3 * (k + 1))


def emae(errores):
    b = xlrd.open_workbook(file_contents=bajar(EMAE_XLS))
    s = b.sheet_by_index(0)
    filas, anio = [], None
    for r in range(s.nrows):
        a, m = s.cell_value(r, 0), str(s.cell_value(r, 1)).strip().lower()
        if isinstance(a, float) and a > 2000:
            anio = int(a)
        if anio and m in MESES:
            ori, ia, sa = s.cell_value(r, 2), s.cell_value(r, 3), s.cell_value(r, 4)
            if isinstance(ori, float) and isinstance(sa, float):
                filas.append([f"{anio}-{MESES.index(m) + 1:02d}", ori, sa, ia])
    if len(filas) < 200:
        errores.append(f"EMAE: solo {len(filas)} meses en la planilla")
        return None
    # controles: meses consecutivos, valores razonables y variación interanual igual a la publicada
    for i in range(1, len(filas)):
        y0, m0 = map(int, filas[i - 1][0].split("-"))
        y1, m1 = map(int, filas[i][0].split("-"))
        if (y1 * 12 + m1) - (y0 * 12 + m0) != 1:
            errores.append(f"EMAE: salto entre {filas[i - 1][0]} y {filas[i][0]}")
    for i, f in enumerate(filas):
        if not (60 < f[1] < 300 and 60 < f[2] < 300):
            errores.append(f"EMAE {f[0]}: valor fuera de rango {f[1]:.1f} / {f[2]:.1f}")
        if i >= 12 and isinstance(f[3], float) and abs((f[1] / filas[i - 12][1] - 1) * 100 - f[3]) > 0.06:
            errores.append(f"EMAE {f[0]}: la variación interanual calculada no coincide con la publicada")
    ult = filas[-1][0]
    hoy = dt.date.today()
    if (hoy.year * 12 + hoy.month) - (int(ult[:4]) * 12 + int(ult[5:])) > 5:
        errores.append(f"EMAE: el último dato ({ult}) tiene más de 5 meses")
    return [[f[0], round(f[1], 3), round(f[2], 3)] for f in filas if f[0] >= DESDE]


def oferta_demanda():
    """La planilla cambia de nombre con cada informe (sh_oferta_demanda_12_26.xls): se prueba hacia atrás."""
    hoy = dt.date.today()
    for k in range(0, 15):
        y, m = divmod(hoy.year * 12 + hoy.month - 1 - k, 12)
        url = f"{FTP}sh_oferta_demanda_{m + 1:02d}_{str(y)[2:]}.xls"
        try:
            d = bajar(url)
        except Exception:
            continue
        if d[:4] == b"\xd0\xcf\x11\xe0":   # planilla de Excel (no una página de error)
            return url, xlrd.open_workbook(file_contents=d)
    raise RuntimeError("no se encontró la planilla sh_oferta_demanda de los últimos 15 meses")


def trimestres(hoja):
    """{'2026-07': valor} con la fila del PIB (código B1b); saltea las columnas «Total»."""
    fila = next(r for r in range(hoja.nrows) if str(hoja.cell_value(r, 0)).strip() == "B1b")
    out, anio = {}, None
    for c in range(2, hoja.ncols):
        a = hoja.cell_value(3, c)
        if a not in ("", None):
            anio = int(str(a).split()[0].split(".")[0])
        q = str(hoja.cell_value(4, c)).strip()
        v = hoja.cell_value(fila, c)
        if anio and q[:1] in "1234" and "trim" in q and isinstance(v, float):
            out[f"{anio}-{(int(q[0]) - 1) * 3 + 1:02d}"] = v
    return out


def pib(errores):
    url, b = oferta_demanda()
    real, nom = trimestres(b.sheet_by_name("cuadro 1")), trimestres(b.sheet_by_name("cuadro 8"))
    defl = trimestres(b.sheet_by_name("cuadro 9"))
    qs = sorted(q for q in nom if q in real and q >= DESDE)
    if len(qs) < 30:
        errores.append(f"PBI: solo {len(qs)} trimestres")
    for q in qs:
        if q in defl and abs(nom[q] / real[q] * 100 / defl[q] - 1) > 0.002:
            errores.append(f"PBI {q}: corrientes / constantes no da el índice de precios implícitos publicado")
    for a, b_ in zip(qs, qs[1:]):
        if nom[b_] / nom[a] < 0.8:
            errores.append(f"PBI: el nominal cae más de 20% entre {a} y {b_}")
    hoy = dt.date.today()
    if qs and (hoy.year * 12 + hoy.month) - (int(qs[-1][:4]) * 12 + int(qs[-1][5:])) > 11:
        errores.append(f"PBI: el último trimestre ({qs[-1]}) tiene más de 9 meses")
    return url, [[q, round(nom[q]), round(real[q])] for q in qs]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ver", action="store_true")
    a = ap.parse_args()
    ruta = RAIZ / "index.html"
    s = ruta.read_text(encoding="utf-8")
    errores = []
    E = emae(errores)
    url_p, P = pib(errores)
    if E:
        print(f"EMAE: {len(E)} meses, {E[0][0]} a {E[-1][0]} · último original {E[-1][1]} · desestacionalizado {E[-1][2]}")
    print(f"PBI: {len(P)} trimestres, {P[0][0]} a {P[-1][0]} · último a precios corrientes {P[-1][1]:,} millones ({url_p.rsplit('/', 1)[1]})")
    if errores:
        print("ERRORES:\n  " + "\n  ".join(errores))
        return 1
    if a.ver:
        return 0

    def bloque(ini, fin, var, fuente, coment, filas):
        cuerpo = ",\n".join("  " + ",".join(json.dumps(f) for f in filas[i:i + 6]) for i in range(0, len(filas), 6))
        return (f"var {var}={{{ini} (lo escribe scripts/indec.py: no editar a mano)\n"
                f"  fuente:{json.dumps(fuente)}, ultimo:{json.dumps(filas[-1][0])},\n"
                f"  // {coment}\n  rows:[\n{cuerpo}\n  ]\n}};{fin}")

    nuevo = s
    for ini, fin, txt in (
        (INI_E, FIN_E, bloque(INI_E, FIN_E, "EMAE_INDEC", "INDEC, " + EMAE_XLS.rsplit("/", 1)[1], "[mes, índice original, desestacionalizado] · base 2004=100", E)),
        (INI_P, FIN_P, bloque(INI_P, FIN_P, "PIB_INDEC", "INDEC, " + url_p.rsplit("/", 1)[1], "[trimestre (primer mes), PBI a precios corrientes, a precios de 2004] · millones de $, ritmo anual", P)),
    ):
        i = nuevo.index("var ", nuevo.rindex("\n", 0, nuevo.index(ini)))
        k = nuevo.index(fin) + len(fin)
        nuevo = nuevo[:i] + txt + nuevo[k:]
    if nuevo != s:
        ruta.write_text(nuevo, encoding="utf-8")
        print("index.html actualizado")
    else:
        print("Sin cambios")
    return 0


if __name__ == "__main__":
    sys.exit(main())

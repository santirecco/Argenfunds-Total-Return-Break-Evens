"""Bases automáticas de la solapa Evolución.

Abre index.html en un navegador sin pantalla, trae los precios en vivo (data912, DolarAPI, BCRA)
igual que cuando se aprieta "Precios en vivo", y guarda la foto del mercado que arma la propia
página (buildSnapshot). Cada foto queda en evolucion/historial/AAAA-MM-DD.json y las que la página
necesita para elegir sus bases van a evolucion/bases.json.

Uso:
  python scripts/evolucion.py capturar
      Foto del último cierre. Los precios se guardan con la fecha del día hábil al que pertenecen, no con
      la de la corrida: GitHub suele largar la tarea programada horas tarde (a veces a la mañana siguiente
      o en plena rueda), así que a la mañana o en un feriado o fin de semana la foto va al día hábil
      anterior, y con la rueda abierta no se guarda nada. Si el mercado no operó, tampoco.
  python scripts/evolucion.py desde-commit <commit> <AAAA-MM-DDTHH:MM>
      Foto armada con los precios guardados en una versión vieja de index.html del repo
      (para completar días que la tarea no capturó). La hora es la del commit, en hora Argentina.
  python scripts/evolucion.py recalcular <AAAA-MM-DD guardado> <AAAA-MM-DD cierre>
      Corrige una foto guardada con la fecha equivocada: mismos precios, TC y TAMAR, pero con los días al
      vencimiento, las TNA y los break-evens del cierre indicado, armados con la versión de index.html con
      la que se tomó la foto. Si las fechas son distintas, borra el archivo viejo.
  python scripts/evolucion.py reconstruir <AAAA-MM-DD> <precios.json>
      Arma un cierre que no se guardó a partir de precios de cierre de otra fuente. precios.json:
      {"bonds": {"T30J7": 133.727, ...}, "tcSpot": 1629.41, "fuente": "de dónde salen"} (precios en la
      misma unidad que P en BONDS). Usa la versión de index.html vigente ese día y el reloj de su cierre;
      solo quedan los bonos con precio (y los break-evens cuyos dos bonos lo tienen).
  python scripts/evolucion.py bases
      Solo vuelve a armar evolucion/bases.json con el historial.
"""
import asyncio
import datetime as dt
import functools
import http.server
import json
import re
import pathlib
import subprocess
import sys
import tempfile
import threading
from zoneinfo import ZoneInfo

from playwright.async_api import async_playwright

RAIZ = pathlib.Path(__file__).resolve().parent.parent
APERTURA = dt.time(10, 30)   # antes de esta hora, el mercado muestra los precios del cierre anterior
CIERRE = dt.time(17, 15)     # después de esta hora, los del cierre del día
HORA_CIERRE = dt.time(17, 30)  # reloj de la página al armar la foto: días y TNA al cierre de ese día
HIST = RAIZ / "evolucion" / "historial"
BASES = RAIZ / "evolucion" / "bases.json"
TZ = ZoneInfo("America/Argentina/Buenos_Aires")


def _servir(carpeta):
    class Silencioso(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    h = functools.partial(Silencioso, directory=str(carpeta))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


# Pone en la página los precios, el TC y la TAMAR de una foto guardada (para recalcularla)
_PONER_FOTO = """(v)=>{
  BONDS.forEach(function(b){ var k=v.bonds[b.id]; if(k&&k.P>0) b.P=k.P; });
  if(v.tcSpot>0){ TC_SPOT_DISPLAY=v.tcSpot; TC_SPOT=v.tcSpot*100; }
  if(v.tamarHoy!=null) tamR=v.tamarHoy;
  try{ reclasificarCERconocidos(); reclasificarTAMARconocidos(); }catch(e){}
  try{ go(); }catch(e){}
}"""


async def _foto(carpeta, en_vivo=True, reloj=None, con_foto=None):
    srv = _servir(carpeta)
    url = f"http://127.0.0.1:{srv.server_port}/index.html"
    async with async_playwright() as p:
        nav = await p.chromium.launch()
        ctx = await nav.new_context(timezone_id="America/Argentina/Buenos_Aires", locale="es-AR",
                                    viewport={"width": 1400, "height": 900})
        # Que la página no pise las bases con las de GitHub ni dispare la carga automática de precios
        await ctx.route("**/evolucion/bases.json*", lambda r: r.abort())
        await ctx.add_init_script("try{localStorage.setItem('af-autolive','0')}catch(e){}")
        if not en_vivo:
            for patron in ("**data912.com/**", "**dolarapi.com/**"):
                await ctx.route(patron, lambda r: r.abort())
        pag = await ctx.new_page()
        errores = []
        pag.on("pageerror", lambda e: errores.append(str(e)))
        if reloj is not None:
            await pag.clock.set_fixed_time(reloj)
        await pag.goto(url, wait_until="load", timeout=180000)
        await pag.wait_for_timeout(2000)
        if en_vivo:
            await pag.evaluate("fetchLivePrecios()")
            await pag.wait_for_function(
                "(function(){var s=document.getElementById('price-status');"
                "return s&&/^[✓✗●]/.test(s.textContent);})()", timeout=90000)
            estado = await pag.evaluate("document.getElementById('price-status').textContent")
            if not estado.startswith("✓"):
                raise SystemExit(f"No se pudieron traer los precios: {estado}")
            # DolarAPI y TAMAR del BCRA llegan después; les damos tiempo
            await pag.wait_for_timeout(8000)
        else:
            estado = "precios guardados en el archivo"
        if con_foto is not None:
            await pag.evaluate(_PONER_FOTO, con_foto)
        foto = await pag.evaluate("buildSnapshot()")
        extra = await pag.evaluate("({tc:(document.getElementById('tc-spot-status')||{}).textContent||''})")
        await nav.close()
    srv.shutdown()
    if errores:
        print("Avisos de la página:", *errores[:5], sep="\n  ")
    return foto, estado, extra


def _guardar(foto, cuando, fuente, estado, dia=None):
    """cuando: momento de la captura; dia: día del cierre (por defecto, el de la captura)."""
    dia = (dia or cuando.date()).isoformat()
    foto["fecha"] = dt.date.fromisoformat(dia).strftime("%d/%m/%Y")
    foto["fechaISO"] = dia
    foto["hora"] = cuando.strftime("%H:%M")
    if cuando.date().isoformat() != dia:
        foto["capturado"] = cuando.isoformat(timespec="minutes")
    foto["fuente"] = fuente
    foto["estadoPrecios"] = estado
    if len(foto.get("bonds", {})) < 10:
        raise SystemExit(f"La foto tiene solo {len(foto.get('bonds', {}))} bonos; no se guarda.")
    HIST.mkdir(parents=True, exist_ok=True)
    (HIST / f"{dia}.json").write_text(json.dumps(foto, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Guardada la foto del {foto['fecha']} {foto['hora']}: {len(foto['bonds'])} bonos, "
          f"{len(foto.get('bei', []))} break-evens de inflación, {len(foto.get('tbe', []))} de TAMAR.")


def _historial():
    fotos = []
    for f in sorted(HIST.glob("*.json")):
        fotos.append(json.loads(f.read_text(encoding="utf-8")))
    return fotos


def _iguales(foto, ant, umbral):
    comunes = [k for k in foto["bonds"] if k in ant["bonds"]]
    if len(comunes) < 10:
        return False
    iguales = sum(1 for k in comunes if foto["bonds"][k]["P"] == ant["bonds"][k]["P"])
    return iguales / len(comunes) >= umbral


def _sin_operaciones(foto, dia):
    """True si los precios son idénticos a la última foto anterior a ese día (feriado o mercado cerrado)."""
    previas = [f for f in _historial() if f["fechaISO"] < dia.isoformat()]
    return bool(previas) and _iguales(foto, previas[-1], 0.95)


def _ya_guardada(foto, dia):
    """True si ese día ya tiene una foto con exactamente los mismos precios (otra corrida del mismo cierre)."""
    f = HIST / f"{dia.isoformat()}.json"
    return f.exists() and _iguales(foto, json.loads(f.read_text(encoding="utf-8")), 1.0)


def _feriados():
    """Feriados de la página (FERIADOS_SET en index.html): una sola lista para la página y la tarea."""
    txt = (RAIZ / "index.html").read_text(encoding="utf-8")
    i = txt.find("var FERIADOS_SET")
    j = txt.find("].forEach", i)
    return set(re.findall(r"'(\d{4}-\d{2}-\d{2})'", txt[i:j]))


def dia_del_cierre(ahora, feriados):
    """Día hábil al que pertenecen los precios que muestra el mercado en este momento, o None si la rueda
    está abierta (precios de mitad de día, que no son de cierre)."""
    def habil(d):
        return d.weekday() < 5 and d.isoformat() not in feriados
    hoy = ahora.date()
    if habil(hoy):
        if ahora.time() >= CIERRE:
            return hoy
        if ahora.time() > APERTURA:
            return None
    d = hoy - dt.timedelta(days=1)
    while not habil(d):
        d -= dt.timedelta(days=1)
    return d


def armar_bases():
    """Deja en bases.json las fotos que la página puede necesitar: los últimos cierres y el último
    cierre de cada una de las últimas semanas, meses y años."""
    fotos = _historial()
    elegidas = {}
    for f in fotos[-3:]:
        elegidas[f["fechaISO"]] = f
    for clave in (lambda d: d.isocalendar()[:2], lambda d: (d.year, d.month), lambda d: d.year):
        ultimos = {}
        for f in fotos:
            ultimos[clave(dt.date.fromisoformat(f["fechaISO"]))] = f
        for k in sorted(ultimos)[-3:]:
            elegidas[ultimos[k]["fechaISO"]] = ultimos[k]
    datos = {
        "actualizado": dt.datetime.now(TZ).isoformat(timespec="minutes"),
        "cierres": [elegidas[k] for k in sorted(elegidas)],
    }
    BASES.parent.mkdir(parents=True, exist_ok=True)
    BASES.write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("bases.json:", ", ".join(sorted(elegidas)))


def feriado_en_el_medio(dia, ahora, feriados):
    """Feriado de lunes a viernes entre el cierre y la corrida (sin contar el día del cierre). En esos
    feriados puede haber algo de operación (el 07/12/2026 data912 registró precios con poco volumen), así
    que lo que muestra el mercado ya no es el cierre de ese día."""
    d = dia + dt.timedelta(days=1)
    while d <= ahora.date():
        if d.weekday() < 5 and d.isoformat() in feriados:
            return d
        d += dt.timedelta(days=1)
    return None


def capturar():
    ahora = dt.datetime.now(TZ)
    feriados = _feriados()
    dia = dia_del_cierre(ahora, feriados)
    if dia is None:
        print(f"{ahora:%d/%m %H:%M}: la rueda está abierta y los precios no son de cierre. No se guarda nada "
              "(lo toma la próxima corrida).")
        return False
    fer = feriado_en_el_medio(dia, ahora, feriados)
    if fer is not None:
        print(f"{ahora:%d/%m %H:%M}: entre el cierre del {dia:%d/%m} y ahora hubo un feriado ({fer:%d/%m}) que pudo "
              "tener operación; los precios ya no son los de ese cierre. No se guarda nada.")
        return False
    print(f"Corrida del {ahora:%d/%m %H:%M}: los precios son del cierre del {dia:%d/%m/%Y}.")
    # La página arma la foto con el reloj en el cierre de ese día: días al vencimiento y TNA de ese cierre
    foto, estado, extra = asyncio.run(_foto(RAIZ, reloj=dt.datetime.combine(dia, HORA_CIERRE, tzinfo=TZ)))
    print("Precios:", estado, "| TC:", extra.get("tc"))
    if _sin_operaciones(foto, dia):
        print("Los precios son iguales a los del cierre anterior guardado: el mercado no operó. No se guarda nada.")
        return False
    if _ya_guardada(foto, dia):
        print(f"El cierre del {dia:%d/%m/%Y} ya estaba guardado con estos mismos precios. No se toca.")
        return False
    _guardar(foto, ahora, "cierre automático", estado, dia)
    armar_bases()
    return True


def desde_commit(commit, cuando_txt):
    cuando = dt.datetime.fromisoformat(cuando_txt).replace(tzinfo=TZ)
    with tempfile.TemporaryDirectory() as tmp:
        html = subprocess.run(["git", "-C", str(RAIZ), "show", f"{commit}:index.html"],
                              check=True, capture_output=True).stdout
        (pathlib.Path(tmp) / "index.html").write_bytes(html)
        foto, estado, _ = asyncio.run(_foto(tmp, en_vivo=False, reloj=cuando))
    _guardar(foto, cuando, f"precios guardados en la versión del {cuando:%d/%m %H:%M} ({commit[:7]})", estado)
    armar_bases()


def recalcular(guardado_txt, dia_txt):
    vieja_ruta = HIST / f"{guardado_txt}.json"
    vieja = json.loads(vieja_ruta.read_text(encoding="utf-8"))
    dia = dt.date.fromisoformat(dia_txt)
    rel = vieja_ruta.relative_to(RAIZ).as_posix()
    commit = subprocess.run(["git", "-C", str(RAIZ), "log", "-1", "--format=%H", "--diff-filter=AM", "--", rel],
                            check=True, capture_output=True, text=True).stdout.strip()
    if not commit:
        raise SystemExit(f"No encuentro en git el commit que guardó {rel}.")
    with tempfile.TemporaryDirectory() as tmp:
        html = subprocess.run(["git", "-C", str(RAIZ), "show", f"{commit}^:index.html"],
                              check=True, capture_output=True).stdout
        (pathlib.Path(tmp) / "index.html").write_bytes(html)
        reloj = dt.datetime.combine(dia, HORA_CIERRE, tzinfo=TZ)
        foto, _, _ = asyncio.run(_foto(tmp, en_vivo=False, reloj=reloj, con_foto=vieja))
    # Los mismos bonos que la foto original, con sus mismos precios
    foto["bonds"] = {k: v for k, v in foto["bonds"].items() if k in vieja["bonds"]}
    faltan = sorted(set(vieja["bonds"]) - set(foto["bonds"]))
    distintos = [k for k, v in foto["bonds"].items() if v["P"] != vieja["bonds"][k]["P"]]
    if faltan or distintos:
        raise SystemExit(f"La foto recalculada no coincide con la original (faltan {faltan}, precios distintos {distintos}).")
    foto["tcSpot"], foto["tamarHoy"] = vieja.get("tcSpot"), vieja.get("tamarHoy")
    capturado = vieja.get("capturado") or f"{vieja['fechaISO']}T{vieja.get('hora', '00:00')}"
    cuando = dt.datetime.fromisoformat(capturado[:16]).replace(tzinfo=TZ)
    fuente = vieja.get("fuente", "cierre automático")
    if guardado_txt != dia_txt:
        fuente += f" · guardada como {guardado_txt[8:]}/{guardado_txt[5:7]}, fecha corregida"
    foto["capturado"] = cuando.isoformat(timespec="minutes")
    _guardar(foto, cuando, fuente, vieja.get("estadoPrecios", ""), dia)
    if guardado_txt != dia_txt:
        vieja_ruta.unlink()
        print(f"Borrado {rel}.")
    armar_bases()


def reconstruir(dia_txt, precios_path):
    dia = dt.date.fromisoformat(dia_txt)
    ruta = HIST / f"{dia_txt}.json"
    if ruta.exists():
        raise SystemExit(f"Ya hay un cierre guardado para el {dia_txt}; para corregirlo, usá recalcular.")
    datos = json.loads(pathlib.Path(precios_path).read_text(encoding="utf-8"))
    precios = datos["bonds"]
    reloj = dt.datetime.combine(dia, HORA_CIERRE, tzinfo=TZ)
    commit = subprocess.run(["git", "-C", str(RAIZ), "rev-list", "-1", f"--before={reloj.isoformat()}", "HEAD",
                             "--", "index.html"], check=True, capture_output=True, text=True).stdout.strip()
    if not commit:
        raise SystemExit("No encuentro la versión de index.html de ese día.")
    with tempfile.TemporaryDirectory() as tmp:
        html = subprocess.run(["git", "-C", str(RAIZ), "show", f"{commit}:index.html"],
                              check=True, capture_output=True).stdout
        (pathlib.Path(tmp) / "index.html").write_bytes(html)
        con = {"bonds": {k: {"P": v} for k, v in precios.items()}, "tcSpot": datos.get("tcSpot")}
        foto, _, _ = asyncio.run(_foto(tmp, en_vivo=False, reloj=reloj, con_foto=con))
    sin = sorted(k for k in foto["bonds"] if k not in precios)
    foto["bonds"] = {k: v for k, v in foto["bonds"].items() if k in precios}
    distintos = [k for k, v in foto["bonds"].items() if abs(v["P"] - precios[k]) > 1e-9]
    if distintos:
        raise SystemExit(f"Los precios no quedaron cargados: {distintos}")
    # Break-evens: solo los pares con los dos bonos en la foto
    for clave in ("bei", "tbe"):
        foto[clave] = [r for r in foto.get(clave, []) if all(t in foto["bonds"] for t in r["lb"].split("/"))]
    if datos.get("tcSpot"):
        foto["tcSpot"] = datos["tcSpot"]
    print(f"Versión de index.html: {commit[:7]}. Sin precio (quedan afuera): {', '.join(sin) or 'ninguno'}.")
    _guardar(foto, dt.datetime.now(TZ), datos.get("fuente", "reconstruida"), "precios de cierre de otra fuente", dia)
    armar_bases()


if __name__ == "__main__":
    accion = sys.argv[1] if len(sys.argv) > 1 else "capturar"
    if accion == "capturar":
        capturar()
    elif accion == "desde-commit":
        desde_commit(sys.argv[2], sys.argv[3])
    elif accion == "recalcular":
        recalcular(sys.argv[2], sys.argv[3])
    elif accion == "reconstruir":
        reconstruir(sys.argv[2], sys.argv[3])
    elif accion == "bases":
        armar_bases()
    else:
        raise SystemExit(__doc__)

"""Bases automáticas de la solapa Evolución.

Abre index.html en un navegador sin pantalla, trae los precios en vivo (data912, DolarAPI, BCRA)
igual que cuando se aprieta "Precios en vivo", y guarda la foto del mercado que arma la propia
página (buildSnapshot). Cada foto queda en evolucion/historial/AAAA-MM-DD.json y las que la página
necesita para elegir sus bases van a evolucion/bases.json.

Uso:
  python scripts/evolucion.py capturar
      Foto del cierre de hoy. Si el mercado no operó (feriado), no guarda nada.
  python scripts/evolucion.py desde-commit <commit> <AAAA-MM-DDTHH:MM>
      Foto armada con los precios guardados en una versión vieja de index.html del repo
      (para completar días que la tarea no capturó). La hora es la del commit, en hora Argentina.
  python scripts/evolucion.py bases
      Solo vuelve a armar evolucion/bases.json con el historial.
"""
import asyncio
import datetime as dt
import functools
import http.server
import json
import pathlib
import subprocess
import sys
import tempfile
import threading
from zoneinfo import ZoneInfo

from playwright.async_api import async_playwright

RAIZ = pathlib.Path(__file__).resolve().parent.parent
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


async def _foto(carpeta, en_vivo=True, reloj=None):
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
        foto = await pag.evaluate("buildSnapshot()")
        extra = await pag.evaluate("({tc:(document.getElementById('tc-spot-status')||{}).textContent||''})")
        await nav.close()
    srv.shutdown()
    if errores:
        print("Avisos de la página:", *errores[:5], sep="\n  ")
    return foto, estado, extra


def _guardar(foto, cuando, fuente, estado):
    dia = cuando.date().isoformat()
    foto["fecha"] = cuando.strftime("%d/%m/%Y")
    foto["fechaISO"] = dia
    foto["hora"] = cuando.strftime("%H:%M")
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


def _sin_operaciones(foto):
    """True si los precios son idénticos a la última foto guardada (feriado o mercado cerrado)."""
    previas = [f for f in _historial() if f["fechaISO"] < dt.datetime.now(TZ).date().isoformat()]
    if not previas:
        return False
    ant = previas[-1]["bonds"]
    comunes = [k for k in foto["bonds"] if k in ant]
    if len(comunes) < 10:
        return False
    iguales = sum(1 for k in comunes if foto["bonds"][k]["P"] == ant[k]["P"])
    return iguales / len(comunes) >= 0.95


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


def capturar():
    ahora = dt.datetime.now(TZ)
    if ahora.weekday() >= 5:
        print("Fin de semana: no hay cierre que guardar.")
        return False
    foto, estado, extra = asyncio.run(_foto(RAIZ))
    print("Precios:", estado, "| TC:", extra.get("tc"))
    if _sin_operaciones(foto):
        print("Los precios son iguales a los del último cierre guardado: el mercado no operó hoy. No se guarda nada.")
        return False
    _guardar(foto, ahora, "cierre automático", estado)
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


if __name__ == "__main__":
    accion = sys.argv[1] if len(sys.argv) > 1 else "capturar"
    if accion == "capturar":
        capturar()
    elif accion == "desde-commit":
        desde_commit(sys.argv[2], sys.argv[3])
    elif accion == "bases":
        armar_bases()
    else:
        raise SystemExit(__doc__)

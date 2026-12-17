"""Control antes de aceptar un cambio en index.html.

Abre dos versiones de la página (la del directorio de trabajo y la de una referencia de git, por
defecto origin/main) con el mismo reloj y sin precios en vivo, recorre todas las solapas y compara:
  - errores de JavaScript (los nuevos hacen fallar el control),
  - la foto del modelo (buildSnapshot): tipo, precio y TNA de cada bono, break-evens de
    inflación y de TAMAR.

Uso:
  python scripts/verificar.py                 # compara contra origin/main
  python scripts/verificar.py --ref HEAD~1    # contra otra referencia
  python scripts/verificar.py --solo          # solo revisa la versión actual (errores por solapa)
  python scripts/verificar.py --capturas DIR  # además guarda una captura por solapa de cada versión

Termina con código 1 si la versión nueva tiene errores que la vieja no tenía.
"""
import argparse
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
TZ = ZoneInfo("America/Argentina/Buenos_Aires")
PERMITIDOS = ("127.0.0.1", "cdnjs.cloudflare.com")

# Con el reloj fijo (clock.set_fixed_time) el animador de Chart.js no avanza y a veces un gráfico queda
# congelado a mitad de la animación (puntos amontonados a la izquierda). Para que las capturas sean
# comparables, se apagan las animaciones de todos los gráficos desde acá, sin tocar la página: cuando
# Chart.js se carga, se lo envuelve para que cada gráfico nuevo nazca con animation:false (también los que
# traen su propia duración en las opciones).
SIN_ANIMACIONES = """(function(){
  var real;
  function envolver(C){
    if(typeof C!=='function'||C.__sinAnim) return C;
    try{ C.defaults.animation=false; }catch(e){}
    var S=class extends C{
      constructor(item,cfg){
        if(cfg&&typeof cfg==='object'){ cfg.options=cfg.options||{}; cfg.options.animation=false; }
        super(item,cfg);
      }
    };
    S.__sinAnim=true;
    return S;
  }
  Object.defineProperty(window,'Chart',{configurable:true,enumerable:true,
    get:function(){ return real; }, set:function(v){ real=envolver(v); }});
})();"""


def _servir(carpeta):
    class Silencioso(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Silencioso, directory=str(carpeta)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


async def _revisar(carpeta, reloj, capturas=None, etiqueta=""):
    srv = _servir(carpeta)
    async with async_playwright() as p:
        nav = await p.chromium.launch()
        ctx = await nav.new_context(timezone_id="America/Argentina/Buenos_Aires", locale="es-AR",
                                    viewport={"width": 1500, "height": 1000})
        await ctx.add_init_script("try{localStorage.setItem('af-autolive','0')}catch(e){}")
        await ctx.add_init_script(SIN_ANIMACIONES)

        async def filtro(route):
            if any(h in route.request.url for h in PERMITIDOS):
                await route.continue_()
            else:
                await route.abort()
        await ctx.route("**/*", filtro)
        pag = await ctx.new_page()
        await pag.clock.set_fixed_time(reloj)
        errores = {}
        actual = {"solapa": "carga"}
        pag.on("pageerror", lambda e: errores.setdefault(actual["solapa"], []).append(str(e).split("\n")[0]))
        await pag.goto(f"http://127.0.0.1:{srv.server_port}/index.html", wait_until="load", timeout=180000)
        await pag.wait_for_timeout(3000)
        solapas = await pag.evaluate("""() => { var v=[]; document.querySelectorAll('[onclick*="switchTab("]').forEach(function(e){
            var m=(e.getAttribute('onclick')||'').match(/switchTab\\('([^']+)'/); if(m&&v.indexOf(m[1])<0) v.push(m[1]); }); return v; }""")
        for s in solapas:
            actual["solapa"] = s
            try:
                await pag.evaluate(f"switchTab('{s}')")
            except Exception as e:
                errores.setdefault(s, []).append(str(e).split("\n")[0])
            await pag.wait_for_timeout(900)
            if capturas:
                await pag.screenshot(path=str(pathlib.Path(capturas) / f"{etiqueta}_{s}.png"))
        actual["solapa"] = "foto"
        foto = await pag.evaluate("buildSnapshot()")
        await nav.close()
    srv.shutdown()
    return {"solapas": solapas, "errores": errores, "foto": foto}


def _version_ref(ref, destino):
    html = subprocess.run(["git", "-C", str(RAIZ), "show", f"{ref}:index.html"], check=True, capture_output=True).stdout
    (pathlib.Path(destino) / "index.html").write_bytes(html)


def _resumen_errores(r):
    return {s: sorted(set(v)) for s, v in r["errores"].items()}


def _comparar(vieja, nueva):
    fv, fn = vieja["foto"], nueva["foto"]
    cambios = []
    bv, bn = fv.get("bonds", {}), fn.get("bonds", {})
    for k in sorted(set(bv) | set(bn)):
        a, b = bv.get(k), bn.get(k)
        if a is None or b is None:
            cambios.append(f"{k}: {'aparece' if a is None else 'desaparece'}")
            continue
        if a.get("type") != b.get("type"):
            cambios.append(f"{k}: tipo {a.get('type')} → {b.get('type')}")
        for campo in ("P", "tna", "d"):
            x, y = a.get(campo), b.get(campo)
            if isinstance(x, (int, float)) and isinstance(y, (int, float)):
                if abs(x - y) > 1e-6:
                    cambios.append(f"{k}: {campo} {x:.4f} → {y:.4f}")
            elif x != y:
                cambios.append(f"{k}: {campo} {x} → {y}")
    for clave in ("bei", "tbe"):
        def idx(lst):
            return {json.dumps({kk: vv for kk, vv in e.items() if not isinstance(vv, float)}, sort_keys=True): e for e in lst or []}
        iv, inn = idx(fv.get(clave)), idx(fn.get(clave))
        for k in sorted(set(iv) | set(inn)):
            a, b = iv.get(k), inn.get(k)
            if a is None or b is None:
                cambios.append(f"{clave} {k}: {'aparece' if a is None else 'desaparece'}")
                continue
            for kk in a:
                if isinstance(a[kk], float) and isinstance(b.get(kk), float) and abs(a[kk] - b[kk]) > 1e-6:
                    cambios.append(f"{clave} {k} {kk}: {a[kk]:.4f} → {b[kk]:.4f}")
    return cambios


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", default="origin/main")
    ap.add_argument("--solo", action="store_true")
    ap.add_argument("--capturas")
    a = ap.parse_args()
    reloj = dt.datetime.now(TZ).replace(hour=12, minute=0, second=0, microsecond=0)
    if a.capturas:
        pathlib.Path(a.capturas).mkdir(parents=True, exist_ok=True)
    nueva = asyncio.run(_revisar(RAIZ, reloj, a.capturas, "nueva"))
    print(f"Solapas revisadas: {len(nueva['solapas'])}")
    en = _resumen_errores(nueva)
    if a.solo:
        print("Errores:", json.dumps(en, ensure_ascii=False, indent=1) if en else "ninguno")
        sys.exit(1 if en else 0)
    with tempfile.TemporaryDirectory() as tmp:
        _version_ref(a.ref, tmp)
        vieja = asyncio.run(_revisar(tmp, reloj, a.capturas, "vieja"))
    ev = _resumen_errores(vieja)
    nuevos = {s: [e for e in v if e not in ev.get(s, [])] for s, v in en.items()}
    nuevos = {s: v for s, v in nuevos.items() if v}
    resueltos = {s: [e for e in v if e not in en.get(s, [])] for s, v in ev.items()}
    resueltos = {s: v for s, v in resueltos.items() if v}
    cambios = _comparar(vieja, nueva)
    print("Errores nuevos:", json.dumps(nuevos, ensure_ascii=False, indent=1) if nuevos else "ninguno")
    if resueltos:
        print("Errores que ya no aparecen:", json.dumps(resueltos, ensure_ascii=False, indent=1))
    print(f"Cambios en la foto del modelo ({len(cambios)}):")
    for c in cambios[:200]:
        print("  " + c)
    sys.exit(1 if nuevos else 0)


if __name__ == "__main__":
    main()

# Argenfunds-Total-Return-Break-Evens

## Bases automáticas de la solapa Evolución

Cada día hábil a las 17:35 (hora Argentina) la tarea de GitHub **Bases de Evolución**
(`.github/workflows/bases-evolucion.yml`) abre `index.html` en un navegador sin pantalla, trae los
precios en vivo y guarda la foto del cierre que arma la propia página:

- `evolucion/historial/AAAA-MM-DD.json`: una foto por día.
- `evolucion/bases.json`: las fotos que la página necesita. Al abrirse, la página lo lee de GitHub y elige
  - **Diaria**: el último cierre anterior a hoy,
  - **Semanal**: el último cierre de la semana pasada,
  - **Mensual**: el último cierre del mes pasado,
  - **Anual**: el último cierre del año pasado.

Si el mercado no operó (feriado), los precios quedan iguales al cierre anterior y no se guarda nada.
Si la página no puede leer `bases.json`, usa las bases guardadas dentro del HTML.

Las bases viven fuera de `index.html`, así que subir una versión nueva del HTML no las pisa.

Comandos (`pip install playwright && python -m playwright install chromium`):

```
python scripts/evolucion.py capturar                          # foto del cierre de hoy
python scripts/evolucion.py desde-commit <commit> <AAAA-MM-DDTHH:MM>   # foto con los precios de una versión vieja del HTML
python scripts/evolucion.py bases                             # rearmar bases.json
```

Para correrla a mano: pestaña *Actions* → *Bases de Evolución* → *Run workflow* (conviene después de las 17).

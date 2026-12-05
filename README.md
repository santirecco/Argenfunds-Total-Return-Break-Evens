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

## Guardar cambios desde la página

Abrí el sitio con `?editar` al final de la dirección: aparece el botón **↑ GitHub** al lado de «↓ HTML».
La primera vez pide un token de GitHub con permiso de escritura en este repo (se guarda solo en ese
navegador; desde ahí el botón aparece siempre en él). Guarda en `index.html` de `main` lo mismo que
descargaría «↓ HTML», y Netlify publica solo. Si el archivo cambió en GitHub desde que abriste la página
(por ejemplo, por la actualización diaria de bonos), avisa antes: lo mejor es recargar y rehacer el cambio.

## Rutinas con Claude

- **Mejora diaria** (7:03): toma la primera pendiente de `MEJORAS.md`, la hace en una rama `mejora/...` y la propone como pull request.
- **Mantenimiento de bonos** (días hábiles, 7:53): saca los vencidos, agrega lo emitido en licitaciones y revisa que los bonos con pago ya conocido estén en tasa fija. Si no hay nada para hacer, no cambia nada.

Antes de proponer un cambio, las dos corren `python scripts/verificar.py`, que abre la versión nueva y la de `main`,
recorre todas las solapas y compara errores y números del modelo.

**Importante:** antes de editar el HTML en tu compu, bajá el `index.html` de `main`, así no se pisan los cambios aceptados.

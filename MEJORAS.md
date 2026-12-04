# Mejoras del modelo

Lista que usa la mejora diaria. Cada día se toma **la primera pendiente** (de arriba hacia abajo), se
hace, se controla con `scripts/verificar.py` y, si pasa, se publica directo en main (el sitio se
actualiza solo). Para cambiar el orden, mové los ítems; para descartar uno, borralo o pasalo a
"Descartadas". Se puede agregar cualquier idea al final de "Pendientes". Si una mejora no conviene,
se deshace revirtiendo su commit.

Reglas para cada mejora:
- Una sola cosa por día, chica y completa.
- No cambiar números del modelo salvo que la mejora sea justamente eso; `scripts/verificar.py` lo controla
  y el commit explica cada cambio que aparezca.
- Sin errores nuevos en ninguna solapa.

## Pendientes

1. **El botón "Guardar en GitHub" apunta a un repo que no existe.** `GH_CONFIG` dice repo `argenfunds`,
   archivo `argenfunds_v3.html`; el sitio vive en `Argenfunds-Total-Return-Break-Evens/index.html`.
   Corregirlo y probarlo: con eso se deja de subir el HTML a mano.
2. **Exportar HTML arrastra restos del visor de Claude.** Cada exportación desde el visor agrega otro par
   `<style>/<script data-omelette-injected>` (ya hay 3 copias). Que `exportHTML` y `buildUpdatedHTML`
   los quiten.
3. **Evolución: tabla de mayores movimientos.** En cada solapa (Diaria, Semanal…), arriba de los
   gráficos, los 5 bonos que más subieron y bajaron de tasa, con precio y variación.
4. **Evolución: base a una fecha elegida.** Además de las cuatro fijas, un selector de fecha que lea
   `evolucion/historial/AAAA-MM-DD.json` desde GitHub (por ejemplo, "desde la última licitación").
5. **Aviso de precio viejo.** Marcar en la tabla principal los bonos cuyo precio de data912 no tuvo
   operaciones hoy (volumen 0 o sin cambio desde ayer), para no leer tasas de precios del día anterior.
6. **Carga más liviana.** Plotly 3D (1,7 MB de los 4,2 MB del archivo) solo se usa en Matriz 3D.
   Cargarlo desde la CDN al abrir esa solapa y dejar el embebido como respaldo si no hay conexión.
7. **Resumen de cambios de la licitación.** En la solapa Licitaciones, marcar qué instrumentos son
   nuevos desde la licitación anterior y cuáles se reabrieron.
8. **Evolución en celular.** Revisar la solapa en pantallas angostas (selector de bases, gráficos de
   a uno por fila, etiquetas que no se pisen).
9. **TAMAR real con pares ya fijos.** En Break-Evens → Tasa de Interés Real TAMAR, el par corto
   TTD26/TZXD6 tiene las dos patas con pago ya conocido (las dos se tratan como tasa fija), así que la
   «TAMAR real» que muestra no despeja nada y es la que ancla el tramo corto. Omitir de `TR_PAIRS` los
   pares con `tamarFijo` o `cerFijo`, igual que se hizo con los break-even TAMAR.

## Hechas

- **2026-12-04 · Pares de break-even con bonos vencidos.** Nueva `parVencido`: los pares con
  alguna pata vencida (por las fechas del par o el vto del bono) se omiten solos en BEI, TAMAR,
  devaluación, TAMAR real y TCR. Además se limpiaron los pares y bonos ya vencidos.
- **2026-12-03 · Evolución: detalle ordenado por vencimiento.** TZXD6 y TTD26 (pago ya conocido, van
  como tasa fija) aparecían al final y en gris, como vencidos. Ahora cada tabla se ordena por vencimiento
  y los cortos se ven normales; el aviso queda en el tooltip.
- **2026-12-03 · Predictor IPC: diseño de «Rubro por rubro».** Se recuperaron las mejoras estéticas que
  habían quedado en una versión exportada aparte: cuenta explícita historia → relevado → efecto →
  pronóstico, fila de nivel general, recorrido en escala común, tabla más compacta y modo claro más legible.
- **2026-12-03 · TAMAR con pago ya conocido → tasa fija.** Nueva `reclasificarTAMARconocidos` (misma
  lógica que la de CER): si toda la ventana de promedio de la TAMAR ya está publicada, el bono pasa a la
  curva de tasa fija con su pago final, sale de los break-even TAMAR y sus datos en las bases de
  Evolución se pasan a TNA de tasa fija. Hoy aplica a TTD26. Duales con CER o tipo de cambio quedan afuera.

## Descartadas

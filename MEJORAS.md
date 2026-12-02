# Mejoras del modelo

Lista que usa la mejora diaria. Cada día se toma **la primera pendiente** (de arriba hacia abajo), se
hace en una rama `mejora/AAAA-MM-DD-<tema>` y se propone como pull request. Para cambiar el orden,
mové los ítems; para descartar uno, borralo o pasalo a "Descartadas". Se puede agregar cualquier idea
al final de "Pendientes".

Reglas para cada mejora:
- Una sola cosa por día, chica y completa.
- No cambiar números del modelo salvo que la mejora sea justamente eso; `scripts/verificar.py` lo controla
  y el pull request explica cada cambio que aparezca.
- Sin errores nuevos en ninguna solapa.

## Pendientes

1. **Duales y bonos TAMAR con pago ya conocido → tasa fija.** El TAMAR que define el pago se promedia
   hasta 10 días hábiles antes del vencimiento; pasado ese día el pago es un número fijo y el bono se
   comporta como una LECAP. Hoy el modelo ya hace esto con los CER (`reclasificarCERconocidos`) pero no
   con los TAMAR: TTD26 (vence 15/12/2026, ventana cerrada desde fines de noviembre) sigue en la curva
   TAMAR. Armar `reclasificarTAMARconocidos` con la misma lógica: si todos los días hábiles de la ventana
   tienen TAMAR publicado en `TAMAR_HIST`, `vtMat = getVpvTamar(b)`, `type = 'TF'`, convertir sus
   snapshots de Evolución como `_cerFijoSnaps` y sacarlo de los pares de break-even TAMAR. Si el dato
   deja de estar, vuelve a TAMAR. Incluir duales TAMAR/DL (`tcIni`) solo si el tipo de cambio también es
   conocido; si no, dejarlos afuera.
2. **Pares de break-even con bonos vencidos.** `BEI_PAIRS` todavía tiene S30O6/TZXO6, S13N6/TX26 y
   S30N6/X30N6, ya vencidos. Hacer que los pares con alguna pata vencida se omitan solos (además de
   limpiarlos), para que no haya que acordarse a mano.
3. **El botón "Guardar en GitHub" apunta a un repo que no existe.** `GH_CONFIG` dice repo `argenfunds`,
   archivo `argenfunds_v3.html`; el sitio vive en `Argenfunds-Total-Return-Break-Evens/index.html`.
   Corregirlo y probarlo: con eso se deja de subir el HTML a mano.
4. **Exportar HTML arrastra restos del visor de Claude.** Cada exportación desde el visor agrega otro par
   `<style>/<script data-omelette-injected>` (ya hay 3 copias). Que `exportHTML` y `buildUpdatedHTML`
   los quiten.
5. **Evolución: tabla de mayores movimientos.** En cada solapa (Diaria, Semanal…), arriba de los
   gráficos, los 5 bonos que más subieron y bajaron de tasa, con precio y variación.
6. **Evolución: base a una fecha elegida.** Además de las cuatro fijas, un selector de fecha que lea
   `evolucion/historial/AAAA-MM-DD.json` desde GitHub (por ejemplo, "desde la última licitación").
7. **Aviso de precio viejo.** Marcar en la tabla principal los bonos cuyo precio de data912 no tuvo
   operaciones hoy (volumen 0 o sin cambio desde ayer), para no leer tasas de precios del día anterior.
8. **Carga más liviana.** Plotly 3D (1,7 MB de los 4,2 MB del archivo) solo se usa en Matriz 3D.
   Cargarlo desde la CDN al abrir esa solapa y dejar el embebido como respaldo si no hay conexión.
9. **Resumen de cambios de la licitación.** En la solapa Licitaciones, marcar qué instrumentos son
   nuevos desde la licitación anterior y cuáles se reabrieron.
10. **Evolución en celular.** Revisar la solapa en pantallas angostas (selector de bases, gráficos de
    a uno por fila, etiquetas que no se pisen).

## Hechas

## Descartadas

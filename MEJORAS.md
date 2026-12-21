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

1. **Tasas Forward: título del gráfico que coincide con la familia elegida.** Al abrir la solapa está marcado «TF»
   y el gráfico muestra la escalera de tasa fija, pero el título dice «Forward CER · tasa real implícita por tramo»
   (y en color CER): es el texto que quedó guardado en el HTML. `_fwdType` arranca en 'tf' pero `setFwdType` no se
   llama al cargar, así que el título solo se corrige al tocar un botón. Que el título (y su color) salga de
   `_fwdType` desde el primer render. No cambia ningún número.
2. **Matriz 3D en celular: la página se corre de costado.** En un celular de 390 px la escena 3D de Plotly
   (`#scene`) mide 1.712 px y la página entera se puede deslizar a lo ancho (4 veces la pantalla). Ajustar el
   gráfico al ancho de su caja (y al girar o cambiar el tamaño de la ventana), sin tocar la vista en pantalla
   ancha. No cambia ningún número.
3. **Principal en celular sin deslizamiento lateral.** En 390 px la página mide 472 de ancho: se salen la fila de
   familias («Todas · Tasa fija · CER · TAMAR · Dólar linked», `.pp-seg`) y unos rótulos `.prk-s`. Que la fila
   de familias se deslice dentro de su caja (como la fila de bases de Evolución) o pase a dos renglones, y que
   lo demás entre en la pantalla. Las tablas ya se deslizan dentro de su caja y quedan como están. No cambia
   ningún número.
4. **Curva Única en celular: subtítulo que se sale.** En 390 px el texto `#uni-sub` («proyectando inflación REM ·
   TAMAR prom … · devaluación REM») se sale 18 px y corre la página. Que haga salto de línea. (Arbitrajes se pasa
   1 px: revisarlo de paso.) No cambia ningún número.
5. **Editor de precios ordenado por vencimiento.** En Variables → Editor de precios, los CER que pasan solos a tasa
   fija (hoy X29E7, vto 29/01/27) aparecen al final de la columna «Tasa fija», después del S31G7 (vto 31/08/27),
   porque se listan en el orden de `BONDS`. Ordenar cada columna por vencimiento, como en Principal. De paso, el
   ejemplo de «Pegar desde Excel» usa S13N6 y TX26, que ya vencieron: armarlo con dos bonos vigentes de `BONDS`.
   No cambia ningún número.

## En espera (decisión de Santi)

La tarea diaria no toma estos ítems. Cuando Santi decida, se pasan a «Pendientes» o a «Descartadas».

- **Sitio sin la copia embebida de Plotly.** Desde el 10/12 la copia de 1,7 MB ya no se ejecuta al abrir la
  página, pero se sigue descargando en cada visita (el sitio se sirve sin caché). Sacarla del index.html publicado
  y dejarla solo en el archivo de «↓ HTML» haría la descarga un 40 % más liviana; a cambio, Matriz 3D en el sitio
  dependería de la CDN (sin conexión no hay gráfico).
  *21/12: Santi dijo que por ahora quede como está.*

## Hechas

- **2026-12-18 · Evolución: ejes y tickers que se leen, y película con foco en una curva.** En todos los gráficos de
  Evolución (curvas, break-evens, película y la barra de «¿Cuánto se movió cada curva?») los números de los ejes,
  sus títulos y los tickers pasan a un tono mucho más contrastado en modo oscuro y claro, un punto más grandes y en
  negrita. En la película se puede enfocar una curva («Curva: Las cuatro / Tasa Fija / CER / TAMAR / Dollar-Linked»
  o «⤢ Enfocar» en cada gráfico): se ve sola, más grande, y con la fecha del cuadro escrita adentro del gráfico
  (los tickers la esquivan). El resto de las solapas no cambia. No cambia ningún número.
- **2026-12-18 · Evolución: «▶ Película» de las curvas, cierre por cierre** (pedido de Santi). Nueva vista al lado de
  «Otra fecha»: baja todos los cierres de `evolucion/historial` y los pasa uno por uno (0,5 s, 1 s o 2 s por cuadro)
  en los cuatro gráficos de curvas, con ejes fijos para toda la película, la curva del primer cuadro punteada y el
  rastro tenue de los días anteriores. Puntos verdes o rojos según cuánto se movió la TNA desde el primer cuadro,
  cada uno con su ticker todo el tiempo (el cambio de tasa, en el tooltip; el último cuadro no agrega nada). Barra
  para arrastrar, cuadro anterior/siguiente, fechas clicables, velocidad 0,25/0,5/1/2 s, «Desde» y escala
  igual/propia. Si ya se trajeron precios en vivo, el último cuadro es «Hoy». No cambia ningún número.
- **2026-12-18 · Bases de Evolución con la fecha del cierre real.** GitHub largaba la tarea de las 17:35 con horas
  de atraso y la foto quedaba con la fecha de la corrida (se perdieron los cierres del 11/12, 14/12 y 15/12, y
  otros quedaron corridos un día). Ahora la foto va al día del cierre al que pertenecen los precios, la página la
  arma con el reloj de ese cierre, con la rueda abierta no se guarda y hay cuatro horarios por cierre. Se
  corrigieron los guardados: «10/12» → 09/12, «11/12» → 10/12, y se sacaron el «08/12» (feriado) y el «15/12»
  (precios de mitad de rueda). Nueva acción `recalcular` en scripts/evolucion.py para estos casos.
- **2026-12-18 · Cierres faltantes de Evolución, reconstruidos y revisados.** Con la nueva acción `reconstruir`
  se armaron el 27/11, 11/12, 14/12 y 15/12 (no se habían guardado) y se rehizo el 30/11 (eran precios de mitad de
  rueda), con los precios de cierre de la serie diaria de Fonditos y el A3500 del BCRA. Antes se fechó cada día de
  Fonditos contra el histórico de data912 (bonos en dólares, fechado por día de operación): Fonditos fecha bien hasta
  el 03/12; su 01/12 repite el 30/11; su 04/12, 07/12 y 09/12 traen el 07/12 (feriado con algo de operación), y
  desde el 10/12 cada día trae el cierre hábil anterior. Por eso el 01/12 y el 04/12 quedan con lo que guardamos ese
  día (no hay otra fuente para chequearlos), y la foto del 08/12 de madrugada (que era la del 07/12) se descarta. La
  captura automática ya no guarda nada si entre el cierre y la corrida hubo un feriado de semana.
- **2026-12-18 · Principal: afuera el «Resumen de hoy» viejo.** Se borró la primera `_ppSummaryHTML` (la lista
  de subas/caídas con clases `.pps-*`), que estaba tapada por la versión en tarjetas (`.pps2-*`) del final del
  archivo, y todo el CSS `.pps`/`.pps-*` que solo usaba ella (106 líneas menos). Así un arreglo al resumen ya no
  puede caer en la versión muerta. La página se ve igual (capturas idénticas) y no cambia ningún número.
- **2026-12-17 · Capturas de `verificar.py` con los gráficos completos.** El script de control ahora apaga las
  animaciones de Chart.js antes de cargar la página (envuelve `Chart` para que cada gráfico nazca con
  `animation:false`, también los que traen su propia duración), sin tocar index.html. Con el reloj fijo, sin esto
  16 de los 25 gráficos quedaban con la animación trabada; ahora ninguno, y las capturas de las dos versiones
  salen iguales (solo difieren 2 a 4 px del borde de la barra de desplazamiento en Evolución e IPC). No cambia la
  página ni ningún número.
- **2026-12-16 · Evolución en celular: detalle por bono con las TNA a la vista.** En «Precios y tasas, bono por
  bono», en pantallas de hasta 560 px se ocultan Días, P. base y P. hoy, y la barrita del Δ precio (queda el
  número); la tabla ya no hereda el ancho mínimo general de 520 px. Así TNA base, TNA hoy y Δ TNA entran sin
  deslizar en un celular de 360 px o más (solo el Volumen queda a la derecha). Hubo que sacar también P. hoy
  porque con días y precio base solos el Δ TNA seguía cortado. En pantalla ancha no cambia nada. No cambia
  ningún número.
- **2026-12-15 · Resumen de hoy sin precios viejos.** En Principal, los bonos «sin op.» (data912 los informa pero
  hoy no tuvieron volumen, así que su variación es de una rueda anterior) ya no cuentan en el Resumen de hoy
  (suben/bajan, variación media, mayor suba/baja y promedio por familia) ni en el ranking de variación del día; los
  dos avisan cuántos quedaron afuera. Antes de la apertura, si ningún bono operó, el resumen lo dice en vez de
  mostrar las variaciones de ayer. La columna «Ops.» (y el total de operaciones) solo muestra operaciones si hubo
  volumen hoy. No cambia ningún número del modelo.
- **2026-12-14 · Evolución: curvas comparables entre familias** (pedido de Santi). En Curvas, botón «Plazo:
  Todos / Antes de las elecciones (nov-27)» (mismo corte que el Simulador; con el filtro los cuatro gráficos
  comparten el eje X). Nuevo resumen «¿Cuánto se movió cada curva?»: una fila por familia en la misma escala
  en pb (barra = mediana, puntos = cada bono). Escala «Igual en pesos» por defecto: TF, CER y TAMAR con el
  mismo alto, así 100 pb se ven igual en las tres (DL, en USD, con escala propia). La flecha base → hoy de
  cada bono queda oculta, con botón «Recorrido» para verla. Se sacó la sección «Los bonos que más se
  movieron». No cambia ningún número.
- **2026-12-14 · Página con `<!DOCTYPE html>`.** index.html y lo que exportan «↓ HTML» / «↑ GitHub» empiezan
  con el doctype, así que el navegador ya no usa el «modo compatibilidad». Para que no se moviera nada se
  ajustaron los pocos lugares que dependían de ese modo (alineación de la barra de variación en Principal, la
  casilla de Arbitrajes, las etiquetas de Licitaciones, la barra de subas/bajas de Evolución, textos chicos de
  Variables y el «CER»/«TAM» de las tablas de duales). Comparado elemento por elemento en todas las solapas,
  sub-solapas y licitaciones, en pantalla ancha y en celular: misma altura y posición; solo quedan diferencias
  de menos de 1 px (la etiqueta «TOP» de Arbitrajes en celular) y los «…» del estado TAMAR BCRA recortado en
  Variables, que ahora salen del mismo tamaño que el texto.
  No cambia ningún número.
- **2026-12-13 · TAMAR real sin pares ya fijos.** En Break-Evens → Tasa de Interés Real TAMAR se omiten los pares
  con alguna pata de pago ya conocido (TAMAR con `tamarFijo` o CER con `cerFijo`), igual que en los break-even
  TAMAR. Sale el TTD26/TZXD6, que mostraba una «TAMAR real» de +43 % y anclaba el tramo corto: ahora el par corto
  es TMF27/TZXM7 (−1,22 %) y el máximo de la curva pasa a TXMJ8 (+1,61 %). No cambia la foto del modelo (bonos,
  break-even de inflación y de TAMAR).
- **2026-12-12 · Evolución en celular: gráficos.** Los cuatro gráficos de curvas ya iban de a uno por fila; en
  celular ahora son más altos (casi cuadrados, entre 320 y 440 px) para que puntos y etiquetas tengan lugar. En un
  gráfico angosto (menos de 420 px de área) se rotulan siempre los 4 mayores movimientos (6 en pantalla ancha) y
  el resto solo si no pisa otra etiqueta ni tapa dos o más puntos. En pantalla ancha no cambia nada. No cambia
  ningún número.
- **2026-12-11 · Licitaciones: resumen del menú.** Debajo del encabezado de cada licitación, una franja con la
  cantidad de instrumentos, los nuevos (verde) y las reaperturas (ámbar), y una línea que compara con el llamado
  anterior cargado en la página (qué se repite y qué deja de ofrecerse). Se arma sola con las etiquetas de las
  tarjetas, así que las próximas licitaciones no necesitan nada extra. El PDF de la licitación no cambia. No cambia
  ningún número.
- **2026-12-10 · Carga más liviana: Plotly a pedido.** El motor de Matriz 3D (Plotly gl3d 3.7.0, 1,7 MB) ya no se
  ejecuta al abrir la página: se carga la primera vez que se abre esa solapa, desde la CDN (cdnjs, con control de
  integridad) y, si la CDN falla, no hay conexión o tarda más de 8 s, desde la copia embebida, que quedó como
  respaldo inactivo (`#plotly-respaldo`). Mientras carga, la solapa dice «Cargando el motor 3D…». La página
  termina de cargar ~150 ms antes (~12 %). «↓ HTML» sigue llevando el respaldo y no copia los scripts agregados.
  No cambia ningún número.
- **2026-12-09 · Aviso de precio viejo.** En Principal, los bonos que hoy no tuvieron volumen en data912 muestran
  el último en gris con la marca «sin op.» (con explicación al pasar el mouse) y cada familia cuenta cuántos
  «sin operar hoy»; nota al pie. Se mide con el volumen del día (no con `q_op`, que antes de la apertura trae la
  rueda anterior). No cambia ningún número.
- **2026-12-08 · Evolución: base a una fecha elegida.** Quinto botón «Otra fecha» con un selector que lista
  los cierres guardados en `evolucion/historial` (API de GitHub; si no responde, los de `bases.json`) y compara
  contra el del día elegido, con el mismo arreglo que las bases automáticas (pago ya conocido → tasa fija).
  En celular, la fila de bases se desliza dentro de su caja y ya no corre la página. No cambia ningún número.
- **2026-12-07 · Evolución: mayores movimientos.** Arriba de los gráficos, en cada base (Diaria, Semanal…),
  dos tablas con los 5 bonos cuya TNA más bajó y más subió (todas las familias juntas, misma cuenta que el
  detalle por bono), con precio, variación de precio, TNA y cambio en pb. Respeta «Menos de 30 días: Ocultar»
  e ignora movimientos de menos de 2 pb. En celular quedan Bono, Δ precio, TNA y Δ TNA, sin scroll. No cambia
  ningún número.
- **2026-12-06 · Exportar HTML sin restos del visor de Claude.** `buildExportHTML` (la usan «↓ HTML» y
  «↑ GitHub») ahora quita los `<style>/<script data-omelette-injected>` que agrega el visor, y se borraron
  las 3 copias que ya había en index.html (26 KB menos). No cambia nada visible ni ningún número.
- **2026-12-05 · Botón «↑ GitHub» para guardar sin subir el HTML a mano.** Ahora apunta a
  `Argenfunds-Total-Return-Break-Evens/index.html` y guarda exactamente lo mismo que «↓ HTML» (las dos
  usan `buildExportHTML`). Solo lo ve quien edita: abrir la página con `?editar` (o tener el token
  guardado en ese navegador). Antes de guardar avisa si el index.html de GitHub cambió desde que se abrió
  la página, para no pisar la actualización diaria. Probado con una API de GitHub simulada.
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

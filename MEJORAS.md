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

## Datos de Macro que se actualizan todos los días

Antes de elegir la mejora, la tarea diaria actualiza los datos de Tesoro Nacional y Banco Central que la página no lee
en vivo (sale del pedido de Santi del 22/12/2026 de ir puliendo lo que quedó pendiente; si dice que no, borrar esta
sección). Va en el **mismo push único** de la corrida:

1. `pip install --break-system-packages openpyxl xlrd`
2. `python3 scripts/tesoro.py` (vencimientos y resultado fiscal), `python3 scripts/bancocentral.py` (balance cambiario,
   sectores y deuda con organismos) y `python3 scripts/indec.py` (EMAE y PBI trimestral del INDEC para la ecuación
   cuantitativa de Agregados; pedido de Santi del 28/12/2026). Cada uno controla sus datos y solo escribe su bloque de
   index.html.
3. Si un script termina con error, descartar lo que haya cambiado ese script, seguir con el resto y contarlo en el resumen.
4. Si index.html cambió: `scripts/verificar.py` y commit local aparte, «Datos de Macro al <fecha>».
5. Los repos del BCRA con bancos se cargan a mano (`BC_REPO` en index.html). Si el BCRA anunció uno nuevo, o una
   cancelación, en https://www.bcra.gob.ar/noticias/, actualizar la lista con la fecha y el total vigente.

## Pendientes

1. **Licitaciones anteriores: precios con coma.** La del 11/12 ya los muestra con coma decimal (como Principal); las
   ocho anteriores (26/11 hacia atrás) tienen su propio código (lic2…lic8) y siguen con punto en precio de corte, VtMat,
   valor técnico, «vs precio modelo» y TC A3500. Usar `fpAR` igual que en la del 11/12. No cambia ningún número.
2. **Predictor IPC en celular: el detalle de cada rubro se corta.** Al tocar un rubro en «Rubro por rubro», la tabla
   de datos del mes (Qué se mide, Fuente, Qué dice el dato, Estimación, Efecto, Regiones) es mucho más ancha que la
   pantalla de 390 px y queda cortada después de «Fuente», sin forma de ver el efecto de cada dato. En el celular, una
   tarjetita por dato (nombre arriba; fuente, estimación y efecto abajo) o la tabla dentro de un recuadro con scroll
   horizontal. No cambia ningún número.
3. **Curva Única en el celular: cerrar el dato al tocar otro lado de la página.** Hoy el cartel del toque solo se cierra
   al mover la página o tocar dentro del gráfico; al tocar fuera (o en los ejes) queda abierto y, si el gráfico se
   redibuja, puede volver a aparecer con el dato viejo. Hacer como en Curvas (`cvCerrarTip`): limpiar el dato activo del
   gráfico (y `_uniTap`) al tocar fuera del área de datos. No cambia ningún número.

## En espera (decisión de Santi)

La tarea diaria no toma estos ítems. Cuando Santi decida, se pasan a «Pendientes» o a «Descartadas».

- **Sitio sin la copia embebida de Plotly.** Desde el 10/12 la copia de 1,7 MB ya no se ejecuta al abrir la
  página, pero se sigue descargando en cada visita (el sitio se sirve sin caché). Sacarla del index.html publicado
  y dejarla solo en el archivo de «↓ HTML» haría la descarga un 40 % más liviana; a cambio, Matriz 3D en el sitio
  dependería de la CDN (sin conexión no hay gráfico).
  *21/12: Santi dijo que por ahora quede como está.*

- **FCI y M4 congelados al 21/10/2026.** El bloque `FCI_FONDITOS` se carga a mano con la serie de patrimonio de
  fonditos (`serie_aum`), que no está en el conector que usa la tarea diaria. Hace falta esa herramienta (o otra
  fuente de patrimonio de FCI) para que se actualice sola. M4 ya no entra en la ecuación cuantitativa.

- **Plazo fijo contra LECAP.** Comparar la tasa de plazo fijo por banco (API del BCRA) con las letras cortas. Idea del
  22/12, Santi no la pidió todavía.

## Hechas

- **2027-01-02 · Curvas en el celular: el dato del toque ya no se borra solo.** En pantallas táctiles los cuatro gráficos
  de Curvas dejan de escuchar el «mouseout» que manda el navegador al terminar el toque (antes el cartel se cerraba en el
  acto): el dato queda a la vista hasta tocar un espacio vacío del gráfico, sus ejes u otro lado de la página, o mover la
  página (nueva `cvCerrarTip`, que también limpia el punto resaltado). En la compu sigue igual. No cambia ningún número.
- **2027-01-01 · Predictor IPC en celular: «Rubro por rubro» con los números en otra línea.** Debajo de 600 px cada rubro muestra
  nombre y peso arriba (completos, sin «Restaurant…») con la flechita a la derecha; historia, relevado, efecto y
  pronóstico en una segunda línea, con sus títulos numerados arriba de la lista (antes no había encabezado en el
  celular), y lo medido del mes abajo. Lo mismo en la fila de Nivel general. Solo CSS; no cambia ningún número.
- **2026-12-31 · Estado de precios guardado: «Precios guardados · DD/MM» hasta traer los de data912.** Arriba de cada
  solapa y en el Editor de precios ya no queda el «✓ 46/46 · 05:10 p. m.» de la última exportación: al abrir dice
  «Precios guardados · 01/12» (gris, con la fecha completa al pasar el mouse) y pasa al «✓ …» cuando llegan los precios
  en vivo. Nueva variable `PX_FECHA` (como `TC_SPOT_FECHA`): pasa al día de hoy al traer precios de data912 o pegarlos,
  y se guarda al exportar. No cambia ningún número.
- **2026-12-30 · Precios con coma decimal en Curvas, Carry Trade, Variables y la licitación vigente.** Nueva función
  `fpAR` (como Principal: 100,685; arriba de 9.999 sin decimales). La usan la tabla y el cartel de desvíos de Curvas, las
  columnas de precio y precio en USD de Carry Trade, las tablas de Variables (precio, VtMat, valor proyectado, CER de
  origen y de pago, duración y CER de hoy) y las tarjetas y el resultado de la licitación del 11/12. Los casilleros
  editables siguen con punto. Las licitaciones anteriores quedan como pendiente aparte. No cambia ningún número.
- **2026-12-29 · «Qué explica el crecimiento real del dinero» en mensual** (pedido de Santi). El gráfico arranca
  comparando cada mes contra el anterior (desestacionalizado), así la remonetización de 2024 se ve con barras violetas
  para arriba; con «Interanual» vuelve a la comparación contra el mismo período del año anterior. Tocar una barra
  mensual pasa la ecuación de arriba a «Mensual s.e.» en ese mes. No cambia ningún número.
- **2026-12-29 · Agregados: gráfico «Demanda de dinero»** (pedido de Santi). Debajo de «Qué explica el crecimiento real
  del dinero» (que queda igual), el agregado elegido desestacionalizado en % del PBI de los últimos 12 meses a precios de
  cada mes, con el cambio de cada año arriba (2023 −32 %, 2024 +20 %, 2025 +3 %), barras del cambio de cada mes y una
  lectura con el piso y el máximo. Vista de 4 años o todo; se descarga como imagen. No cambia ningún número.
- **2026-12-29 · Un solo nombre para dólar linked.** Convivían «Dollar-Linked», «Dólar-Linked», «Dólar Linked»,
  «Dólar-linked» y «dollar-linked»; ahora todo lo que se ve (solapas, leyendas, títulos de gráficos, Licitaciones,
  Evolución y el PDF) dice «Dólar linked» («dólar linked» en medio de una frase, «DÓLAR LINKED» en los títulos en
  mayúsculas). Las claves internas (DL) no cambian. No cambia ningún número.
- **2026-12-28 · Agregados monetarios: datos corregidos y ecuación cuantitativa rehecha** (pedido de Santi). M2 privado
  y M3 privado se arman con sus componentes (la serie 1239 del BCRA se despegó del dato oficial: daba 24,2 % contra
  21,1 %); EMAE y PBI salen de las planillas oficiales del INDEC con `scripts/indec.py` (antes: datos.gob.ar atrasado
  y desestacionalizado de dos informes mezclados). La solapa tiene el diseño de Banco Central: cabecera con los
  cuatro agregados, gráficos ampliables y descargables, y la ecuación MV = PY con la identidad en números, una lectura
  en palabras, el puente del dinero a la inflación, dinero contra economía nominal, qué explica el dinero real,
  monetización o velocidad, y una versión trimestral exacta con el PBI oficial. M3 total es el agregado principal; M4
  queda afuera de la ecuación.
- **2026-12-28 · Curva Única: rótulos como en Curvas y toque en el celular.** Los nombres de los papeles se ubican como en
  Curvas: primero del lado opuesto a la curva fair y, si pisan otro nombre, un punto, la curva o el texto «±1σ», a un
  costado o en diagonal (antes iban siempre arriba y tapaban puntos vecinos). En el celular el primer toque muestra el dato
  y el segundo saca el papel del ajuste (o lo vuelve a usar); el cartel ya no se borra solo al terminar el toque y avisa
  qué hace el próximo toque. El pie «Desvío en precio» del cartel se ve siempre (antes desaparecía si se había pasado por
  Curvas). No cambia ningún número.
- **2026-12-27 · Etiquetas de las curvas de Bonos USD sin pisarse.** Los nombres de los bonos en «Curva soberana en
  dólares» y «Provinciales sobre la curva soberana» se ubican como en Curvas: primero arriba o abajo del punto y, si pisa
  otro nombre, otro punto o la curva ajustada, a un costado o en diagonal; si no entra en ningún lado se omite (queda en el
  tooltip). Ya no se encima PAY0 con GD46/GD41 y en Sub-soberanos ahora tienen nombre casi todos los provinciales (antes
  solo el seleccionado y los extremos, que siguen teniendo prioridad). En la calculadora, en celular, el «TC … (MEP
  implícito AL30)» pasa a dos renglones en vez de cortarse. No cambia ningún número.
- **2026-12-26 · Predictor IPC en celular: títulos arriba y nombres solo donde entran.** En pantallas angostas el título
  de cada sección va arriba y su bajada abajo (antes quedaban apretados en dos columnas). En la barra de la canasta de
  «Qué se mide y qué se proyecta» cada bloque se mide ya dibujado: si el nombre o el número no entran, pasa a etiqueta
  chica o a ninguna y se nombra debajo («Sin nombre en la barra, de izquierda a derecha: …»; antes se veía «Tr…», «Vi…»
  y números montados). En la franja de probabilidades, el tramo cuyo rango no entra muestra solo el porcentaje (el rango
  sigue en el tooltip). Las tres tarjetas de cobertura quedan alineadas una abajo de la otra y la lista de rubros chicos
  ya no se desarma en columnas. En la computadora queda igual. No cambia ningún número.
- **2026-12-25 · Evolución en celular: la escala de «¿Cuánto se movió cada curva?» ya no se pisa.** El eje arma
  todas las marcas y, ya dibujado, deja visibles solo las que entran sin encimarse (todas, una de cada dos, una de cada
  tres…, siempre con el 0); se recalcula al cambiar el ancho de la ventana. Hoy en 390 px se ve «0 · +1000 · +2000» en
  vez de «−500 0 +500 +1000 +1500 +2000» amontonados; en la computadora queda igual. No cambia ningún número.
- **2026-12-24 · El cartel «live ✓» solo con dato en vivo.** En Carry Trade (TC MEP) y en Variables (TC A3500) el cartel
  dice «guardado DD/MM» (en gris, con la fecha del valor del archivo en el tooltip) hasta que llegan los precios; con el
  dato en vivo vuelve a «live ✓», si se escribe a mano dice «manual» y si DolarAPI falla, «TC ✗ · guardado DD/MM».
  Hoy se ve «guardado 04/06» en el MEP ($1.452 viene del archivo del 04/06/2026) y «guardado 01/12» en el A3500.
  «↓ HTML» / «↑ GitHub» ahora también guardan el MEP y la fecha de cada TC. No cambia ningún número.
- **2026-12-23 · Editor de precios ordenado por vencimiento.** En Variables → Editor de precios cada columna se
  ordena por vencimiento, como en Principal: el X29E7, que pasó solo a tasa fija, ahora aparece entre el S29E7 y el S16F7
  y no al final. El pegado de una sola columna de precios (sin ticker) sigue el mismo orden que se ve. El ejemplo de
  «Pegar desde Excel» se arma solo con el primer tasa fija y el primer CER vigentes (hoy T15E7 y TZXM7), así no vuelve a
  quedar con bonos vencidos. No cambia ningún número.
- **2026-12-22 · Monitor de Renta Fija: menú nuevo, Tesoro Nacional y Banco Central** (pedido de Santi). La página pasa a
  llamarse Monitor de Renta Fija. Arbitrajes se integra a Curvas: el desvío en precio se ve al posicionarse sobre el papel
  (en el celular, al tocarlo), hay una tabla plegada y un clic saca un papel del ajuste. Matriz 3D queda como vista del
  Simulador. Nueva solapa Banco Central: reservas brutas y netas (estimadas), compras, quién vende y quién compra dólares y
  balance cambiario. En Tesoro Nacional, el total del perfil de vencimientos suma solo los meses del gráfico (decía $ 460
  billones y eran 257,1). En Carry Trade los días se cuentan desde la liquidación T+1, como en el resto del modelo, así que
  cambian sus tasas anualizadas. «Menos de 30 días: Ocultar» en Curvas ahora oculta de verdad.
- **2026-12-22 · Celular: Matriz 3D, Principal, Curva Única y Licitaciones.** Ya no se corre la página de costado; en
  Licitaciones los gráficos van debajo de las tarjetas. También se corrigieron la columna Ops. cortada en Principal y
  Bonos USD y los textos encimados de Predictor IPC y Tasas Forward. No cambia ningún número.
- **2026-12-22 · Tasas Forward: título del gráfico que coincide con la familia elegida.** Al abrir la solapa
  el título decía «Forward CER · tasa real implícita por tramo» (en color CER) aunque estaba marcado «TF» y el
  gráfico era el de tasa fija. Ahora el título y su color salen de la familia elegida en cada dibujo del gráfico
  (nueva `_fwdSetTitle`, que llaman `setFwdType` y `renderForward`), y el texto guardado en el HTML arranca en TF.
  No cambia ningún número.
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

- **Evolución: la base «Anual» todavía no tiene un año** (descartada el 31/12/2026 por la tarea diaria). «Anual» está
  definida como el último cierre del año pasado (lo dice el cartel de «Bases automáticas»), no como un año atrás.
  Comparaba contra el 07/05/2026 solo porque no había cierres de 2025; desde el 01/01/2027 pasa sola al último cierre
  de 2026, así que el rótulo «Desde mayo» ya no hace falta. Si Santi prefiere que «Anual» sea «un año atrás», es un
  ítem nuevo.

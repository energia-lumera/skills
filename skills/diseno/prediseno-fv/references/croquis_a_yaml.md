# Del croquis a `diseno.yaml`

En campo se mide desde los muros, que es lo cómodo; el motor necesita coordenadas. Esta guía explica cómo hacer esa traducción y qué revisar antes de generar. Los ejemplos son del proyecto ABC (`assets/ejemplo_abc.yaml`): una cubierta de 50,0 × 24,0 m en Medellín.

## Contenido

1. Sistema de coordenadas
2. Contorno
3. Norte y cubiertas giradas
4. Obstáculos
5. Alturas
6. Edificios vecinos y árboles
7. Zonas, barandas y bandejas
8. Cubiertas inclinadas, metálicas y de panel sándwich
9. Fotos
10. Revisión antes de generar

## 1. Sistema de coordenadas

- Metros, con **x hacia el oriente** y **y hacia el norte**. El origen (0, 0) es la esquina **suroccidental** de la cubierta.
- `rect: [x, y, ancho, largo]`: x e y son la esquina suroccidental del elemento; el ancho va en x y el largo en y.
- `circulo: [x, y, radio]`: x e y son el centro.
- `poligono: [[x1, y1], [x2, y2], ...]`: vértices en orden, sin repetir el primero al final.

El norte real importa: con él se calculan el sol, las sombras y la producción. Por eso el eje y apunta al norte geográfico aunque el edificio esté girado (sección 3).

## 2. Contorno

**Rectangular**: con el largo L (oriente–occidente) y el ancho W (sur–norte):

```yaml
poligono: [[0, 0], [50, 0], [50, 24], [0, 24]]   # L = 50, W = 24
```

**Irregular**: recorre el borde en orden y anota cada lado con su dirección. Para una L, cada lado alineado con los ejes da el siguiente vértice:

```yaml
poligono: [[0, 0], [58, 0], [58, 26], [44, 26], [44, 40], [0, 40]]
```

Si hay lados que no van a 90°, la diagonal medida en campo fija el ángulo: con los tres lados de un triángulo, la ley de cosenos da el ángulo entre dos de ellos. Revisa que el polígono cierre: si el último lado no vuelve al origen, sobra o falta una medida y hay que preguntarla.

**Antepecho y contorno**: el contorno es el **borde exterior** de la cubierta, y el antepecho (`sitio.antepecho_m` de espesor) queda por dentro. En campo es más fácil medir por dentro del muro; en ese caso suma el espesor del antepecho a cada lado del contorno, y también a las distancias tomadas desde la cara interior de un muro. El retiro de bordes se mide desde el contorno: con un antepecho de 0,2 m y un retiro de 1,0 m, quedan 0,8 m libres junto al muro. Si no sabes cómo se midió, pregúntalo y, mientras tanto, márcalo como supuesto.

**Desde Google Earth o CAD**: `sitio.archivo: fichas/sitio.kml` (el polígono más grande es la cubierta; los demás, obstáculos) o un DXF con polilíneas cerradas en las capas `CUBIERTA` y `OBSTACULOS`. Sirve para contornos complejos. Antes de usarlo:

- El motor no gira el archivo. El KML trae coordenadas geográficas, así que su norte es el real. El DXF debe estar dibujado con el norte hacia arriba (el eje Y al norte); si el plano está girado, pide uno orientado o pasa los vértices a `poligono` con la sección 3.
- El DXF debe estar en metros o declarar sus unidades (`$INSUNITS`): si no las declara, se toman metros, y un plano dibujado en milímetros queda mil veces más grande.
- Los obstáculos que trae el archivo entran sin tipo, con 1,0 m de alto y la holgura `holgura_obstaculos_importados_m`. Para darles tipo y altura, deja en el archivo solo la cubierta y ponlos en `sitio.obstaculos`, con las medidas y alturas del croquis.

## 3. Norte y cubiertas giradas

Si los muros están alineados con los puntos cardinales, las medidas pasan directo.

Si el edificio está girado un ángulo θ en sentido horario (su muro "norte" mira a un rumbo θ en vez de 0°), mide en el marco del edificio, con u a lo largo del muro "sur" y v hacia el muro "norte", y convierte cada punto así:

```
x = u · cos θ + v · sen θ
y = −u · sen θ + v · cos θ
```

Aplícalo a los vértices del contorno y a los puntos de cada obstáculo; los obstáculos rectangulares pasan a `poligono`. Comprueba con un caso: con θ = 90°, el norte del edificio (u = 0, v = 1) queda en (1, 0), es decir, al oriente.

Las filas de paneles no siguen los muros: siguen `estructura.azimut_deg` (180 = mirando al sur). Si conviene alinearlas con el edificio, pon el azimut perpendicular a los muros (por ejemplo, 192° con θ = 12°). Cerca del ecuador y con inclinaciones bajas, girar las filas unos grados cambia poco la producción; corre una versión de prueba para cuantificarlo.

## 4. Obstáculos

En campo cada obstáculo se ubica con dos medidas: la distancia desde una esquina a lo largo de un muro (medidas acumuladas) y la distancia al muro más cercano. Para pasarlas a `rect`:

- **x** = distancia desde el muro occidental hasta la cara occidental del obstáculo.
- **y** depende del muro de referencia:
  - medida desde el muro sur: `y = distancia al muro sur`;
  - medida desde el muro norte: `y = W − distancia al muro norte − largo del obstáculo`.
- Si las distancias se tomaron desde la cara interior del antepecho, súmales su espesor.
- "Pegado al muro norte" es contra la cara interior del antepecho: `y = W − espesor − largo`. Si el antepecho es delgado frente a la precisión del croquis, se puede despreciar (`y = W − largo`), como en ABC.

Si no sabes desde dónde se midió, cualquiera de esas lecturas sirve (distancias desde el borde exterior, desde la cara interior del antepecho, o despreciando un antepecho delgado), siempre que digas cuál usaste y la marques como supuesto.

Ejemplos de ABC (W = 24). Allí las distancias se tomaron desde el borde exterior y se despreció el antepecho de 0,3 m, que no cambia el diseño:

| En el croquis | En el YAML |
|---|---|
| claraboya 3,0 × 3,0, a 9,0 desde la esquina NO y a 1,5 del muro N | `rect: [9, 19.5, 3, 3]` (24 − 1,5 − 3 = 19,5) |
| núcleo 6,0 × 6,0, a 22,0 desde la esquina NO, pegado al muro N | `rect: [22, 18, 6, 6]` (24 − 0 − 6 = 18) |
| pararrayos a 3,0 desde la esquina NO y a 3,0 del muro N | `circulo: [3, 21, 0.4]` (el centro; el radio incluye la base) |
| tanque Ø 2,0 sobre el núcleo | `circulo: [23.6, 22.5, 1.0]` |

Datos que completan cada obstáculo (todos los campos están en `convenciones_yaml.md`):

- `tipo`: nucleo, tanque, condensadora, claraboya, pararrayos o inversores; en terrazas, pergola, mesa, banca o matera. Cambia el dibujo y la altura por defecto.
- `holgura_m`: franja libre alrededor para mantenimiento (0,5 a 1,0 m es lo habitual en equipos).
- `puerta` (núcleo): sur, norte, este u oeste (también oriente u occidente).
- Inversores (`tipo: inversores`): el `rect` es el espacio reservado y `muro` el lado de ese rectángulo donde se cuelgan: norte, sur, este u oeste (también oriente u occidente). Es el lado del rectángulo, no el del edificio: en ABC, los inversores van contra la cara oriental del núcleo, en un `rect` al oriente de él, y su `muro` es `oeste`, el lado que da contra el núcleo. Para las sombras, el motor los modela como una franja de 0,65 m de fondo a lo largo de ese muro, con la altura de `altura_m` (2,2 m si falta). Si quedan junto a los paneles, esa franja les hace sombra en la mañana o en la tarde: ubícalos donde no estorben, por ejemplo contra el lado norte de un núcleo o en un muro alejado de las filas.
- Un tanque puede ser `circulo` (cilíndrico) o `rect` (de placas o de concreto); el plano y el 3D lo dibujan con su forma.

## 5. Alturas

Todas las alturas se miden desde la **losa terminada, al pie del elemento**, hasta su punto más alto. Esa referencia común es la que permite calcular las sombras.

- `altura_m`: la altura del elemento.
- `elevacion_m`: solo si está montado sobre otra cosa; es la altura de su base. Los tanques de ABC están sobre el núcleo de 3,0 m: `altura_m: 1.6` y `elevacion_m: 3.0`.
- Antepecho: altura en `edificio.antepecho_altura_m` y espesor en `sitio.antepecho_m`.
- Edificio: `edificio.pisos` y `edificio.altura_piso_m` (solo para el modelo 3D y las vistas; no cambian las sombras).
- Mesas: `edificio.altura_estructura_m` es la altura del borde bajo de los módulos sobre la losa, por debajo del marco (por defecto, 0,15 m con platinas y 0,3 m con rieles; en coplanar, unos 0,1 m).

Si una altura no se midió, el motor usa la del tipo (ver `datos_entrada.md`). Para sombras conviene medirla: un tanque de 3 m en vez de 1,6 m cambia mucho el resultado.

## 6. Edificios vecinos y árboles

Lo que esté fuera de la cubierta y sobresalga de la losa también hace sombra. Modélalo como obstáculo con su ubicación real, aunque quede fuera del contorno (coordenadas negativas o mayores que L o W):

```yaml
- nombre: Edificio vecino
  rect: [-14, -2, 12, 28]      # al occidente, a 2 m del muro
  elevacion_m: -14.0           # menos la altura de nuestra losa sobre el andén: así nace en el suelo
  altura_m: 20.0               # altura total del vecino; sobresale 6 m sobre nuestra losa
```

El cálculo de sombras usa lo que sobresale por encima de la losa; el modelo 3D lo para en el suelo. Para un árbol usa `circulo` con el radio de la copa. El plano A3 lo dibuja de forma simple y puede recortarlo si queda lejos del borde.

## 7. Zonas, barandas y bandejas

- `zonas_excluidas`: áreas sin módulos, con `estilo` para el dibujo: `terraza`, `verde` (cubierta verde), `pasarela`, `rayado` o `contorno`. Sirven para reservar espacio (una terraza, un jardín, una pasarela) y así ubicar los paneles donde convenga.
- `barandas`: polilíneas `[[x1, y1], [x2, y2]]`. Son físicas (ningún módulo las invade) y hacen sombra parcial según `sombras.transmitancia_baranda`.
- `electrico.bandejas`: recorridos de la bandeja portacables, como polilíneas `[[x1, y1], [x2, y2], ...]`. No son solo dibujo: dan la ruta y la longitud del cable DC de cada string. Cada extremo del string va en L por su fila hasta el punto más cercano de la bandeja, sigue por la red de bandejas (el camino más corto, por sus cruces) hasta el punto más cercano a `electrico.ubicacion_inversores`, y de ahí al inversor, en L; a esa ruta se le suma la holgura (`holgura_cable`, 1,05). De la longitud sale la caída de tensión DC, y del tramo por donde pasan más strings, cuántos cables van juntos (ampacidad). Por eso:
  - **Deben llegar hasta los inversores.** Lleva la última bandeja hasta junto a `ubicacion_inversores`: lo que falte se cuenta como un tramo en L sin bandeja.
  - **Deben unirse entre sí.** Dos bandejas se unen si se cruzan, si una termina sobre la otra o a menos de 5 cm de ella. Una que no se une con la que llega a los inversores no se usa, y el motor lo avisa.
  - Dibújalas por donde de verdad irán: junto a las filas y rodeando terrazas, pasos y equipos, no en línea recta por encima de ellos.
  - En ABC, una bandeja corre a lo largo de la fila norte de paneles, entre ella y la baranda, y otra sale de ella en T, rodea la terraza y llega hasta los inversores:

    ```yaml
    bandejas:
      - [[1.5, 7.3], [48.5, 7.3]]
      - [[36.3, 7.3], [36.3, 16.8], [28.8, 16.8], [28.8, 19.05]]   # ubicacion_inversores: [30.5, 19.4]
    ```

  - Sin bandejas, la longitud es la distancia en L de cada extremo del string al inversor × `factor_recorrido` (1,15).
- `sumideros`: puntos `[x, y]` de los desagües. Cada uno deja libre un círculo de `holgura_sumideros_m` (0,5 m), sin módulos ni estructura.

## 8. Cubiertas inclinadas, metálicas y de panel sándwich

El motor nació para cubiertas planas con mesas. Una cubierta inclinada, o una metálica o de panel sándwich aunque casi no tenga pendiente, va siempre coplanar y sin lastre (ni platinas ni bloques: no los aguanta):

- **Tipo de cubierta:** `edificio.cubierta: panel sandwich` (o `metalica`, `teja`, `fibrocemento`; `losa de concreto` es la de siempre). Sin el campo, el motor la deduce de `estructura.tipo`: si dice «sándwich», panel sándwich; si no, losa. Fuera de una losa de concreto, las platinas y el lastre dan ERROR con su motivo, y los textos dicen «cubierta» en lugar de «losa» («Carga sobre la cubierta: 14 kg/m²»).
- Cambia y borra las líneas de la columna «coplanar» de la tabla de `convenciones_yaml.md`, sección 5. Entre ellas, la línea `fabricante` de la plantilla, con su `SUPUESTO` de una lastrada genérica, que si se queda sale en la ficha.
- `estructura.tipo: coplanar` (en sándwich, `coplanar sobre panel sándwich`, para que salga en la ficha y los planos), con la pendiente en `inclinacion_deg` y el rumbo hacia donde cae el agua en `azimut_deg`. Con `coplanar` no hay separación por sombra entre filas: baja `criterios.pasillo_min_entre_filas_m` a la junta entre módulos (unos 0,02 m), con pasillos de mantenimiento (`pasillo_cada_n_filas`, `ancho_pasillo_m`), y `edificio.altura_estructura_m` a la altura del módulo sobre la chapa (unos 0,1 m). Sobre los módulos no se camina: fuera de una losa, si faltan los dos campos de los pasillos, el motor deja uno de 0,6 m cada 4 filas (supuesto del motor); escritos, también con 0, se respetan, y la verificación «Acceso para mantenimiento» avisa si un bloque de filas seguidas pasa de `criterios.filas_max_sin_pasillo` (4).
- Pendiente: `atan(lo que sube ÷ lo que avanza)`. Con alturas de 6,0 m al alero y 7,6 m a la cumbrera sobre 6,0 m de avance: atan(1,6 ÷ 6,0) ≈ 15°. Un 8 % es atan(0,08) = 4,57°.
- El contorno va en **planta**: las medidas tomadas sobre la pendiente se proyectan (`horizontal = medida × cos(pendiente)`). El motor también pone cada módulo en planta con su lado en la pendiente por el coseno de la inclinación.
- Temperatura: el módulo coplanar va cerca de la cubierta y se calienta más que en una estructura abierta. Sin `produccion.modelo_temperatura`, en coplanar el motor usa `close_mount_glass_glass` y lo anota como supuesto (pvlib no trae uno para un módulo vidrio-lámina montado cerca: es el más cercano). Si escribes el campo, se respeta.

### Lámina trapezoidal y panel sándwich

- **Montaje:** en un proyecto nuevo, `estructura.montaje_cubierta: auto`. El motor arma los seis montajes con la misma disposición (pasillos, retiros, holguras y obstáculos), cuenta sus perforaciones (cada tornillo que atraviesa la cubierta) y elige el de menos; PL-07, hoja 3, los compara. Pide el fabricante de la fijación (`estructura.fabricante_fijacion`) y sus tornillos por pieza (`tornillos_por_pieza`), y la separación de las correas (`edificio.separacion_correas_m`, sin ella C y D quedan fuera) con la primera (`primera_correa_m`). Para D, la zona de sujeción del módulo, de su manual de instalación (`modulo.zona_sujecion_m`), y, si la ficha de la L lo dice, cuánto queda corrido el riel del tornillo (`estructura.desfase_riel_correa_m`). Usa `criterios.pasillo_cada_m` para los pasillos: vale igual en las dos orientaciones.
- **Soportes:** van a las crestas de la greca, nunca al valle por donde corre el agua, con `estructura.distancia_crestas_m` (el paso de la greca).
  - **A, minirriel horizontal:** el módulo va horizontal (sus lados largos cruzan las crestas, que bajan por la pendiente). Dos minirrieles por lado largo, a `modulo.sujecion_desde_extremo_m` de cada extremo (un cuarto del lado si falta), cada uno en la cresta más cercana: cuatro por módulo, salvo los que comparten dos módulos vecinos que se tocan por su lado largo, con una pinza intermedia. Tornillos con arandela EPDM: 4 por minirriel en panel sándwich y 2 en lámina, como supuesto anotado si faltan los del fabricante.
  - **A′, minirriel vertical:** el módulo va vertical y cada minirriel atravesado de una cresta a la siguiente (K2 MiniRail, Sunfer 05V), en sus lados largos a `sujecion_desde_extremo_m` de cada extremo; dos vecinos en la fila lo comparten. 4 tornillos por minirriel, 2 en cada cresta.
  - **B, riel en L:** el módulo va vertical; cada soporte en L cae en una cresta, con vanos de 1,2 m en la zona general y 0,9 m en la franja de borde (a un múltiplo del paso de la greca), salvo `vano_max_m`. 4 tornillos por soporte.
  - **C, riel a las correas:** el módulo va horizontal, sobre dos rieles por columna que bajan por la pendiente, con un soporte en cada correa, fijado con un tornillo largo que atraviesa la cubierta hasta ella (1 por soporte, Sunfer S01.1). Lo aprueba el fabricante del panel (Schletter advierte condensación) y el estructural revisa las correas. Con correas cada 1,5 m y un voladizo de 0,4 m, solo caben rieles de ciertos largos: cada bloque se corre por la pendiente hasta caber (pasillos más anchos, menos filas). **C continuo** deja la disposición de A y lleva el riel de cada columna a través de los pasillos; donde el riel no cabe, la columna pierde los módulos de la punta. Ninguno se prolonga hasta otra correa ni pone soportes a menos de 0,3 m de la canal o del caballete. Mide en la visita dónde está la primera correa (`edificio.primera_correa_m`): la disposición de C depende de ella.
  - **D, riel sobre las correas:** el módulo va vertical, sobre dos rieles horizontales por fila, cada uno sobre una correa, con soportes en L en la cresta y un solo tornillo largo (o espárrago) con junta EPDM que atraviesa la cubierta hasta la correa: un hueco por L. La pinza queda a D = (largo − R)/2 del extremo del módulo, y D debe caer en su zona de sujeción: con correas cada 1,5 m y el LONGi LR7-72HVHF (zona de 0,50 a 0,60 m), el riel justo sobre la correa deja D = 0,441 m, fuera; con el riel corrido 6 cm del tornillo hacia el centro de la fila, D = 0,501 m. Con correas cada 1,2 m, D = 0,591 m sin correr el riel. Lo aprueban el fabricante del panel, el estructural (cada soporte carga una correa) y el fabricante del módulo (la pinza a D del extremo).
  - Las crestas se cuentan desde el origen del diseño (0, 0) a lo largo de la fila: el replanteo las ubica en obra.
- **Filas alineadas** (`criterios.alinear_columnas`, true por defecto en lámina o panel): por bloque. Las filas seguidas a la junta de cada bloque, entre pasillos, franjas y zonas libres, van en una sola cuadrícula de columnas, x0 + k × (lado del módulo a lo largo de la fila + junta), con el x0 de su bloque; dos bloques pueden ir corridos entre sí. Una casilla se usa si cabe entera en el área útil; si no, queda libre, y la fila no se corre junto a los obstáculos. Así dos filas vecinas comparten los minirrieles (solo a través de la junta, nunca de un pasillo) y en obra se replantea una cuadrícula por bloque. Junto a translúcidos y extractores puede costar algunas posiciones: el resumen dice cuántas. Con `false`, cada fila arranca donde empieza su tramo libre, como hasta la 1.14.0.
- **Translúcidos** (claraboyas): obstáculos de `tipo: claraboya`, con su `holgura_m`. Si falta, fuera de una losa el motor deja 0,6 m libres alrededor (supuesto del motor: nadie trabaja junto a la lámina, por el riesgo de caída). Los pendientes piden protección anticaída sobre cada uno (malla o rejilla) o una barrera, señalizarlos y que nadie los pise.
- **Caminos** hasta los equipos que se mantienen (extractores): zonas excluidas angostas, de unos 0,6 m. Si su nombre no cabe adentro, el motor lo pone afuera, en su faldón, con línea guía y sin taparse con el rótulo del equipo; si no hay lugar, la zona va sin rótulo y su nombre sale en la leyenda.
- PL-07 dibuja el corte de la greca con el minirriel sobre la cresta, su junta EPDM y la nota del par galvánico (aluminio contra acero, aislado con EPDM), y las cantidades salen sin marcas. El motor anota siempre el supuesto «Fijación típica; la define el fabricante de la fijación para este panel, según el espesor de la chapa y el viento».
- Datos que pedir: tipo y espesor del panel y de qué es su núcleo (`edificio.nucleo_panel`), espesor de la chapa superior (`edificio.espesor_chapa_mm`), distancia entre crestas, separación de las correas (`edificio.separacion_correas_m`), pendiente y orientación de cada faldón, translúcidos (van como obstáculos: no se pisan ni se cubren), extractores y canales, el antepecho si lo hay (`edificio.antepecho_altura_m`; 0 si no hay) y si el edificio tiene aseguradora. Con ellos, los pendientes de la ficha dicen qué confirmar.
- Con chapa de 0,5 mm o menos, manda el arranque del tornillo: el pendiente pide que el fabricante de la fijación defina cuántos tornillos van en los bordes, las esquinas y junto a la cumbrera (zonas de más succión) y si alguno debe llegar a la correa, y que el fabricante del panel lo apruebe. Otro pendiente da las perforaciones de la cubierta (los tornillos de la estructura), cada una con su arandela EPDM, y una prueba de estanqueidad al terminar.
- Al entregar, además de los límites de siempre: las correas y las fijaciones las revisa el ingeniero estructural (`edificio.carga_admisible_kg_m2` solo compara una carga repartida); el núcleo del panel importa ante el fuego (el EPS y el PUR arden; el PIR y la lana de roca se comportan mejor) y para la aseguradora; perforar la chapa puede anular la garantía del panel, así que la fijación debe ser una aprobada por su fabricante; y el aluminio de la estructura no debe tocar el acero de la chapa sin aislarlo (EPDM), por el par galvánico. Si no hay un antepecho de 1,0 m o más, el montaje y el mantenimiento necesitan protección contra caídas (línea de vida o puntos de anclaje), según la norma de trabajo en alturas del país.

### Dos faldones o más (`sitio.faldones`)

Una cubierta a dos aguas con módulos en los dos faldones va en un solo diseño. Escribe cada faldón con su contorno **en planta** (en el mismo sistema de coordenadas que la cubierta), su inclinación y su azimut (hacia donde cae el agua):

```yaml
sitio:
  poligono: [[0, 0], [60, 0], [60, 30], [0, 30]]
  faldones:
    - nombre: Faldón sur
      poligono: [[0, 0], [60, 0], [60, 15], [0, 15]]
      inclinacion_deg: 4.57                # 8 %
      azimut_deg: 180                      # el agua cae al sur
    - nombre: Faldón norte
      poligono: [[0, 15], [60, 15], [60, 30], [0, 30]]
      inclinacion_deg: 4.57
      azimut_deg: 0
```

- Solo con módulos coplanares. Los polígonos deben quedar dentro de la cubierta y no solaparse (si no, ERROR). `estructura.inclinacion_deg` y `azimut_deg` pueden faltar: toman los del primer faldón.
- Cada faldón se llena con los mismos retiros, obstáculos, zonas excluidas y holguras. El retiro de los bordes también se deja a cada lado de la cumbrera.
- Ningún string mezcla faldones, y dos strings de faldones distintos nunca comparten un MPPT (un inversor sí puede llevar MPPT de dos faldones). Con `objetivo_kwp`, los primeros faldones de la lista se llenan primero: pon primero el que más produce.
- Las sombras se calculan sobre el plano de cada faldón, con la sombra de todos los obstáculos. La cumbrera no se modela como obstáculo: entre faldones que caen hacia lados opuestos no hay sombra mutua si es lo más alto (queda como supuesto). Las canales se suponen a la misma altura.
- La producción sale por faldón y sumada; el P90 usa la energía total y la variación entre años del faldón principal (el de más energía). La ficha, el resumen, la memoria y el Excel dan la energía de cada faldón.
- PL-01, PL-02 y PL-04 dibujan cada faldón con su contorno, su flecha de caída y su rótulo, y la cumbrera. El 3D (la vista de la ficha, PL-06 y `modelo_3d.html`) dibuja cada faldón como un plano con su inclinación y su azimut, de la canal (a pisos × `altura_piso_m`) a la cumbrera, con las mismas alturas del análisis de sombras; las culatas suben en triángulo hasta la cumbrera, y los módulos, las translúcidas y los equipos se apoyan en el plano de su faldón. Fuera de una losa, los muros van de panel, en franjas y sin ventanas; sin antepecho, cada alero lleva su canal. Es ilustrativo, no una guía de montaje: dilo al presentarlo.
- Sin `faldones`, todo sigue como antes: un plano. En ese caso, las sombras de una cubierta inclinada son orientativas: el modelo trata cada fila como si arrancara de una losa plana. Usa `sombras: {ubicar_modulos: false, usar_en_produccion: false}` y deja un porcentaje en `produccion.perdidas_pct.sombras`; o, mejor, escribe la cubierta como un solo faldón en `sitio.faldones`, que calcula las sombras sobre su plano.

### Inversores fuera de la cubierta

Si los inversores van en un cuarto eléctrico, el sótano o una fachada, no muevas `ubicacion_inversores` fuera del contorno. Usa:

```yaml
electrico:
  salida_cubierta: [0.5, 0.5]              # por donde salen los cables DC de la cubierta: un ducto, el borde o un shaft
  bajada_dc_m: 40                          # de ahí hasta los inversores, vertical y horizontal
  ubicacion_inversores_texto: cuarto eléctrico del primer piso
```

El motor mide cada string por la bandeja (o en L) hasta la salida y le suma la bajada, ida y vuelta; verifica la ampacidad con todos los cables juntos en la bajada, a la temperatura ambiente; pide la tubería metálica de la bajada en las cantidades; los planos dibujan la salida con su rótulo y no los inversores, y el unifilar dice dónde están. Con el NEC 2023, la nota de 690.12 recuerda que los conductores controlados a más de 1 m del punto de entrada al edificio deben bajar a 30 V en 30 s.

## 9. Fotos

- Confirman el tipo de cada obstáculo y sus medidas.
- Si falta una altura, estímala con referencias conocidas de la foto: una puerta mide unos 2,1 m, una baranda unos 1,0 m y un bloque de concreto 0,2 m. Márcala `# SUPUESTO: estimada de la foto`.
- Las cuatro fotos desde el centro (N, S, E, O) muestran vecinos y árboles que el croquis no trae.

## 10. Revisión antes de generar

- Las distancias acumuladas a lo largo de un muro no superan su largo.
- Cada obstáculo queda dentro del contorno, salvo vecinos y árboles.
- Las alturas son creíbles para el tipo y se midieron desde la losa.
- La longitud es negativa en Colombia y la latitud es la del sitio, no la de la ciudad, si el proyecto es grande.
- El norte del croquis coincide con el eje y del YAML.
- Las bandejas llegan hasta los inversores y se unen entre sí; si el motor avisa que una no se une, corrígela antes de seguir. `plano_strings.png` muestra la ruta DC de cada string.
- Una corrida `--sin-produccion --borrador` y una mirada al `plano_implantacion.png` confirman que todo quedó donde está en el croquis.

# Convenciones de `diseno.yaml`

Referencia de todas las secciones y campos de `diseno.yaml`. Entre paréntesis, el valor por defecto cuando el campo es opcional; **obligatorio** marca los que no tienen valor por defecto, e *informativo*, los que el motor no usa en el cálculo. `assets/diseno_plantilla.yaml` trae la estructura mínima comentada y `assets/ejemplo_abc.yaml` un caso completo.

Reglas generales:

- Decimales con punto (`6.2105`); el motor escribe coma decimal en los entregables. Un número escrito como texto (`"6,2105"`) se acepta con un AVISO. En una lista, la coma separa valores: un vértice con tres números (`[6,2, 3]`) da ERROR («¿una coma decimal?»).
- Las horas van entre comillas y como HH:MM (`"09:00"`): sin comillas YAML las lee como números, y otro formato da ERROR.
- Los colores van entre comillas (`"#1F4E78"`): sin ellas, `#` empieza un comentario. Un color inválido da ERROR.
- Coordenadas en metros, x al oriente, y al norte, origen en la esquina suroccidental (ver `croquis_a_yaml.md`). Un polígono que se cruza a sí mismo da ERROR.
- Comentarios con `#`. Un comentario `# SUPUESTO: ...` pasa a las notas del resumen: si está en la línea de un valor, la nota sale como "campo: valor → SUPUESTO: …"; si está en una línea propia, sale solo el texto. Ponlo junto al valor que supones, y no escribas SUPUESTO en otros comentarios.
- El archivo va en UTF-8; si llega en ANSI, el motor lo lee con un AVISO.
- Un tipo equivocado, una lista con otra cantidad de valores, una lista vacía o un campo obligatorio que falta dan `ERROR: <sección.clave>: …`, y el motor no genera nada.

## Contenido

1. proyecto
2. sitio
3. modulo
4. inversor
5. estructura (con la tabla de estructuras)
6. criterios
7. electrico
8. conexion
9. produccion
10. sombras
11. edificio
12. rotulo
13. monitoreo
14. rayos

## 1. proyecto

| Campo | Qué es |
|---|---|
| `nombre` | **Obligatorio.** Nombre del proyecto (rótulos, 3D, historial) |
| `cliente`, `ubicacion` | Texto para los rótulos |
| `pais` | El país del proyecto. La norma es el NEC 2023 (NFPA 70) en todos los países; cada país, estado o ciudad adopta su edición del NEC, sus enmiendas o su propia norma, y lo confirma la autoridad local. El país decide el código estructural que se nombra (la NSR-10 en Colombia, el ASCE 7 en EE. UU., «código de construcción local» en los demás) y la norma de trabajo en alturas. Sin `pais`, AVISO «falta proyecto.pais: se verifica con el NEC 2023, como en todos los países, sin pasos de bomberos y con el código de construcción local». También decide los pasos de bomberos: en Estados Unidos («Estados Unidos», «EE. UU.», «EEUU», «USA», «United States»), la IFC 1205 por defecto (`sitio.pasos_bomberos`) |
| `latitud`, `longitud` | **Obligatorios.** Grados decimales; en América la longitud es negativa. Si parecen coordenadas UTM o MAGNA, AVISO; si la longitud no cuadra con `zona_horaria`, ERROR («¿falta el signo menos?») |
| `catalogo_equipos` | 1.2.0: la carpeta de un catálogo de equipos verificado, relativa a la del proyecto o absoluta. La pide `modulo.catalogo` o `inversor.catalogo`; si no existe, ERROR. Ver `catalogo_equipos.md` |
| `zona_horaria` | Nombre IANA de la zona del sitio ("America/Bogota", con un AVISO si falta). Uno que no existe da ERROR |

## 2. sitio

| Campo | Qué es |
|---|---|
| `tipo` | *Informativo*: texto de la cubierta. La estructura la decide `estructura.tipo` |
| `poligono` | **Obligatorio**, o `archivo`. Contorno `[[x, y], ...]`: el borde exterior; el antepecho queda por dentro |
| `archivo` | En lugar de `poligono`: `fichas/sitio.kml`, `.kmz` o `.dxf`. El DXF va con el norte hacia arriba y en metros, o con sus unidades declaradas; los obstáculos que traen el KML o el DXF entran sin tipo y a 1,0 m de alto (ver `croquis_a_yaml.md`, sección 2) |
| `capa_cubierta`, `capa_obstaculos` | Capas del DXF ("CUBIERTA", "OBSTACULOS") |
| `holgura_obstaculos_importados_m` | Holgura de los obstáculos que vienen del KML o DXF (0.5) |
| `retiro_bordes_m` | Franja libre junto al borde (0). Con pasos de bomberos manda el mayor entre este retiro y su perímetro |
| `pasos_bomberos` | Pasos de acceso de bomberos: `ifc` (IFC 1205; por defecto en Estados Unidos), `ninguno` (por defecto en los demás países; escrito, por ejemplo con una exención escrita de la autoridad local, queda como supuesto) o un número: un perímetro propio, en metros, desde la cara interior del antepecho, sin pasos interiores. Con `ifc`, en un edificio que no es vivienda (IFC 1205.3): perímetro libre de 1,219 m (4 ft) desde la cara interior del antepecho si algún eje del edificio (un lado del rectángulo mínimo que contiene la cubierta) mide 76,2 m (250 ft) o menos, o de 1,829 m (6 ft) si no; pasos interiores de 1,219 m para que ningún tramo del arreglo entre pasos pase de 45,72 m (150 ft), a lo largo y a lo ancho; 1,219 m libres alrededor de las escotillas y de la ventilación de humo, y un paso recto de 1,219 m desde cada escotilla hasta el borde si se puede trazar (si no, AVISO y pendiente). En una vivienda uni o bifamiliar (`edificio.uso`; IRC R324.6 o R329.6): con pendiente de 2:12 (9,46°) o menos no aplican; con más, AVISO y el pendiente de dibujar los pasos de 36 in y el retiro de cumbrera como zonas excluidas. Se dibujan como zonas sin módulos con su leyenda y, en PL-01, sus cotas; en el DXF, capa PASOS_BOMBEROS. Siempre con el pendiente de confirmarlos con la autoridad local (fire code official) |
| `antepecho_m` | Espesor del antepecho; sin él, el plano no lo dibuja y el 3D y las sombras usan 0.25 |
| `sumideros` | Puntos `[x, y]` de los desagües. Cada uno es una zona excluida circular de radio `holgura_sumideros_m`, sin módulos ni estructura, y se dibuja como las demás zonas sin módulos (contorno discontinuo; en el DXF, capa ZONAS_EXCLUIDAS) |
| `holgura_sumideros_m` | Radio libre alrededor de cada sumidero (0.5; con 0, sin holgura). Los módulos quedan además a lo que la estructura sobresale de ellos en planta (0,10 m el riel; 0,01 m la platina), y una verificación revisa que ningún bloque, platina, riel ni pata quede dentro |
| `barandas` | Polilíneas `[[x1, y1], [x2, y2], ...]`; son físicas y hacen sombra |
| `faldones` | dos faldones (o más) en un mismo diseño, solo con módulos coplanares. Lista; cada uno con `nombre`, `poligono` (su contorno en planta, en el mismo sistema que la cubierta), `inclinacion_deg` (su pendiente) y `azimut_deg` (hacia donde cae el agua). Los polígonos van dentro de la cubierta y sin solaparse (si no, ERROR). Cada faldón se dispone, se cablea y se simula aparte: ningún string ni MPPT mezcla faldones, y la energía sale por faldón y en total. El retiro de los bordes también se deja a cada lado de la cumbrera. Sin `faldones`, un solo plano (`croquis_a_yaml.md`, sección 8) |
| `obstaculos` | Lista de obstáculos (abajo) |
| `zonas_excluidas` | Lista de zonas sin módulos (abajo) |

**Obstáculo**: una geometría (`rect: [x, y, ancho, largo]`, `circulo: [x, y, radio]` o `poligono`) y:

| Campo | Qué es |
|---|---|
| `nombre` | Etiqueta en el plano; `""` para no rotular |
| `tipo` | nucleo, tanque, condensadora, claraboya, pararrayos, inversores, escotilla, ventilacion_humo, pergola, mesa, banca o matera; sin tipo se dibuja como obstáculo genérico. `escotilla` (de acceso a la cubierta) y `ventilacion_humo` llevan 1,219 m (4 ft) libres alrededor cuando aplica la IFC (`sitio.pasos_bomberos`), y la escotilla, su paso recto hasta el borde. `inversores` hace sombra como una franja de 0,65 m a lo largo de `muro` |
| `altura_m` | Altura desde la losa; si falta, la del tipo o 1.0 |
| `elevacion_m` | Altura de la base si está montado sobre otra cosa (0); negativa para lo que nace en el suelo, como un edificio vecino |
| `holgura_m` | Franja libre alrededor (0). En una `claraboya` fuera de una losa, 0.6 si falta, como supuesto del motor (riesgo de caída: nadie trabaja junto a la lámina) |
| `puerta` | Para `nucleo`: norte, sur, este u oeste (también oriente u occidente) |
| `muro` | Para `inversores`: el lado del `rect` reservado donde se cuelgan, el que da contra el muro: norte, sur, este u oeste, u oriente u occidente (oeste). Es el lado del rectángulo, no el muro del edificio: inversores colgados en la cara oriental de un núcleo van en un `rect` al oriente del núcleo, con `muro: oeste` |
| `etiqueta` | `false` para no rotularlo |

**Zona excluida**: una geometría, `nombre` y `estilo`: `contorno` (por defecto, solo el borde), `terraza` (deck de madera), `verde` (cubierta verde), `pasarela` (rejilla) o `rayado`.

## 3. modulo

Obligatorios: `nombre`, `pmax_w`, `voc_v`, `isc_a`, `vmp_v`, `imp_a`, `coef_voc_pct_c`, `coef_pmax_pct_c`, `largo_m`, `ancho_m`. De dónde sale cada uno: `datos_entrada.md`, sección 3.

`catalogo` (1.2.0): el código del módulo en el catálogo de `proyecto.catalogo_equipos`, o el nombre de su archivo sin «.yaml» si no tiene código. El motor toma de él los campos que el diseño no escribe, con su página y su cita, y la ficha; un campo escrito con otra cifra manda, con un AVISO. Un equipo «no-usar» o que no pasó la verificación da ERROR. Detalle en `catalogo_equipos.md`.

Opcionales:

- `ficha`: ruta del PDF en `fichas/`. Vacía, la ficha resumen y los planos dejan pendiente la «Ficha oficial del módulo»; si la ruta no existe en el proyecto, AVISO y el pendiente «Ficha oficial del módulo (no está en …)».
- `coef_vmp_pct_c`: null usa el de Pmax menos el de Isc (supuesto anotado); sin `coef_isc_pct_c`, el de Pmax, algo optimista.
- `fusible_max_serie_a`: fusible máximo en serie de la ficha. Con dos o más strings por MPPT, la corriente inversa ((n − 1) × 1,25 × Isc de diseño) se compara con él y con la ampacidad del conductor (690.9(A)); sin él, esa verificación queda SIN VERIFICAR.
- `bifacial` (false), `isc_bnpi_a`, `bifacialidad` (fracción, 0.70): en un bifacial, la Isc de diseño de 690.8 y 690.9 es la BNPI de la ficha; sin ella, Isc × (1 + bifacialidad × 0,135); sin ninguna, Isc × 1,10 con un AVISO. En mesas, la producción suma además la ganancia bifacial (sección 9) con la `bifacialidad` o, sin ella, con 0,70 como supuesto; esa regla de la Isc no cambia. En coplanar, la ganancia es 0 %.
- `tension_max_sistema_v`: la de la ficha; limita la tensión del string junto con la del inversor y `criterios.tension_max_sistema_v`.
- `peso_kg`: el peso del módulo según la ficha. Sin él, la carga sobre la losa lo estima con 12,5 kg por m² de módulo y lo deja como supuesto.
- `coef_isc_pct_c`: da el coeficiente de Vmp cuando la ficha no lo trae.
- `largo_cables_m`: el largo de los cables de fábrica del módulo, en metros: un número para los dos o `[+, −]`, el de la ficha para la orientación del diseño (vertical, p. ej. `[0.40, 0.20]`; horizontal o para salto de rana, el cable largo, p. ej. `1.40`). Decide si una unión entre módulos alcanza con sus propios cables o lleva un puente (PL-02 o PL-13 y PL-12). Sin él, un SUPUESTO del lado seguro (vertical 0,20 y 0,32 m; horizontal 1,30 y 1,30 m) con la nota «verificar con la ficha». Más de 5 o un valor que no es positivo da ERROR.

Opcionales para la estructura de soporte (PL-07): `marco_mm`, el alto del marco, que da la medida de las pinzas; y `sujecion_desde_extremo_m`, la distancia de las pinzas al extremo del módulo que pide su manual de instalación cuando los rieles cruzan el lado que va en la pendiente (en el LONGi LR8-66HVD, de 0,50 a 0,60 m). Con platinas, es la distancia de cada línea de platinas a los extremos del lado largo. Sin ella se usa un cuarto de ese lado y queda como supuesto. Y `zona_sujecion_m: [min, max]`, la zona que admite el manual del módulo para el centro de la pinza, desde su extremo, con rieles que cruzan su lado largo (en el LONGi LR7-72HVHF, `[0.50, 0.60]`; en el Jinko 66HL5-BDV, A/4 ± 50 mm, `[0.546, 0.646]`): la usa el montaje D, y su verificación «Zona de sujeción del módulo». Dos números positivos, el mínimo menor que el máximo y el máximo hasta la mitad del largo; otro valor da ERROR. Sin ella, de un quinto a un cuarto del largo, como supuesto con un AVISO, y la verificación queda SIN VERIFICAR.

## 4. inversor

Obligatorios: `nombre`, `pac_kw`, `vac_v`, `vdc_max_v`, `mppt_min_v`, `mppt_max_v`, `num_mppt`, `entradas_por_mppt`, `imax_mppt_a`, `isc_max_mppt_a`.

`catalogo` (1.2.0): el código del inversor en el catálogo, como en el módulo. Si su ficha trae varias tensiones AC, `vac_v` es obligatorio y elige la variante (su `iac_max_a` y, si cambia, su `eficiencia_pct`); si no está entre ellas, ERROR.

Opcionales: `ficha` (ruta del PDF en `fichas/`; vacía, la ficha resumen deja pendiente la «Ficha oficial del inversor»; si no está en el proyecto, AVISO y pendiente), `afci` (detección de arco de la ficha, 690.11: true OK, false FALLA, sin el campo SIN VERIFICAR), `fusibles_string` (true si el inversor, o una caja de strings, trae los fusibles que pida 690.9), `iac_max_a` (la nominal calculada), `eficiencia_pct` (98), `pdc_max_recomendada_kwp` (limita strings por inversor), `seccion_ac_min_mm2` y `seccion_ac_max_mm2` (rango de bornes AC), `seccion_tierra_min_mm2` (PE mínimo), `dps_integrado` (true quita el DPS DC de las cantidades), `pac_max_kw` (potencia activa máxima de la ficha: es el tope de la producción; sin él, `pac_kw`), `rcd_min_ma` (corriente residual mínima de un diferencial según el manual; sale como nota en el unifilar).

## 5. estructura

| Campo | Qué es |
|---|---|
| `tipo` | Texto; si empieza por "coplanar" no se calcula separación por sombra entre filas. "coplanar" o un texto con "anclada" quitan el lastre de la carga sobre la losa |
| `inclinacion_deg` | **Obligatorio.** Inclinación de los módulos. Con `sistema: platinas`, 10: otro valor da ERROR |
| `azimut_deg` | **Obligatorio.** Hacia dónde miran: 0 norte, 90 oriente, 180 sur, 270 occidente |
| `modulos_en_profundidad` | Módulos por mesa en el sentido de la pendiente (1); 2 = "2V" |
| `orientacion_modulo` | vertical (retrato) u horizontal (paisaje) ("vertical") |
| `separacion_entre_modulos_m` | (0.02) |
| `peso_kg_por_modulo` | Peso de la estructura por módulo, del proveedor (5 en mesas lastradas o ancladas, 3 en coplanar: valores típicos que quedan como supuesto) |
| `lastre_kg_por_modulo` | Lastre por módulo, del cálculo de viento del proveedor. Sin él: con rieles, 25 indicativos; con platinas, un bloque por platina; en coplanar o anclada, 0. Con rieles, los bloques se redondean hacia arriba, al menos uno bajo cada pata. Con platinas manda el mayor entre los bloques (uno por platina × `lastre_bloque_kg`) y este valor × los módulos. La carga sobre la losa usa ese lastre |
| `montaje_cubierta` | coplanar sobre lámina trapezoidal o panel sándwich: `auto` (el de la plantilla para lámina o panel) arma los seis montajes con las mismas reglas y, entre los que dan el 95 % o más de la energía del mejor (`MONTAJE_ENERGIA_MIN_FRAC`, criterio del motor), elige el de menos perforaciones (si empatan, el de más energía), con un AVISO si uno con menos perforaciones quedó fuera por la energía y otro si el elegido da más de 2 % menos energía que el mejor. O uno a la fuerza: `minirriel_horizontal` (A: módulo horizontal, minirriel a lo largo de una cresta), `minirriel_vertical` (A′: módulo vertical, minirriel atravesado sobre dos crestas), `riel_en_l` (B: módulo vertical, riel largo sobre soportes en L en la cresta), `riel_a_correas` (C: módulo horizontal, dos rieles por columna que bajan por la pendiente, con un soporte en cada correa; cada bloque de filas se corre por la pendiente hasta que sus rieles caben en las correas, con voladizo de hasta 0,4 m y la mitad del vano; el pasillo absorbe la diferencia, nunca menos que el de los criterios; si no cabe, el bloque prueba con menos filas o no se usa) o `riel_a_correas_continuo` (C continuo: la disposición de A, con una sola cuadrícula de columnas por plano, y el riel de cada columna continuo de un bloque al siguiente a través del pasillo, con un soporte en cada correa; donde el riel no cabe, la columna pierde los módulos de la punta) o `riel_sobre_correas` (D: módulo vertical, dos rieles horizontales por fila, cada uno sobre una correa, con soportes en L en la cresta, sobre la línea de la correa, y un tornillo largo o espárrago que atraviesa la cubierta hasta ella; la fila va sobre las correas k y k + n, con el menor n y el menor corrimiento δ del riel frente al tornillo que dejan la pinza en `modulo.zona_sujecion_m`; las filas van de abajo arriba sin compartir correas, y el hueco que queda entre ellas sirve de pasillo si mide `ancho_pasillo_m` o más; a lo largo del riel, los soportes de B). C, C continuo y D necesitan `edificio.separacion_correas_m`; si ninguna geometría deja la pinza de D en la zona, D va en la comparación con la razón, y pedirlo es un ERROR; ningún riel cruza la cumbrera ni se prolonga hasta otra correa, y ningún soporte va a menos de 0,3 m de la canal o del caballete. Fija `orientacion_modulo` y `soporte`. Otro valor da ERROR. Sin el campo, `soporte` y `orientacion_modulo` se respetan como antes, con la comparación y un AVISO si otro lleva menos perforaciones. En panel sándwich, siempre un AVISO: confirmar con el fabricante del panel |
| `tornillos_por_pieza` | tornillos por minirriel o por soporte, de la ficha del fabricante de la fijación; cada uno es una perforación. Un entero (0 o más) para el montaje del diseño, o uno por montaje: `{minirriel_horizontal: 2, riel_a_correas: 1}` (con `auto`, un solo número da ERROR). Sin él, el de `fabricante_fijacion` o el supuesto: A, 4 en panel sándwich (Kingspan, Esdec) y 2 en lámina (Renusol, Sunfer 61H); A′ y B, 4 (K2, Sunfer 05V, Esdec; S-5!, Schletter); C, 1 (Sunfer S01.1 y 03V); D, 1 (Sunfer 03V, L a la correa con un tornillo M8 y junta EPDM, y espárragos de Schletter). Fuentes: los manuales y las fichas de esos fabricantes |
| `desfase_riel_correa_m` | montaje D: cuánto puede quedar el eje del riel corrido del eje del tornillo de la L (el tornillo va en su base y el riel en su brazo), en m, 0 o más; de la ficha de la L. Sin él, 0,06 m, como supuesto (la L de las fotos del proveedor): si D lo necesita, la verificación de la zona de sujeción queda SIN VERIFICAR |
| `fabricante_fijacion` | el fabricante de la fijación (un texto, o uno por montaje). Si está en la tabla del motor, da sus tornillos por pieza con su documento: Renusol, Sunfer, Kingspan, Esdec, K2, S-5!, Schletter o Van der Valk. Otro nombre: AVISO, y el supuesto |
| `soporte` | coplanar sobre lámina trapezoidal o panel sándwich (`edificio.cubierta`): `minirriel` (por defecto), `riel` o `correas` (C) y `correas_continuo` (C continuo), o `sobre_correas` (D, con el módulo vertical). Con minirriel y el módulo horizontal (A), dos minirrieles por lado largo del módulo, cada uno en la cresta más cercana; los vecinos que se tocan por su lado largo comparten el suyo: 2·c·(r + 1) en un bloque de r filas y c columnas. Con el módulo vertical (A′), cada minirriel atravesado de una cresta a la siguiente, en los lados largos, a `sujecion_desde_extremo_m` de cada extremo; dos vecinos en la fila lo comparten: 2·r·(c + 1). Con riel, cada soporte en L, en una cresta. Con correas, los rieles bajan por la pendiente y el módulo va horizontal (en vertical, ERROR) |
| `distancia_crestas_m` | paso de la greca de la lámina o del panel sándwich; los minirrieles y los soportes en L van a la cresta más cercana, contada desde el origen del diseño a lo largo de la fila |
| `sistema` | `rieles` (el de la plantilla, y el valor del motor si falta el campo): marcos con rieles a lo largo de la fila, pinzas intermedias y finales. `platinas`: la lastrada de inclinación única de Alurack, solo si el usuario la pide; exige el módulo horizontal, uno solo en la pendiente y 10° (una geometría incoherente da ERROR). Cada módulo va en dos líneas de platinas, a `sujecion_desde_extremo_m` de cada extremo de su lado largo, con cuatro Eclamps atornillados a la platina y sin rieles. En cada línea, las filas se encadenan: platina extremo bajo al frente, una central en cada pasillo (borde alto de una fila y bajo de la siguiente, sobre un mismo bloque) y extremo alto atrás. Un bloque por platina, encima de su pie: la pletina va sobre la losa y el bloque la aprieta. El pasillo entre filas es el de la platina central, `criterios.pasillo_min_entre_filas_m: 0.677`, como en el plano de Alurack: el motor no lo ensancha |
| `fabricante` | Fabricante de la estructura; sale en las notas de PL-07 |
| `largo_riel_m` | Con rieles: barra comercial del riel, para contar barras y uniones (6.0) |
| `vano_max_m` | Con rieles: vano máximo entre apoyos a lo largo del riel, del fabricante (2.0). Con riel en L sobre lámina o panel, sin el dato, 1,2 m en la zona general y 0,9 m en la franja de borde de la cubierta (la «a» de ASCE 7: el 10 % de la menor dimensión o 0,4 veces la altura, no menos de 0,9 m), a un múltiplo del paso de la greca; voladizo hasta 0,4 m y la mitad del vano (Schletter, Clenergy) |
| `voladizo_riel_m` | Con rieles: riel que sigue después del último apoyo; se limita al 40 % del vano (0.30) |
| `lastre_bloque_kg` | Peso de cada bloque de lastre (22 con rieles, baldosa de concreto de 40 × 40 × 6 cm; 25 con platinas, bloque de 33 × 33 × 10 cm) |

### Una estructura para cada cubierta

Las platinas y cualquier lastre van solo sobre losa de concreto: con `edificio.cubierta` distinta de `losa de concreto`, el motor da ERROR. Una cubierta metálica, de panel sándwich, de teja o de fibrocemento va coplanar, fijada a la cubierta y sin lastre, aunque casi no tenga pendiente (ver `croquis_a_yaml.md`, sección 8). La plantilla trae la primera columna; para otra, cambia y borra las líneas así:

| Línea del YAML | Losa de concreto plana, lastrada genérica con rieles (la de la plantilla) | Losa de concreto, con platinas (Alurack, si el usuario la pide) | Metálica, sándwich, teja o fibrocemento: coplanar |
|---|---|---|---|
| `estructura.tipo` | `mesas fijas` | `mesas fijas` | `coplanar` (en sándwich, `coplanar sobre panel sándwich`) |
| `estructura.sistema` | `rieles` | `platinas` | `rieles` |
| `edificio.cubierta` | `losa de concreto` (o sin el campo) | igual | `metalica`, `panel sandwich`, `teja` o `fibrocemento` |
| `estructura.soporte` y `distancia_crestas_m` | — | — | en lámina o panel sándwich: `montaje_cubierta: auto` (o `soporte`: `minirriel`, `riel` o `correas`), y el paso de la greca |
| `estructura.inclinacion_deg` | `10`, o la pedida | `10`, fija | la pendiente de la cubierta |
| `estructura.azimut_deg` | `180`, o perpendicular a los muros | igual | hacia donde cae el agua |
| `estructura.orientacion_modulo` | `horizontal` (`vertical` en mesas 2V) | `horizontal` | `vertical`; en lámina o panel, la fija `montaje_cubierta` |
| `estructura.modulos_en_profundidad` | `1` (`2` en mesas 2V) | `1` | `1` |
| `estructura.fabricante` | `Lastrada genérica con rieles`, con su `SUPUESTO`; el del proveedor, si se sabe | `Alurack` | el de la fijación, si se sabe; si no, borra la línea de la lastrada genérica con su `SUPUESTO` |
| `estructura.lastre_bloque_kg` | sin el campo (22) o el del proveedor | `25` | sin el campo |
| `estructura.lastre_kg_por_modulo` | el del proveedor, si lo da | el del proveedor, si lo da | sin el campo: sin lastre |
| `# SUPUESTO: confirmar con Alurack que sus platinas sirven para este módulo` | — | agrégalo solo con un módulo que no sea de 2382 × 1134 mm | — |
| `criterios.pasillo_min_entre_filas_m` | `0.5` | `0.677` | `0.02` |
| `edificio.altura_estructura_m` | `0.3` | `0.15` | `0.1` |
| `produccion.modelo_temperatura` | `open_rack_glass_polymer` (vidrio-vidrio: `open_rack_glass_glass`) | igual | bórralo: el motor usa `close_mount_glass_glass` y lo anota como supuesto (o escríbelo con su `# SUPUESTO`) |
| `sombras` | como en la plantilla | igual | con `sitio.faldones` (uno o más), como en la plantilla: se calculan sobre el plano de cada faldón; sin ellos, `{ubicar_modulos: false, usar_en_produccion: false}` y un porcentaje en `produccion.perdidas_pct.sombras` |
| Otro supuesto | — | — | `# SUPUESTO: fijación típica; la define el fabricante de la fijación para este panel` |

La primera columna es la predeterminada en todos los países: si el usuario no dice qué estructura usa, va la lastrada genérica con rieles, con `orientacion_modulo: horizontal`, `modulos_en_profundidad: 1`, `inclinacion_deg: 10` y `pasillo_min_entre_filas_m: 0.5`, y en `fabricante` el comentario `# SUPUESTO: estructura lastrada genérica con valores típicos; confirmar con el proveedor local`. Las platinas de Alurack van solo si el usuario las pide.

## 6. criterios

| Campo | Qué es |
|---|---|
| `norma` | No hace falta: la Skill verifica con el NEC 2023 en todos los países. Solo admite el NEC 2023 («nec», «NEC 2023», «nec2023», «NEC-2023» o «NFPA 70»); otra norma o edición («NEC 2017», «NEC 2020», «NEC 2026» o la de un país) da ERROR: «la Skill verifica con el NEC 2023; quita criterios.norma». La IEC 60364-7-712 todavía no está |
| `objetivo_kwp` | Potencia meta; null llena el área disponible |
| `sin_sombra_desde`, `sin_sombra_hasta` | Horario sin sombra entre filas todo el año ("09:00", "15:00") |
| `pasillo_min_entre_filas_m` | Espacio libre mínimo entre filas (0). Con `sombras.ubicar_modulos`, el motor puede dejarlo más ancho si así cabe el mismo número de módulos con menos sombra; con platinas, no: el pasillo es este valor, 0.677. El espacio real sale en el resumen |
| `pasillo_cada_n_filas`, `ancho_pasillo_m` | Pasillo más ancho cada n filas (0 = ninguno). En coplanar fuera de una losa, si faltan, un pasillo de mantenimiento de 0.6 m cada 4 filas, como supuesto del motor (sobre los módulos no se camina); escritos, también con 0, se respetan. En coplanar las filas van a la junta, sin ensancharla por el mapa de sombras |
| `pasillo_cada_m` | el largo máximo de un bloque de filas seguidas a lo largo de la pendiente, en metros: n filas de largo l con la junta j caben si n·l + (n − 1)·j ≤ este valor. El mismo criterio vale con el módulo horizontal o vertical (4,6 m: 4 filas de 1,134 m o 2 de 2,278 m). En lugar de `pasillo_cada_n_filas` (los dos dan ERROR). La comparación de montajes usa el mismo largo en todos: este o el de las `pasillo_cada_n_filas` del diseño |
| `filas_max_sin_pasillo` | filas de módulos seguidas, separadas solo por la junta, que se aceptan sin un pasillo (4). En coplanar, la verificación «Acceso para mantenimiento» sale en ADVERTENCIA si un bloque pasa de este número, y dice qué `pasillo_cada_n_filas` lo arregla |
| `alinear_columnas` | true alinea las filas por bloque: las filas seguidas a la junta de cada bloque (entre pasillos, franjas y zonas libres) van en una sola cuadrícula de columnas, x0 + k × paso, con el x0 de su bloque; dos bloques pueden tener x0 distintos, porque entre ellos no se comparte ningún minirriel. Una casilla se usa si cabe entera en el área útil, y la fila no se corre junto a los obstáculos. El x0 de cada bloque se prueba cada 5 cm: el de más módulos y, entre empates, el de menos pérdida en el mapa de sombras. Por defecto true en coplanar sobre lámina o panel sándwich (los minirrieles se comparten entre filas solo si sus módulos quedan a la misma x, y en obra se replantea una sola cuadrícula) y false en los demás casos. El resumen dice cuántas posiciones cuesta frente a las filas sin alinear |
| `relacion_dc_ac_min`, `relacion_dc_ac_max` | **Obligatorios.** Rango de la relación DC/AC |
| `temp_min_ambiente_c` | **Obligatorio.** Para la Voc máxima del string |
| `temp_max_celda_c` | **Obligatorio.** Para la Vmp mínima del string |
| `tension_max_sistema_v` | **Obligatorio.** Límite de tensión DC de la instalación. Manda sobre la del inversor y la del módulo cuando es menor; 690.7 lo limita además a 1000 V, o a 600 V con `edificio.uso` vivienda unifamiliar o bifamiliar |
| `temp_max_ambiente_c` | Máxima ambiente para la ampacidad de los cables DC (Tabla 310.15(B)(1)(1)); sin ella, 35 °C como supuesto anotado |
| `factor_isc` | (1.25), 690.8(A)(1) |
| `caida_tension_dc_max_pct`, `caida_tension_ac_max_pct` | **Obligatorios.** Límites de caída de tensión |
| `modulos_por_string` | Número o `auto`: entre el máximo que cumple las tensiones y hasta tres módulos menos, la longitud que deja menos posiciones vacías (a igualdad, la más larga). En una cubierta pequeña, donde no caben strings de esas longitudes, baja hasta el mínimo que admite la ventana MPPT |
| `numero_inversores` | Número (al menos 1 y no más que los strings; si no, ERROR) o `auto`. Con `auto`, el motor parte del menor número de inversores que recibe todos los strings (por sus entradas, la corriente por MPPT y `pdc_max_recomendada_kwp`) y, desde ahí, toma el que deja la relación DC/AC dentro del rango y más cerca de su centro; si ninguno queda en el rango, toma el más cercano y la verificación sale en FALLA. Con un número fijo que no alcanza para todos los strings, se instalan los que caben y el resto queda libre (lo dice una nota del resumen) |

## 7. electrico

| Campo | Qué es |
|---|---|
| `ubicacion_inversores` | **Obligatorio**, salvo con `salida_cubierta`. `[x, y]` de los inversores en la cubierta; mide los recorridos DC |
| `salida_cubierta` | inversores fuera de la cubierta. `[x, y]` del punto de la cubierta por donde salen los cables DC (un ducto, el borde o un shaft). Cada string se mide hasta ahí y suma la bajada, ida y vuelta; los planos dibujan la salida y no los inversores; salen la cubierta de sombra de los inversores y su pendiente, y entra la tubería metálica de la bajada |
| `bajada_dc_m` | Con `salida_cubierta`, **obligatorio**: longitud (vertical y horizontal) desde la salida hasta los inversores. La ampacidad de la bajada se verifica con los conductores de su tubo más cargado, a la temperatura ambiente |
| `tubos_dc` | `por_inversor` (por defecto, lo usual en obra: un tubo por inversor con sus strings) o `uno` (todos los strings en un tubo). Vale para los tramos de la ruta DC en tubería que comparten varios inversores (sin bandejas: cada inversor en su tubo, con el tamaño por su llenado; el cuadro de PL-08 lo dice, «EMT 2" × 4») y para la bajada. Decide el agrupamiento (la ampacidad se verifica en el tubo más cargado), la tubería y sus cantidades. Con bandejas no cambia nada. Otro valor da ERROR |
| `agrupacion_strings` | cómo se agrupan los módulos en strings. `auto` (por defecto) arma las dos, prueba con la ruta completa las combinaciones de faldones (con dos, las cuatro; con más, de a uno) y queda la de menos costo: el cable DC (de los extremos al inversor por la ruta, más los puentes), más 1 m por cada par MC4 y 3 m por cada cruce protegido (SUPUESTO); nunca más cable ni más tubería DC ponderada por su diámetro (metros × diámetro nominal en pulgadas, SUPUESTO: el costo del tubo crece con el diámetro) que `en_orden`, sin cargar más el tubo más cargado ni agrandar la sección DC. Un string puede alargarse mientras la caída del peor string siga dentro de `criterios.caida_tension_dc_max_pct` (y la Vmp en caliente sobre el mínimo del MPPT). Por bloques no pasa puentes ni uniones sobre módulos de otro string, no cruza las uniones de dos strings y deja cada string en dos fragmentos como mucho, sin ninguno encerrado; un faldón que no lo logra queda en orden. `en_orden`: la de siempre, una serpiente por filas enteras cortada cada n módulos. `por_bloques`: cada string dentro de su banda (las columnas entre dos translúcidas, obstáculos o cortes de fila), en U por un par de filas o en serpiente por varias, cruzando un pasillo antes que una translúcida, con el + y el − juntos y del lado del troncal; si da más cable que en orden, AVISO. No cambian los módulos por string, el número de strings, las posiciones usadas, los strings por inversor y por MPPT ni los faldones. La comparación, con la tubería DC de cada una en metros por diámetro y ponderada (m·pulg), va en PL-12, la memoria (6.7), el Excel y `resumen.json` (conexionado.agrupacion). Otro valor da ERROR |
| `conexionado_strings` | `auto` (por defecto) elige en cada string el método de menos cable DC (de los extremos al inversor por la ruta, más los puentes), nunca más que uno tras otro; si la diferencia no paga 1 m por cada par MC4 de más, gana el de menos MC4. O uno fijo: `uno_tras_otro`, `salto_de_rana` (1 → 3 → 5 … → 6 → 4 → 2, en una sola línea de módulos) o `en_u` (ida por una línea y vuelta por la otra, si el string ocupa dos). Un método fijo que lleva puentes: AVISO; uno que no aplica a algún string: AVISO (esos van uno tras otro); a ninguno: ERROR. Otro valor da ERROR |
| `salida_ac` | con los inversores en la cubierta: `[x, y]` del punto de la cubierta por donde baja el alimentador AC. PL-09 dibuja su ruta por los corredores libres; sin él, la bajada se supone junto al tablero FV. Fuera de la cubierta da ERROR |
| `ubicacion_inversores_texto` | Con `salida_cubierta`: dónde van los inversores, en palabras («cuarto eléctrico del primer piso»); sale en los planos, el unifilar y la ficha |
| `bandejas` | Recorridos de bandeja `[[x, y], ...]`. Se dibujan y miden el cable DC: de cada extremo del string a la bandeja en L por la fila, por la bandeja (camino más corto, con sus cruces) y al inversor. El tramo más cargado da los conductores agrupados. Sin bandejas, el motor propone la ruta por los corredores libres: cada string sale de su + y de su − por debajo de su fila hasta su extremo y de ahí, por el camino libre más corto, al troncal, sin pasar por la holgura de seguridad de las claraboyas y translúcidas (salvo que no haya otro camino, con una nota) y por fuera de los pasos de bomberos, que cruza solo donde hace falta; la red, en árbol, se parte en tramos (PL-08) y su trazado va a `resumen.json` (`ruta_dc_propuesta`), para copiarlo aquí y ajustarlo |
| `factor_recorrido` | Solo si el motor no encuentra una ruta libre (AVISO): sobre la distancia en L de cada extremo del string al destino (1.15) |
| `holgura_cable` | Sobre la ruta por la bandeja o por la ruta que propone el motor, por conexiones y bajadas (1.05, supuesto anotado si falta) |
| `canalizacion_dc` | `tuberia` o `bandeja` (bandeja si hay `bandejas`). En bandeja, la Tabla 310.17 × 0,65 × la corrección por temperatura, sin agrupamiento (690.31(C)(2): los factores de 1/0 de 392.80(A)(2)). En tubería, cada tramo de la ruta va en el tamaño por llenado (capítulo 9, Tabla 1: 40 % con más de dos conductores), con su tierra de equipos, y su agrupamiento es el de los conductores que de verdad lleva. Las cantidades piden soportes cada 300 mm (12 in) y amarres cada 1,4 m (54 in) en bandeja (690.31(C)(2)), y soportes del cable expuesto en el arreglo cada 600 mm (24 in) si es de 8 AWG o menos, o cada 1,4 m (54 in) si es mayor (690.31(C)(1)) |
| `bandeja_dc_una_capa` | true: cables en una capa, separados un diámetro: la tabla al aire (310.17), sin ajuste por agrupamiento ni el factor de 0,65 (criterio del motor; confirmar con el diseñador) |
| `altura_canalizacion_dc_m` | Altura de la canalización DC sobre la cubierta: suma 33 °C a menos de 0,019 m (310.15(B)(2)). Sin ella se supone a esa altura o más |
| `temperatura_terminales_dc_c` | 60, 75 o 90: columna de la tabla de ampacidades (310.16) por los terminales DC (110.14(C)) (60) |
| `apagado_rapido` | 690.12: true OK y sus rótulos de 690.12(D) en PL-11 (el del sistema, con el título de 3/8 in o más y con contraste, y el del interruptor, reflectivo, blanco sobre rojo); sin el campo, SIN VERIFICAR y los rótulos «si se instala». false da FALLA: el NEC 2023 lo exige en sistemas sobre o en edificios (un PVHCS listado o 80 V en 30 s dentro del arreglo, 690.12(B)(2)) |
| `apagado_rapido_equipo` | Texto del equipo; con «optimizador», uno por módulo en las cantidades |
| `secciones_dc_mm2` | Fuera de EE. UU.: secciones de cable solar (H1Z2Z2-K, EN 50618 / IEC 62930) permitidas, en una lista no vacía; se elige la menor que cumple la caída y la ampacidad ([4, 6, 10]). Los planos dicen la sección y, al lado, el AWG con que se calculó la ampacidad («10 mm² (≈ 8 AWG para la ampacidad)») |
| `calibres_dc_awg` | solo en EE. UU.: calibres AWG del PV Wire (UL 4703, 2000 V) permitidos, de 12, 10, 8 y 6 ([10, 8, 6] por defecto); la caída usa la resistencia del capítulo 9, Tabla 8, y el llenado el diámetro del PV Wire. En EE. UU., con solo `secciones_dc_mm2`, AVISO: se toma el AWG de sección igual o menor de cada una. Otro valor da ERROR |
| `longitud_inversor_tablero_fv_m` | Ramal AC por inversor (5) |
| `longitud_alimentador_m` | Tablero FV → punto de conexión (30) |
| `punto_conexion` | Texto para el unifilar |
| `resistividad_cu_ohm_mm2_m` | (0.0217, cobre a 75 °C) |
| `factor_potencia` | (1.0) |
| `paralelos_max_alimentador` | Conductores en paralelo por fase en el alimentador (4) |
| `neutro` | true: el inversor trabaja en trifásico de 4 hilos y el neutro se dibuja y se cuantifica; false: 3 hilos; sin el campo queda una advertencia "por definir". Se decide con el sistema de puesta a tierra del TGBT |
| `temperatura_terminales_c` | 75 solo si inversor e interruptores están certificados para 75 °C; si falta, los circuitos de 100 A o menos usan la columna de 60 °C (110.14(C)) |
| `altura_canalizacion_ac_m` | Altura de la canalización del ramal AC (inversor → tablero FV, en la cubierta) sobre ella: suma 33 °C a su temperatura a menos de 0,019 m (310.15(B)(2)). Sin ella se supone a esa altura o más, y queda en los supuestos |
| `temp_ambiente_alimentador_c` | Temperatura ambiente donde va el alimentador (tablero FV → punto de conexión); sin ella, la máxima ambiente (`criterios.temp_max_ambiente_c`), que es lo prudente. Si el alimentador va al sol junto al techo, ponerla con los 33 °C sumados |
| `factor_ajuste_ampacidad` | Factor manual de los conductores AC: reemplaza al que calcula el motor (corrección por temperatura × ajuste por agrupamiento) en el ramal y el alimentador, y la nota de la verificación lo dice. Se aplica a la columna de 90 °C (sección 2 de `sombras_y_verificaciones.md`); sin él, el automático |
| `tuberia` | EMT o PVC, para el diámetro de las tuberías por llenado ("EMT") |
| `tierra_arreglo` | Calibre del cobre de la equipotencialización de marcos y estructuras (estañado y en clips al aire, sin tocar la lámina ni el aluminio, con bornes UL 467 / UL 2703; desnudo dentro de la tubería), que va también como tierra de equipos con los conductores DC por la ruta ("6 AWG"; PL-10 la compara con el mínimo de 250.122 por la protección supuesta de 690.9(B), 690.45) |
| `icc_tgbt_ka` | Corriente de cortocircuito en el TGBT; con ella se calcula la del tablero FV y la capacidad de interrupción (Icu) de los interruptores. Sin ella, los planos dicen "Icu según Icc" |
| `tgbt_barraje_a`, `tgbt_principal_a` | Barraje e interruptor principal del TGBT; con ambos se verifica que el principal no pase del barraje y la regla del 120 % (705.12(B)(2)): 1,25 × la corriente de salida de los inversores (`iac_max_a`) + el principal ≤ 1,2 × el barraje. Sin ellos, SIN VERIFICAR |

## 8. conexion

*Informativa*: el motor no la usa. Operador de red, esquema (por ejemplo, autogeneración con entrega de excedentes, según la regulación local), transformador, medidor.

## 9. produccion

| Campo | Qué es |
|---|---|
| `fuente_clima` | *Informativo*: el clima es siempre el año típico de PVGIS, que se descarga a `datos/` |
| `albedo` | (0.2) |
| `modelo_temperatura` | En estructura abierta, open_rack_glass_polymer (por defecto) u open_rack_glass_glass (módulo vidrio-vidrio). En coplanar, cerca de la cubierta, close_mount_glass_glass: es el que usa el motor si falta el campo, con el supuesto anotado (pvlib no trae uno para un módulo vidrio-lámina montado cerca). insulated_back_glass_polymer es para un módulo con la cara trasera aislada, integrado a la cubierta, no para coplanar |
| `perdidas_pct` | `suciedad`, `sombras`, `desajuste`, `cableado`, `conexiones`, `degradacion_inicial`, `disponibilidad`, `nieve`, `tolerancia_placa`, `envejecimiento` (todas en %, 0 si faltan). `sombras` se reemplaza por la calculada cuando `sombras.usar_en_produccion` es true. `estructura_trasera` (5, supuesto): con un módulo bifacial en mesas, la sombra de la estructura sobre la cara trasera; no entra en la cadena de PVWatts, sino en la luz trasera |
| `perdidas_pct.suciedad` | Tres formas: un número (3.0, el de la plantilla), igual todo el año; una lista de 12 valores, de enero a diciembre, que se aplican mes a mes; o `lluvia`: el perfil mensual sale del modelo de Kimber (pvlib) con la lluvia diaria de NASA POWER (PRECTOTCORR, 2005-2023, sin clave, guardada en `datos/` como el clima), promediada por mes del calendario y ponderada por la radiación de cada día. Sin internet: AVISO y 3 % todo el año. El perfil que se usó va a la memoria (tabla mensual) y al json; en la tabla de pérdidas, su promedio ponderado por la irradiación |
| `suciedad_tasa_dia_pct`, `suciedad_umbral_lluvia_mm`, `suciedad_dias_gracia`, `suciedad_residual_pct`, `suciedad_piso_pct` | Solo con `suciedad: lluvia`. La pérdida que suma cada día sin lluvia (0.05 %/día, la medida en California por Mejia y Kleissl, UCSD 2010), la lluvia del día que limpia (6 mm), los días después de la lluvia sin ensuciar (0), la pérdida que queda después de limpiar (0.5 %) y un piso mensual (0.5 %), porque Kimber subestima el trópico: no ve la franja de suciedad junto al marco |
| `lavados` | Solo con `suciedad: lluvia`: fechas de lavado de los módulos, `["07-01"]` (MM-DD), que se repiten cada año. Cada lavado limpia como una lluvia |
| `albedo_cubierta` | Módulo bifacial en mesas: albedo de la cubierta bajo el arreglo, el que ve la cara trasera. Si falta, el típico de `edificio.acabado_cubierta`; sin ninguno, 0.25 (concreto) como supuesto. No es `albedo`, el del suelo lejano de la cara frontal, que no cambia |
| `incertidumbre_recurso_pct`, `incertidumbre_modelo_pct` | Del P90: la incertidumbre del recurso solar (5) y la del modelo (4), supuestos típicos que se anotan. Con la variación entre años del sitio (PVGIS 5.3, PVcalc, guardada en `datos/`), dan los P90 a 1 y a 10 años: σ_N = √(σ recurso² + σ modelo² + CV²/N), P90 = P50 × (1 − 1,282 × σ_N). Son estimaciones, nunca bancables |
| `temp_media_anual_c` | Media anual de la estación más cercana (del servicio meteorológico del país; en Colombia, la normal del IDEAM): la temperatura de cada hora del año típico se desplaza para que su media sea esta. El desfase sale en el resumen y en la ficha |
| `degradacion_anual_pct`, `vida_util_anos` | Degradación lineal de la ficha y vida útil (25): el resumen agrega la energía promedio de la vida útil. La energía principal es la del primer año |

## 10. sombras

| Campo | Qué es |
|---|---|
| `calcular` | (true) carta solar, mapa, estudio y pérdida por módulo |
| `ubicar_modulos` | (true) filas y strings donde hay menos sombra; con rieles, también pasillos más anchos |
| `usar_en_produccion` | (true) la pérdida calculada reemplaza `perdidas_pct.sombras` |
| `resolucion_m` | Malla del mapa (0.5) |
| `altura_baranda_m` | (1.1) |
| `transmitancia_baranda` | Luz que deja pasar una baranda en su sombra (0.7) |
| `perdida_max_modulo_pct` | Aviso si un módulo pierde más (10). Con `ubicar_modulos`, una posición que pierde más no lleva módulo: queda libre (como la zona disponible del plano), el cableado se repite sin ella y el resumen dice cuántas y dónde |

`sombras: false` desactiva todo el análisis. Con `--sin-produccion` tampoco se calcula.

## 11. edificio

Para el modelo 3D y las sombras: `pisos` (3) y `altura_piso_m` (3.5), solo para el modelo 3D y las vistas; `antepecho_altura_m` (1.0; 0 si no hay antepecho; fuera de una losa, sin el dato, sin antepecho); `altura_estructura_m`, el borde bajo de los módulos sobre la losa, por debajo del marco (0.15 con `estructura.sistema: platinas`, que con un marco de 30 mm deja el borde a 180 mm por arriba, como en el plano de Alurack; 0.3 con rieles; en coplanar, pon 0.1).

Tipo de cubierta: `cubierta`, uno de `losa de concreto`, `metalica`, `panel sandwich`, `teja` o `fibrocemento` (sin tildes ni mayúsculas; acepta variantes como «panel sándwich» o «lámina»). Si falta, se deduce de `estructura.tipo`: si dice «sándwich», panel sándwich; si no, losa de concreto. Fuera de una losa, las platinas y el lastre dan ERROR, y los textos de la carga y la estructura dicen «cubierta». En lámina o panel sándwich, además: `nucleo_panel` (texto: EPS, PUR, PIR, lana de roca, y su espesor), `espesor_chapa_mm`, `separacion_correas_m` (en la pendiente; los soportes del montaje C van en cada correa; en D, cada riel sobre una) y `primera_correa_m` (de la canal a la primera correa, en la pendiente; sin ella, en la canal, como supuesto, con un AVISO: la disposición de C y la de D dependen de dónde estén las correas, y PL-07 pide medirla en obra, y la nota del cuadro de comparación da los módulos de cada C con la primera a 0, 0,375, 0,75 y 1,125 m); con ellos, los pendientes dicen qué confirmar (la chapa y las correas, la fijación aprobada por el fabricante del panel y el núcleo ante el fuego).

Opcional: `carga_admisible_kg_m2`, la carga muerta adicional que admite la losa (o la cubierta) según el ingeniero estructural. Si está, se verifica contra ella el promedio de la carga del sistema FV en el área del arreglo, con los pasillos entre filas (FALLA si la supera); la carga bajo las mesas, la local, va en la nota y en los pendientes para el estructural. Si no está, queda SIN VERIFICAR y en los pendientes.

Opcional para la producción: `acabado_cubierta` (texto), el acabado de la cubierta bajo un arreglo bifacial en mesas, que da el albedo de la cara trasera si falta `produccion.albedo_cubierta`. Valores típicos (IEA PVPS T13-14:2021, Levinson y Akbari 2002, CARB): concreto 0,25; membrana blanca 0,65 (envejecida); grava oscura 0,12 y grava blanca 0,35; lámina 0,35 y lámina blanca 0,60; asfalto 0,18 (envejecido). Si el texto nombra dos materiales, va el de menor albedo; si no nombra ninguno de estos, 0,25 con un AVISO.

Trabajo en alturas: sin un antepecho de 1,0 m o más (`antepecho_altura_m`), los pendientes piden protección contra caídas para el montaje y el mantenimiento (línea de vida o puntos de anclaje), con la norma de trabajo en alturas del país; con claraboyas o translúcidas (por su `tipo` o su nombre), en cualquier cubierta, protección anticaída sobre cada una o una barrera, señalizarlas y que nadie las pise. En lámina o panel, con `espesor_chapa_mm` de 0,5 o menos, el pendiente del arranque del tornillo; y siempre el de las perforaciones de la cubierta (con arandela EPDM y una prueba de estanqueidad). En panel sándwich, el del núcleo suma pedir los requisitos de la aseguradora para FV en cubierta.

Opcionales para la norma: `uso` (texto; «vivienda unifamiliar» o «vivienda bifamiliar» limitan la tensión DC a 600 V, 690.7) y `pararrayos` (true, o un obstáculo de tipo pararrayos: DPS de AC tipo 1 en el TGBT y la nota de la distancia de separación al arreglo; con el NEC 2023, también el pendiente de coordinar con la protección contra rayos, NFPA 780; los DPS del capítulo 12 de la NFPA 780 y, en PL-15, la zona de la esfera de 45 m sobre el arreglo, que se verifica si los mástiles van como obstáculos de tipo pararrayos con `altura_m`: ver la sección 14). Con el NEC 2023, «vivienda unifamiliar» o «bifamiliar» también decide los pasos de bomberos de la IRC en lugar de los de la IFC 1205.3 (ver `sitio.pasos_bomberos`).

## 12. rotulo

Datos del rótulo de los planos A3 y del encabezado de la ficha resumen. Sin `empresa` ni `logo`, manda la marca de la Skill (`assets/marca/marca.yaml`): su membrete y su logotipo, si los trae, o el emblema neutro. Los planos conservan siempre su estilo neutro.

| Campo | Qué es |
|---|---|
| `empresa` | Quien elabora el prediseño. Su nombre va en el rótulo y en la ficha, y el logotipo de la marca de la Skill deja de salir. Sin ella, el rótulo dice "Prediseño fotovoltaico" |
| `logo` | Logo en PNG: una ruta del proyecto (`fichas/logo.png`) o el nombre de un archivo de `assets/` de la Skill. Un logo horizontal (un nombre) ocupa una casilla ancha; uno compacto, la casilla cuadrada. Sin logo y sin `empresa`, va el de la marca de la Skill, si trae uno. Con `logo: ninguno`, o con `empresa` y sin logo, la casilla lleva un emblema neutro (un módulo y el sol) |
| `logo_fondo` | Color de la casilla detrás del logo, para logos blancos, entre comillas |
| `color` | Color de la barra de acento del rótulo y del emblema, entre comillas ("#1F4E78"). En la ficha reemplaza el acento de la marca: barras de los indicadores, filete del encabezado y gráfica |
| `codigo` | Prefijo de los códigos de plano: `ABC-CALI` da `ABC-CALI-FV-PL-01`. Sin él, se arma con las primeras palabras del nombre del proyecto |
| `elaboro`, `reviso`, `aprobo` | Nombres de las casillas de firma; vacías quedan para firmar a mano |
| `matricula` | Matrícula o licencia profesional de quien revisa (sale como "M.P. …") |

Los planos son PL-00 portada e índice, PL-01 implantación, PL-02 strings, PL-03 unifilar, PL-04 mapa de sombras (este solo con producción y sombras), PL-05 detalles, PL-06 vistas 3D, PL-07 estructura de soporte (con su hoja 2, «Detalle de las piezas»: el detalle A, la elevación B y la tabla de piezas; en lámina o panel, con una hoja 3: la comparación de los montajes por sus perforaciones), PL-08 cableado DC, PL-09 cableado AC, tablero FV e interconexión, PL-10 puesta a tierra, PL-11 rótulos, PL-12 cuadros de cables y canalizaciones, PL-13 conexionado de módulos (si no se lee en PL-02), PL-14 comunicaciones y monitoreo y PL-15 protección contra descargas atmosféricas (dos hojas con el sistema diseñado), siempre la última. La revisión del rótulo es una letra por versión (v01 → A), sin I, O ni Q.

## 13. monitoreo

Las comunicaciones y el monitoreo de PL-14: cómo llegan los datos de los inversores y del medidor al router del edificio. Todos los campos son opcionales, y la sección puede faltar: el motor arma la arquitectura con los valores por defecto y los anota como supuestos. Un valor inválido da ERROR.

| Campo | Qué es |
|---|---|
| `arquitectura` | `auto` (por defecto), `registrador` o `dongle`. Con `auto`: con 1 inversor, dongle; con 2 o más, registrador |
| `registrador` | El registrador de datos, en palabras («Huawei SmartLogger3000A»). Sin él, «el del fabricante del inversor» |
| `dongle` | El dongle de comunicación del inversor, en palabras. Sin él, «el del fabricante del inversor» |
| `equipos_max_bus` | Inversores por bus RS-485 que admite el fabricante (20, SUPUESTO; GoodWe 20, Huawei menos de 30, Sungrow 30). Con más inversores, se reparten en buses de igual tamaño (D1a, D1b…), uno por puerto |
| `largo_max_bus_m` | Largo máximo de un bus RS-485 (1000; TIA-485 y las fichas de Huawei, Sungrow y SMA). Un tramo más largo da FALLA: un repetidor, fibra o el registrador más cerca |
| `puertos_rs485` | Puertos RS-485 del registrador (3, SUPUESTO). Si los buses D1 más el del medidor pasan de ellos: ADVERTENCIA, «un registrador con más puertos o dos registradores» |
| `dongle_max_equipos` | Con `dongle` y 2 o más inversores: cuántos equipos admite el dongle del inversor maestro (Huawei: 10). Sin él, ERROR que lo pide; con más inversores, ADVERTENCIA |
| `ubicacion_registrador` | `punto_conexion` (por defecto: interior, junto al TGBT, el medidor y el router) o `tablero_fv`. Con `tablero_fv` y los inversores en la cubierta, un AVISO: el registrador suele ser de interior (IP20), y en la cubierta va dentro de un gabinete con el grado de protección que pida su ficha |
| `medidor` | (true) el medidor del monitoreo, con sus 3 TC en el punto de conexión; con `false`, sin medidor ni tramo D2 |
| `limitar_exportacion` | `true` si el operador de red pide limitar la exportación: una verificación SIN VERIFICAR (el control de potencia, PCS, debe estar listado, UL 1741 PCS CRD o UL 3141; 705.13) y una nota en PL-14. Con `medidor: false`, ERROR: sin medidor no se puede limitar. Sin el campo, no se dice nada |
| `longitud_router_m` | Del registrador (o del inversor con dongle) al router del edificio. Sin él, 20 m (SUPUESTO) y la verificación del Ethernet SIN VERIFICAR |
| `longitud_medidor_m` | Del medidor al registrador (5, SUPUESTO) |

Los tramos de datos son tres. D1, el bus RS-485 en cadena: del registrador al inversor más cercano y de ahí al siguiente más cercano, sin volver atrás (con los inversores juntos en un punto, en orden de número); con dongle y 2 o más inversores, del inversor maestro (INV-1) a los demás. D2, el RS-485 del medidor al registrador, en otro puerto (con dongle, al inversor maestro). D3, el Ethernet al router (con dongle, o WLAN o 4G si el dongle lo usa).

Las longitudes salen del diseño, sin inventar distancias:

- Del registrador al tablero FV: `electrico.longitud_alimentador_m` con el registrador en el punto de conexión (el bus sigue la ruta del alimentador, en su propia tubería); 2 m (SUPUESTO) con el registrador en el tablero FV.
- Del tablero FV al primer inversor: `electrico.longitud_inversor_tablero_fv_m`.
- Entre inversores: con sus cajas dibujadas (un obstáculo de tipo `inversores`), la distancia en L entre sus centros; si van juntos en un punto, 2 m (SUPUESTO).
- D2: `longitud_medidor_m`; con el registrador en el tablero FV, eso más `longitud_alimentador_m`; con dongle, la ruta del inversor maestro al punto de conexión más `longitud_medidor_m`.
- D3: `longitud_router_m`.
- A cada tramo, la holgura de los cables (`electrico.holgura_cable`, la de los cables DC) y 1 m por equipo (SUPUESTO: la entrada al equipo y su reserva).

Se verifican el bus («Bus RS-485: equipos y largo»: FALLA con un tramo de más de `largo_max_bus_m`, ADVERTENCIA si faltan puertos) y el Ethernet («Ethernet al router (90 m)», TIA-568: ADVERTENCIA con más de 90 m de cable; SIN VERIFICAR sin `longitud_router_m`). Los cables de datos van en su propia tubería, separados de la potencia (725.136; 690.31(B)(1)), con el diámetro por llenado (capítulo 9, Tabla 1) y nunca menor de ¾".

```yaml
monitoreo:
  arquitectura: registrador
  registrador: Huawei SmartLogger3000A
  equipos_max_bus: 30
  puertos_rs485: 3
  ubicacion_registrador: punto_conexion
  medidor: true
  longitud_router_m: 15
```

## 14. rayos

La protección contra descargas atmosféricas de PL-15, con la NFPA 780-2026: la evaluación del riesgo (anexo L, informativo) y, si se diseña, las puntas, los conductores, las bajantes, la puesta a tierra, las uniones al arreglo y los DPS del capítulo 12. Todos los campos son opcionales, y la sección puede faltar: sin densidad de rayos la evaluación queda SIN VERIFICAR y no se diseña nada. Un valor inválido da ERROR, y cada valor que pone el motor queda como SUPUESTO en el resumen.

| Campo | Qué es |
|---|---|
| `densidad_rayos` | NG, destellos a tierra por km² y año. Sin ella, la verificación «Riesgo por rayo (NFPA 780, anexo L)» queda SIN VERIFICAR y dice desde qué NG se recomienda la protección. 0 o menos, ERROR |
| `densidad_puntos` | NSG, puntos de impacto a tierra por km² y año, si se tiene: manda sobre `densidad_rayos`. Sin él, NSG = 1,7 × NG (L.2.2, edición 2026). 0 o menos, ERROR |
| `fuente_densidad` | De dónde sale la densidad: una red de detección local o la climatología mundial NASA LIS/OTD (HRFC, 0,5°), que da la densidad total (también la de las nubes) y hay que convertir a NG. Una densidad sin su fuente da un AVISO |
| `ubicacion` | El entorno (CD, L.4.2): `rodeado_mas_altos` (0,25), `rodeado_igual_o_menor` (0,5), `aislado` (1) o `aislado_colina` (2). Sin él, `aislado` (SUPUESTO: el lado conservador) |
| `estructura` y `cubierta` | `metalica`, `no_metalica` o `combustible` (C2, tabla L.5.1.2(a)). Sin ellos, metálicas con lámina o panel y no metálicas con losa, teja o fibrocemento (SUPUESTO) |
| `contenido` | C3: `bajo_valor` (0,5), `estandar` (1), `alto_valor` (2), `excepcional` (3) o `irremplazable` (4). Sin él, `alto_valor` si `edificio.uso` dice bodega, industria, fábrica, almacén o centro de datos; si no, `estandar` (SUPUESTO) |
| `ocupacion` | C4: `desocupada` (0,5), `normal` (1, por defecto) o `dificil_evacuar` (3) |
| `consecuencias` | C5: `ninguna` (1, por defecto), `continuidad` (5) o `ambiental` (10) |
| `disenar` | `auto` (por defecto): diseña si la evaluación da «recomendada» (ND > NC, o una instalación crítica por `edificio.uso`: hospital, colegio, bomberos, policía…) y no hay pararrayos; `si`, siempre (con un pararrayos existente, ERROR); `no`, nunca |
| `altura_punta_m` | La altura de las puntas sobre la cubierta. Sin ella, la menor de 0,61, 0,91, 1,22, 1,52 y 1,83 m (24 a 72 in) con la que la esfera no toca ningún módulo ni la cubierta, con puntas solo en zonas libres; a igual altura, la de menos puntas. Menos que la altura de los módulos más 0,254 m, ERROR (4.5.2.1). Las de más de 0,61 m llevan riostra |
| `material` | `auto` (por defecto: aluminio sobre lámina o panel, cobre sobre losa y teja; SUPUESTO), `aluminio` o `cobre` |
| `fijacion` | `adhesiva` (por defecto: ningún hueco nuevo) o `atornillada`: un tornillo por soporte del conductor y dos por la base de cada punta (SUPUESTO), que se suman a las perforaciones de la cubierta |
| `bajantes` | Lista de puntos [x, y] sobre el perímetro (a 0,5 m o menos del borde; si no, ERROR). Sin ella, en las esquinas y repartidas en los lados largos (SUPUESTO: confirmar puertas y accesos): 2, o una cada 30 m de perímetro si pasa de 76 m (4.8.10) |
| `anillo` | (true) el anillo de cobre que une las varillas, a 0,45 m de profundidad y a 1 m de los muros (SUPUESTO), unido al sistema de puesta a tierra del edificio (4.13, NEC 250.106) |
| `longitud_varilla_m` | Largo de cada varilla (3,0) |

La evaluación: AD es la planta de la cubierta ampliada en 3H con las esquinas redondas (H, la altura del edificio con el antepecho y la cumbrera); ND = NSG · AD · CD · 10⁻⁶ y NC = 1,5 × 10⁻³ / (C2 · C3 · C4 · C5). Con ND ≤ NC, la protección es opcional; con ND > NC, recomendada.

Las puntas se ubican con la esfera rodante de 45 m en 3D (4.7.3), sobre la cubierta, el antepecho y la cara de arriba de cada módulo: primero las que pide la cubierta (perímetro a 0,3 m del borde con una a 0,6 m o menos de cada esquina y cada 6 m o menos, o 7,6 m si suben 0,6 m o más sobre los módulos; cumbreras; 4.6) y después, solo en zonas libres (nunca sobre un módulo, en la holgura de una claraboya, en un paso de bomberos ni sobre la ruta DC), donde la esfera toque. Si ninguna altura alcanza, van en el bastidor, en la junta entre dos módulos (12.3.3), con la ADVERTENCIA de su sombra. La disposición de los módulos no cambia, y la energía incluye la sombra de las puntas.

Se verifican el riesgo («Riesgo por rayo (NFPA 780, anexo L)»), la zona («Zona de protección del arreglo (esfera de 45 m)», con un sistema de rayos: OK sin módulos tocados, ADVERTENCIA con alguno o con las puntas en el bastidor, SIN VERIFICAR con un pararrayos existente sin sus mástiles o sin su altura) y, con el diseño, la distancia de unión («Distancia de unión (4.15.2)», D = l/(6n)·Km: cada cuerpo metálico unido o más lejos que D).

```yaml
rayos:
  densidad_rayos: 5.2      # destellos a tierra por km² y año
  fuente_densidad: red de detección local, promedio 2012-2017
  ubicacion: aislado
  contenido: alto_valor
  disenar: auto
```

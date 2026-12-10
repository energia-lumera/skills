# Datos de entrada

Qué pedir para un prediseño, en qué formato y qué hacer cuando falta algo. La prioridad dice si se puede seguir sin el dato:

- **Imprescindible**: sin él no hay diseño confiable. Pregúntalo.
- **Recomendado**: mejora el resultado. Si falta, supón un valor razonable y márcalo `# SUPUESTO`.
- **Opcional**: el motor tiene un valor por defecto.

## Contenido

1. Para modelar la cubierta
2. Para distribuir los equipos y analizar las sombras
3. Qué tomar de cada ficha técnica, y qué hacer sin ella
4. Qué suponer cuando falta un dato
5. Lo que no se mide

## 1. Para modelar la cubierta

| Dato | Prioridad | Cómo se toma | Formato | Va en |
|---|---|---|---|---|
| Ubicación | Imprescindible | GPS del celular en la cubierta o Google Maps. Si solo dan el lugar (ciudad y barrio, o una dirección), sus coordenadas aproximadas, como supuesto (sección 4) | Latitud y longitud en grados decimales; en América la longitud es negativa (6.2105, -75.5850) | `proyecto.latitud`, `proyecto.longitud` |
| País | Imprescindible | Dedúcelo de la ubicación; si no es claro, pregúntalo | El nombre del país: Colombia, México, Estados Unidos… | `proyecto.pais`. La norma es el NEC 2023 en todos los países (`criterios.norma` no hace falta); el país decide el código estructural que se nombra, la norma de trabajo en alturas y, en EE. UU., los pasos de bomberos (IFC 1205) (`convenciones_yaml.md`, sección 1) |
| Estado o ciudad, su edición del NEC y la autoridad local | Recomendado fuera de Colombia | Preguntarlo: cada estado o ciudad adopta su edición (en EE. UU., unos el NEC 2020, otros el 2023 y otros ya el 2026) y sus enmiendas | El estado o la ciudad, la edición que rige y quién revisa el permiso (AHJ; para los pasos de bomberos, el fire code official) | `proyecto.ubicacion`. La Skill verifica con el NEC 2023: si rige otra edición, decirlo al entregar |
| Pasos de bomberos (EE. UU.) | Recomendado en EE. UU. | Preguntar el uso del edificio, si hay escotillas de acceso o ventilación de humo en la cubierta y si la autoridad local pidió otros anchos o los eximió por escrito | Ubicación y tamaño de cada escotilla o ventilación; el ancho que pida la autoridad, o su exención | `edificio.uso`; obstáculos de `tipo: escotilla` o `ventilacion_humo`; `sitio.pasos_bomberos` (`ifc` por defecto, un número o `ninguno`) |
| Norte | Imprescindible | Brújula del celular junto a un muro largo | Flecha N en el croquis; si los muros no están alineados, el rumbo del muro en grados (0° = norte) | Orientación del `sitio.poligono` (ver `croquis_a_yaml.md`) |
| Contorno y medidas | Imprescindible | Metro o medidor láser: cada lado y una diagonal si no es rectangular | Metros con un decimal; o un polígono de Google Earth (KML/KMZ) o un DXF | `sitio.poligono` o `sitio.archivo` |
| Tipo de cubierta y pendiente | Imprescindible | Inclinómetro del celular y hacia dónde escurre el agua; de qué es la cubierta | Losa de concreto, metálica (lámina trapezoidal o panel sándwich), teja o fibrocemento; pendiente en grados o %, y dirección de caída de cada faldón. Una cubierta metálica o de sándwich va coplanar y sin lastre aunque casi no tenga pendiente (`croquis_a_yaml.md`, sección 8, con los datos que pedir del panel) | `edificio.cubierta`, `estructura.tipo`, `inclinacion_deg`, `azimut_deg`; con dos faldones o más, `sitio.faldones` (cada uno con su contorno en planta, su inclinación y su azimut) |
| Panel sándwich o lámina trapezoidal | Recomendado en esas cubiertas | Ficha del panel, foto del corte o pregunta al dueño; metro para la greca y las correas | Tipo y espesor del panel y de su núcleo (EPS, PUR, PIR o lana de roca), espesor de la chapa superior, distancia entre crestas, separación de las correas, translúcidos, extractores y canales | `edificio.nucleo_panel`, `espesor_chapa_mm`, `separacion_correas_m` (y `primera_correa_m`); `estructura.distancia_crestas_m`, `montaje_cubierta: auto` y, de la ficha de la fijación, `fabricante_fijacion` y `tornillos_por_pieza`; translúcidos y extractores en `sitio.obstaculos` o `zonas_excluidas` |
| Obstáculos: ubicación y tamaño | Imprescindible | Distancia desde una esquina a lo largo de un muro y distancia al muro más cercano; largo × ancho o diámetro; foto | En el croquis, con nombre | `sitio.obstaculos` (`rect`, `circulo`, `poligono`) |
| Altura de los obstáculos | Recomendado | Desde la losa terminada, al pie del elemento, hasta su punto más alto. Si está montado sobre otro, también la altura de su base | Metros con un decimal | `altura_m`, `elevacion_m` |
| Antepecho | Recomendado | Altura desde la losa y espesor del muro perimetral; en una bodega, si no hay (canales en el borde) | Metros; 0 si no hay | `edificio.antepecho_altura_m`, `sitio.antepecho_m`. Sin uno de 1,0 m o más, los pendientes piden protección contra caídas (línea de vida o puntos de anclaje) para el montaje y el mantenimiento |
| Translúcidas y claraboyas | Recomendado | Ubicarlas y medirlas en el croquis; preguntar si tienen malla o rejilla anticaída | Rectángulo de cada una | Obstáculos de `tipo: claraboya` con su `holgura_m` (fuera de una losa, 0,6 m si falta). Los pendientes piden protegerlas, señalizarlas y que nadie las pise |
| Aseguradora | Recomendado en panel sándwich | Preguntar si el edificio tiene aseguradora | Sí o no | Si la tiene, pedir sus requisitos para FV en cubierta (franjas cortafuego, clasificación del núcleo): va en los pendientes |
| Altura del edificio | Opcional | Pisos × altura de un piso, o desde el andén | Pisos y metros | `edificio.pisos`, `edificio.altura_piso_m` |
| Desagües y accesos | Recomendado | Ubicarlos en el croquis: cada sumidero deja libre un círculo de 0,5 m | Puntos y lado de cada puerta | `sitio.sumideros` (con `holgura_sumideros_m`), `puerta` del núcleo |
| Acabado de la cubierta bajo los módulos | Recomendado con un módulo bifacial en mesas | Foto o pregunta: concreto, membrana blanca, grava oscura o blanca, lámina (blanca o sin pintar), asfalto | Texto | `edificio.acabado_cubierta`: da el albedo de la cara trasera. Sin él, 0,25 (concreto) como supuesto |
| Lavados de los módulos | Opcional | Pregunta si se lavarán y cuándo (por ejemplo, a mitad de la temporada seca) | Fechas «MM-DD» | `produccion.lavados`, con `perdidas_pct.suciedad: lluvia` |

## 2. Para distribuir los equipos y analizar las sombras

### Equipos

| Dato | Prioridad | Cómo se toma | Va en |
|---|---|---|---|
| Módulo solar | Imprescindible | Ficha técnica en PDF o, al menos, marca y referencia exactas (ver «Sin la ficha», sección 3); cantidad o potencia objetivo | `modulo` (ver la sección 3); `criterios.objetivo_kwp` si hay una meta |
| Inversor | Imprescindible | Ficha técnica y manual en PDF o, al menos, marca y referencia exactas; cantidad, o que el motor la proponga | `inversor`; `criterios.numero_inversores` (número o `auto`) |
| Estructura | Recomendado | Definición del cliente o del proveedor. Si no la define: sobre losa de concreto plana, en cualquier país, una lastrada genérica con rieles, módulo horizontal a 10°, la de la plantilla, como supuesto hasta tener el proveedor (sección 4); en cubierta de teja, fibrocemento o inclinada, coplanar con rieles y sin lastre; en lámina trapezoidal o panel sándwich, coplanar con `estructura.montaje_cubierta: auto` (el de menos perforaciones de los seis montajes) | `estructura` y las demás líneas de la tabla de `convenciones_yaml.md`, sección 5 |

### Espacio y conexión

| Dato | Prioridad | Cómo se toma | Va en |
|---|---|---|---|
| Zonas sin módulos | Recomendado | Acordarlas con el cliente: terrazas, jardines, pasarelas, servidumbres | `sitio.zonas_excluidas`, `sitio.retiro_bordes_m` |
| Ubicación de inversores | Recomendado | Dónde caben inversores y tablero, cerca del ducto de bajada. Si van fuera de la cubierta (un cuarto eléctrico, el sótano, una fachada): por dónde salen los cables DC de la cubierta y cuántos metros bajan hasta ellos | En la cubierta: `electrico.ubicacion_inversores` y un obstáculo `tipo: inversores`. Fuera: `electrico.salida_cubierta`, `bajada_dc_m` y `ubicacion_inversores_texto` |
| Punto de conexión | Recomendado | Cuarto eléctrico: tablero o transformador, tensión y ruta de los cables | `electrico.punto_conexion`, `longitud_alimentador_m`, `inversor.vac_v` |
| Datos del TGBT | Recomendado | Estudio eléctrico del edificio, placa del tablero o su electricista: corriente de cortocircuito, barraje e interruptor principal | `electrico.icc_tgbt_ka`, `tgbt_barraje_a`, `tgbt_principal_a`. Sin ellos, la capacidad de interrupción y la regla del 120 % (705.12) quedan SIN VERIFICAR |
| Ruta de los cables DC | Recomendado | Por dónde irá la bandeja, de las filas a los inversores: una línea en el croquis | `electrico.bandejas`: dan la longitud de cada string, así que deben llegar hasta los inversores y unirse entre sí (`croquis_a_yaml.md`, sección 7) |
| Cómo van los cables DC | Recomendado | Lo define el diseñador con el instalador: en tubería o en bandeja; en bandeja, si van en una sola capa, separados al menos un diámetro; y a qué altura de la cubierta | `electrico.canalizacion_dc` (`tuberia` o `bandeja`), `bandeja_dc_una_capa`, `altura_canalizacion_dc_m`. Cambian la ampacidad (sección 4) |
| Apagado rápido | Recomendado | Preguntarle al usuario si lo instalará. El NEC 2023 (690.12) lo exige en sistemas sobre o en edificios (un sistema listado, PVHCS, o 80 V en 30 s dentro del arreglo). Con un inversor de string exige electrónica en cada módulo; el manual del inversor dice con qué equipo | `electrico.apagado_rapido` (true, false o null) y `apagado_rapido_equipo`. Mientras no se decida, SIN VERIFICAR. Sin él (`false`), FALLA; sus rótulos (PL-11) van «si se instala» mientras no se decida |
| Uso del edificio y pararrayos | Opcional | Visita o planos | `edificio.uso` (en vivienda unifamiliar o bifamiliar, 600 V DC como máximo, 690.7; también decide el contenido y si es una instalación crítica en la evaluación del riesgo por rayo) y `edificio.pararrayos` u obstáculo `tipo: pararrayos` con la altura de cada mástil (`altura_m`): DPS del capítulo 12 de la NFPA 780 y, en PL-15, la zona de la esfera de 45 m sobre el arreglo |
| Comunicaciones y monitoreo | Opcional | Preguntar qué registrador o dongle del fabricante del inversor se usará, dónde está el router del edificio y a cuántos metros, y si el operador de red pide limitar la exportación | `monitoreo` (`registrador` o `dongle`, `longitud_router_m`, `limitar_exportacion`; `convenciones_yaml.md`, sección 13). Sin ella, PL-14 se arma con los supuestos y el Ethernet al router queda SIN VERIFICAR |
| Protección contra rayos | Opcional | La densidad de rayos del sitio (NG, destellos a tierra por km² y año) de una red de detección local o de la climatología mundial NASA LIS/OTD (HRFC, 0,5°: densidad total, que se convierte a NG), con su fuente; el entorno del edificio (rodeado de edificios o árboles más altos, de igual o menor altura, aislado o en una colina), qué guarda y si ya hay pararrayos | `rayos` (`densidad_rayos`, `fuente_densidad`, `ubicacion`, `contenido`, `disenar`; `convenciones_yaml.md`, sección 14). Sin la densidad, la verificación «Riesgo por rayo» queda SIN VERIFICAR con la NG desde la que se recomienda, y PL-15 sale en una hoja sin diseño |

### Sombras

| Dato | Prioridad | Cómo se toma | Va en |
|---|---|---|---|
| Vecinos y árboles | Recomendado | Cuatro fotos desde el centro de la cubierta (N, S, E, O); distancia, tamaño y altura aproximados de lo que sobresalga de la losa | Obstáculos con su ubicación real, aunque queden fuera del contorno (ver "Edificios vecinos y árboles" en `croquis_a_yaml.md`) |
| Barandas, pérgolas y mobiliario | Opcional | Lo existente se mide; lo nuevo sale de la propuesta | `sitio.barandas`; obstáculos `tipo: pergola`, `mesa`, `banca`, `matera` |
| Criterios de diseño | Opcional | Definición interna | `criterios`: horas sin sombra entre filas, caídas de tensión, rango DC/AC |

### Temperaturas del sitio

Salen del servicio meteorológico del país, de la estación más cercana, o de ASHRAE (Handbook — Fundamentals), que trae estaciones de todo el mundo. En Colombia, las normales climatológicas del IDEAM (1991-2020); en ABC, el aeropuerto Olaya Herrera: media anual 23,05 °C y media de las máximas 27,95 °C. Para la mínima, la nota de 690.7 del NEC usa la de ASHRAE «Extreme Annual Mean Minimum Design Dry Bulb Temperature».

No nombres normas ni entidades de otro país en los `# SUPUESTO`: el motor los copia a la ficha resumen y al resumen. En un proyecto fuera de Colombia, no escribas «IDEAM» ni «NSR-10» en ellos.

| Dato | Prioridad | Cómo se toma | Va en |
|---|---|---|---|
| Temperatura mínima ambiente | Recomendado | La mínima histórica de la estación (las normales no la traen); si falta, sección 4 | `criterios.temp_min_ambiente_c`: da la Voc máxima del string |
| Temperatura máxima ambiente | Recomendado | La máxima de diseño en el sitio, por encima de la media de las máximas de la estación | `criterios.temp_max_ambiente_c`: corrige la ampacidad de los cables DC (Tabla 310.15(B)(2)(a)). Sin ella, 35 °C como supuesto |
| Temperatura media anual | Recomendado | La media anual de la estación | `produccion.temp_media_anual_c`: el motor desplaza la temperatura de cada hora del año típico para que su media sea esta |

## 3. Qué tomar de cada ficha técnica

**Con un catálogo de equipos verificado** (1.2.0): si el equipo está en él, no copies estas cifras. Pon `proyecto.catalogo_equipos` y `modulo.catalogo` o `inversor.catalogo`, y el motor las toma del catálogo con la página y la cita de cada una (`catalogo_equipos.md`). Estas tablas siguen sirviendo para lo que el catálogo no trae: lo que en él vale `null` se pide o se supone como aquí. Un dato que no está en el catálogo se busca en las fichas con `scripts/buscar_fichas.py` y se lee en la página del PDF.

### Módulo (`modulo`)

| En la ficha | Campo | Nota |
|---|---|---|
| La ficha misma, guardada en `fichas/` | `ficha` | Su ruta; sin ella, la ficha resumen la deja pendiente |
| Potencia máxima (Pmax, STC) | `pmax_w` | |
| Tensión de circuito abierto (Voc) | `voc_v` | |
| Corriente de cortocircuito (Isc) | `isc_a` | |
| Tensión en el punto de máxima potencia (Vmp) | `vmp_v` | Si no aparece, pídela; como último recurso márcala `SUPUESTO` |
| Corriente en el punto de máxima potencia (Imp) | `imp_a` | |
| Coeficiente de temperatura de Voc (%/°C) | `coef_voc_pct_c` | Negativo |
| Coeficiente de temperatura de Isc (%/°C) | `coef_isc_pct_c` | Positivo; sin el de Vmp, el motor lo usa para estimarlo |
| Coeficiente de temperatura de Pmax (%/°C) | `coef_pmax_pct_c` | Negativo |
| Coeficiente de Vmp, si lo trae | `coef_vmp_pct_c` | Si no, `null`: el motor usa el de Pmax menos el de Isc y lo anota como supuesto |
| Fusible máximo en serie («maximum series fuse») | `fusible_max_serie_a` | Con dos o más strings por MPPT, decide si hacen falta fusibles de string (690.9). Sin él, esa verificación queda SIN VERIFICAR. No se supone |
| Si es bifacial | `bifacial: true` | Sube la Isc de diseño de cables y protecciones (690.8 y 690.9) y, en mesas, la producción suma la ganancia bifacial (en coplanar, 0 %) |
| Bifacial: Isc BNPI (la Isc con la irradiancia de placa bifacial, «BNPI») | `isc_bnpi_a` | La mejor opción. Si la ficha no la trae, la bifacialidad (`bifacialidad`, en fracción: 0.70 para el 70 %). Sin ninguna, el motor supone Isc × 1,10 con un AVISO |
| Degradación anual (garantía lineal de potencia) | `produccion.degradacion_anual_pct` | Opcional: el resumen agrega la energía promedio de la vida útil (`produccion.vida_util_anos`, 25) |
| Largo × ancho | `largo_m`, `ancho_m` | En metros |
| Peso | `peso_kg` | Para la carga sobre la losa; sin él se estima por área |
| Tensión máxima del sistema | `tension_max_sistema_v` | 1000 o 1500 V |
| Alto del marco | `marco_mm` | Da la medida de las pinzas (30, 35 o 40 mm) |
| Largo de los cables (+ y −), para la orientación del diseño | `largo_cables_m` | decide si las uniones entre módulos alcanzan o llevan un puente, y el conexionado (uno tras otro, salto de rana o en U). La ficha suele dar uno para el módulo vertical (p. ej. 400 y 200 mm) y otro para el horizontal (p. ej. 1400 mm o «a pedido») |
| Zona de sujeción, del manual de instalación | `sujecion_desde_extremo_m` | Distancia de las pinzas (o de las platinas) al extremo del módulo, con los apoyos cruzando el lado largo; sin ella, un cuarto del lado |

Para módulos bifaciales usa los valores de la cara frontal (STC) en los campos de arriba y marca `bifacial: true`. El motor sube la Isc de diseño para cables y protecciones y, si el módulo va en mesas, suma a la producción la ganancia bifacial (simulación con ANTS-2D): con la `bifacialidad` de la ficha o, sin ella, 0,70 como supuesto, y con el albedo del acabado de la cubierta (`edificio.acabado_cubierta`). Pregunta el acabado: sobre concreto la ganancia es de unos 3 %; sobre una membrana blanca, más del doble (en ABC, 2,8 % y 6,6 %).

### Inversor (`inversor`)

| En la ficha o el manual | Campo | Nota |
|---|---|---|
| La ficha misma, guardada en `fichas/` | `ficha` | Su ruta; sin ella, la ficha resumen la deja pendiente |
| Potencia AC nominal | `pac_kw` | |
| Tensión AC de salida (de línea) | `vac_v` | 220, 208, 440, 480 V… |
| Corriente AC máxima | `iac_max_a` | A la tensión de la red del proyecto |
| Eficiencia (europea o CEC) | `eficiencia_pct` | |
| Tensión DC máxima de entrada | `vdc_max_v` | |
| Ventana MPPT (de operación a plena carga si la ficha la separa) | `mppt_min_v`, `mppt_max_v` | |
| Número de MPPT y entradas por MPPT | `num_mppt`, `entradas_por_mppt` | |
| Corriente máxima de entrada por MPPT | `imax_mppt_a` | |
| Corriente máxima de cortocircuito por MPPT | `isc_max_mppt_a` | |
| Potencia FV máxima recomendada (opcional) | `pdc_max_recomendada_kwp` | Limita los strings por inversor |
| Rango de cable AC en bornes (opcional) | `seccion_ac_min_mm2`, `seccion_ac_max_mm2` | Suele estar en el manual |
| Conductor PE mínimo (opcional) | `seccion_tierra_min_mm2` | |
| DPS integrado (opcional) | `dps_integrado: true` | Quita el DPS DC de las cantidades: con el DPS de fábrica no hace falta uno externo (práctica recomendada, IEC 61643-32), salvo que lo pida el análisis de riesgo |
| Detección de arco («AFCI», UL 1699B) | `afci` | true si la ficha o el manual dicen que la trae; false si no. Desde 80 V DC la exige 690.11: false da FALLA; sin el dato, SIN VERIFICAR. No se supone |
| Fusibles de string (opcional) | `fusibles_string: true` | Si el inversor los trae, o van en una caja de strings, cuando 690.9 los pide |
| Apagado rápido (opcional) | `electrico.apagado_rapido_equipo` | Si el usuario lo va a instalar, el equipo que pide el manual del inversor (por ejemplo, optimizadores en cada módulo) |

### Sin la ficha

Si el usuario solo da la marca y la referencia del módulo o del inversor:

1. Si tienes internet, busca la ficha en el sitio del fabricante y guárdala en `fichas/`.
2. Si no la consigues, sigue con los valores que conozcas de esa referencia exacta, cada uno con `# SUPUESTO: de la referencia, sin la ficha; confirmar con la ficha`, y deja vacío el campo `ficha` de ese equipo: sin él, el motor deja como pendiente la «Ficha oficial del módulo» (en la ficha resumen y en los planos) o la «Ficha oficial del inversor» (en la ficha resumen). Llena `ficha` solo con un PDF que hayas guardado en `fichas/`. Al entregar, pide la ficha para confirmar los valores.
3. Si no conoces la referencia, o dudas de un valor que limita el diseño (Voc y su coeficiente, tensión DC máxima, ventana MPPT, corrientes por MPPT), pregúntalo antes de diseñar. Nunca lo inventes.
4. Los datos que solo sirven para una verificación (la detección de arco del inversor, el fusible máximo en serie del módulo) tampoco se suponen: déjalos en `null`. Esa verificación queda SIN VERIFICAR y el dato, en los pendientes, hasta tener la ficha.

## 4. Qué suponer cuando falta un dato

Marca cada valor supuesto con `# SUPUESTO: <de dónde sale>` y menciónalo en la respuesta.

| Dato | Valor razonable | Por qué |
|---|---|---|
| País | No se supone si no es claro: pregúntalo. Sin `proyecto.pais`, el motor verifica con el NEC 2023, como siempre, sin pasos de bomberos y con el código de construcción local, con un AVISO | Decide el código estructural que se nombra, la norma de trabajo en alturas, los pasos de bomberos (EE. UU.) y, en EE. UU., los rótulos en dos idiomas (PL-11) |
| Coordenadas exactas | Si solo dan el lugar (ciudad y barrio, o una dirección): las coordenadas aproximadas de ese punto, con `# SUPUESTO: coordenadas aproximadas de <lugar>; confirmar con el GPS o Google Maps`. Al entregar, pide las exactas | El clima del año típico casi no cambia a esa distancia, pero el horizonte de los cerros sí puede cambiar en un valle o junto a una montaña, y con él las sombras de la mañana o de la tarde |
| Modelo de temperatura en coplanar | `close_mount_glass_glass`, con `# SUPUESTO: módulo coplanar, cerca de la cubierta` | El módulo pegado a la cubierta se calienta más que en una estructura abierta; en el ejemplo ABC, la energía baja un 3,0 % (motor 1.11.0) |
| Estructura sobre losa de concreto plana | La de la plantilla, en cualquier país: una lastrada genérica con rieles: `sistema: rieles`, el módulo horizontal y uno solo en la pendiente (`orientacion_modulo: horizontal`, `modulos_en_profundidad: 1`), a 10° y con 0,5 m de pasillo entre filas, con su `# SUPUESTO`. Si el usuario pide la lastrada de inclinación única con platinas de Alurack (Colombia; la del ejemplo ABC), el módulo va horizontal a 10° fijos; con un módulo que no sea de 2382 × 1134 mm, otro supuesto: confirmar con Alurack que sus platinas le sirven. Para otra estructura, la tabla de `convenciones_yaml.md`, sección 5 | La estructura la define el proveedor con su cálculo de viento, y cada mercado tiene sus sistemas (en EE. UU., listados UL 2703): la genérica no nombra ninguna marca. Con platinas caben menos módulos que con mesas 2V sobre rieles, porque el módulo va horizontal y hay un pasillo fijo de 0,677 m entre filas |
| Temperatura mínima ambiente | La mínima histórica de la estación más cercana (en Colombia, del IDEAM; en los ejemplos de Medellín se usó 10 °C) o la de ASHRAE para el sitio. Si no la tienes, toma la mínima horaria del año típico (columna `temp_air` del CSV en `datos/`) y réstale unos 3 °C, porque el año típico no trae los extremos | Define la Voc máxima del string: un valor alto subestima la tensión en la madrugada fría |
| Temperatura máxima de celda | 70 °C | Define la Vmp mínima del string |
| Temperatura máxima ambiente | 35 °C, que el motor anota como supuesto si falta | Corrige la ampacidad de los cables DC: más calor, menos corriente admisible. En ABC se dejó 35 °C, como supuesto, sobre la media de las máximas de 27,95 °C |
| Temperatura media anual | No se supone. Sin ella, el motor usa la del año típico de PVGIS tal cual | El año típico puede quedar más frío que el sitio: en ABC trae 16,7 °C de media frente a 23,05 °C del IDEAM, y con el dato el motor sube cada hora 6,3 °C, lo que baja la energía |
| Cómo van los cables DC | Sin el dato: en bandeja si hay `electrico.bandejas` (si no, en tubería), con el método de tubería, que agrupa todos los cables del tramo más cargado (con el NEC 2023, en bandeja sin tapa, la Tabla 310.17 × 0,65, 690.31(C)(2)); a 23 mm o más de la cubierta (19 mm con el NEC 2023); y una holgura de 1,05 sobre la ruta por la bandeja. El motor anota cada supuesto | El método de tubería es el conservador. Con `bandeja_dc_una_capa: true` (cables en una sola capa, separados al menos un diámetro) la ampacidad sube, pero solo vale si de verdad se instalan así: pregúntalo. Si los cables van a menos de 23 mm de la cubierta (19 mm con el NEC 2023), `altura_canalizacion_dc_m` suma 33 °C (310.15(B)(3)(c); 310.15(B)(2) del NEC 2023) |
| Caída de tensión DC admitida | La de la plantilla, 1,5 % | Es un criterio de diseño, no de la norma: lo decide el usuario (en el ejemplo ABC se admitió 2 %). No lo cambies para que una versión pase |
| Altura de obstáculos sin medir | La del tipo: núcleo 3,0; tanque 1,6; condensadora 1,2; claraboya 0,5; pararrayos 3,5; inversores 2,2; pérgola 2,7; matera 0,6; banca 0,45; mesa 0,75; sin tipo 1,0 m | Son los valores por defecto del motor |
| Antepecho | 1,0 m de alto, 0,25 m de espesor, sobre una losa; en una cubierta liviana (lámina, panel, teja o fibrocemento), sin antepecho | Valores por defecto del motor; pon `antepecho_altura_m: 0` si no hay. En una losa sin el dato, un pendiente pide confirmarlo: con uno menor, el montaje necesita protección contra caídas |
| Tornillos por minirriel o soporte | Sin `estructura.tornillos_por_pieza` ni `fabricante_fijacion`: minirriel en la cresta, 4 en panel sándwich y 2 en lámina; minirriel atravesado y soporte en L, 4; soporte a la correa, 1. Cada uno, una perforación | 32 documentos de fabricantes, cada dato con su confianza: Kingspan, Esdec, Renusol, Sunfer, K2, S-5!, Schletter |
| La primera correa | Sin `edificio.primera_correa_m`: en la canal, y las demás cada `separacion_correas_m`, en la pendiente; ninguna con soporte a menos de 0,3 m de la canal o del caballete | La disposición de C depende de dónde estén: un AVISO y, en el cuadro de comparación, los módulos de cada C con la primera a 0, 0,375, 0,75 y 1,125 m. Medirla en la visita |
| Pasillos de mantenimiento en coplanar | Fuera de una losa: 0,6 m cada 4 filas, que el motor anota como supuesto si faltan `criterios.pasillo_cada_n_filas` y `ancho_pasillo_m` | Sobre los módulos no se camina, y en coplanar las filas van con la junta: un módulo del medio de un bloque grande no se alcanza sin pisar otros |
| Holgura de una claraboya | Fuera de una losa: 0,6 m, que el motor anota como supuesto si falta su `holgura_m` | Riesgo de caída: nadie trabaja junto a la lámina |
| Comunicaciones | Sin `monitoreo`: con un inversor, dongle; con dos o más, un registrador junto al punto de conexión, con el medidor del monitoreo y sus 3 TC; 20 inversores por bus, 1.000 m de bus, 3 puertos RS-485, 20 m hasta el router y 5 m hasta el medidor, que el motor anota como supuestos | Son valores típicos de las fichas (Huawei, Sungrow, GoodWe, SMA) y de TIA-485; con el equipo elegido, pon sus límites |
| Protección contra rayos | Sin `rayos`: sin densidad, sin evaluación ni diseño. Con la densidad y sin lo demás: edificio aislado (CD = 1), estructura y cubierta según la cubierta (metálicas con lámina o panel, no metálicas con losa o teja), contenido de alto valor en bodegas e industria (si no, estándar), normalmente ocupado, sin consecuencias ambientales; conductores de aluminio sobre lámina o panel y de cobre sobre losa y teja; bajantes en las esquinas y en los lados largos; anillo de tierra a 1 m de los muros; varillas de 3,0 m; 10 m de conductor hasta el sistema de puesta a tierra del edificio | Cada uno va como SUPUESTO en el resumen; el entorno aislado es el lado conservador. Confirma la densidad con una red local, el entorno, el contenido y dónde pueden ir las bajantes |
| Longitud del alimentador | Altura del edificio + recorrido horizontal estimado + 10 % | Define el calibre AC; confírmala en la siguiente visita |
| Largo de los cables del módulo | El motor usa los más cortos de las fichas consultadas: en vertical, 0,20 y 0,32 m; en horizontal, 1,30 y 1,30 m, y lo anota como SUPUESTO, «verificar con la ficha» | Con más cable, el salto de rana o la U pueden ahorrar el cable de vuelta; con menos, una unión lleva un puente |
| Retiro de bordes | 1,0 a 1,5 m | Seguridad y mantenimiento junto al antepecho |
| Horas sin sombra entre filas | 9:00 a 15:00 | Criterio habitual |
| Peso del módulo, estructura y lastre | No hace falta escribirlos: el motor usa 12,5 kg por m² de módulo; 5 kg de estructura por módulo en mesas lastradas o ancladas y 3 kg en coplanar; y de lastre, con platinas un bloque de 25 kg por platina (en ABC, 62,5 kg por módulo), con rieles 25 kg por módulo en bloques de 22 kg, y nada en coplanar o anclada. Los lista como supuestos | Dan la carga estimada sobre la losa; con el dato del proveedor van en `modulo.peso_kg`, `estructura.peso_kg_por_modulo` y `estructura.lastre_kg_por_modulo` (con platinas, manda el mayor entre ese lastre y los bloques) |
| Carga que admite la losa | No se supone: si el estructural no la ha dado, la ficha resumen la deja como pendiente | Con el dato, `edificio.carga_admisible_kg_m2` activa la verificación |
| Albedo bajo un arreglo bifacial | Sin `edificio.acabado_cubierta` ni `produccion.albedo_cubierta`: 0,25 (concreto), que el motor anota como supuesto | Da la ganancia bifacial: una membrana blanca (0,65) la sube a más del doble que el concreto; una grava oscura (0,12) la reduce a la mitad |
| Suciedad | La de la plantilla: 3 % todo el año. Con `suciedad: lluvia`, el perfil mensual sale de la lluvia del sitio (sección 9 de `convenciones_yaml.md`) | En climas con una temporada seca larga (Fresno), la suciedad se acumula y llega a 8 % al final de la sequía; un lavado a mitad de ella la baja |
| Incertidumbres del P90 | Recurso solar 5 % y modelo 4 %, que el motor anota como supuestos | Son valores típicos, no medidos en el sitio: el P90 es una estimación y nunca un P90 bancable |

## 5. Lo que no se mide

- El clima del año típico (PVGIS) y la posición del sol salen de las coordenadas.
- La separación entre filas, los strings, los calibres y las protecciones los calcula el motor.
- Las sombras de cada hora del año salen de las alturas anotadas: por eso vale la pena medirlas.

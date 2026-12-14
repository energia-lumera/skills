# Armar un catálogo desde una carpeta de fichas

Cuando el usuario tiene una carpeta de fichas técnicas en PDF y pide su catálogo, lo armas tú. También cuando agrega fichas nuevas a un catálogo que ya existe. Lees cada ficha y escribes un YAML por equipo: cada cifra o dato va con su página y la frase de donde sale. Después, el verificador comprueba cada una contra el PDF.

No solo módulos e inversores. Entran todas las fichas: microinversores, baterías, controladores de carga, estructura (rieles, pinzas, soportes, tornillos), cables, monitoreo y accesorios. El motor de diseño toma las cifras del módulo y del inversor (`catalogo_equipos.md`). Las demás las usas tú al responder, citando su página, y las encuentra el buscador.

Desde la 1.2.0. Sin red ni APIs: todo corre con los scripts de la Skill. Desde la 1.4.0, el catálogo puede ser la biblioteca de fichas del usuario, uno solo para todos sus proyectos (sección 10), y una ficha nueva se le suma en minutos (sección 11).

## Contenido

1. Las reglas que no se negocian
2. Preparar la carpeta
3. Qué falta: el inventario
4. El índice del buscador y las páginas que son imagen
5. Leer una ficha y decidir sus equipos
6. Escribir el YAML de un equipo
7. Los campos de cada tipo de equipo
8. Verificar y sellar
9. Qué decirle al usuario
10. La biblioteca de fichas
11. Agregar una ficha nueva

## 1. Las reglas que no se negocian

- **Cada cifra sale de la ficha de ese equipo, en esa página.** Nunca de memoria, de otra ficha parecida, de otra potencia ni de un catálogo de internet.
- **La cita se copia del texto que da `leer_pdf.py`** para esa página: un renglón o un pedazo de un renglón, tal cual. No la reescribas, no la traduzcas y no juntes dos renglones. La única excepción es una cifra con `formula` (sección 6).
- **Una llamada de nota puede parecer parte de la cifra.** Si la ficha pone una llamada antes o después («Tensión máxima de entrada 1 750 V», donde el 1 lleva a la nota 1), la cifra es 750. Copia la cita como está, y que la `nota` diga que ese 1 es una llamada. Ante la duda, mira la página como imagen.
- **Lo que la ficha no trae queda `{valor: null, nota: …}`.** Nunca lo supongas para completar el campo.
- **Si la ficha no es del equipo de su nombre, el equipo va `estado: no-usar`,** con una nota que diga por qué, y no se copian sus cifras. Puede ser de otra serie, otra variante, otra potencia, otro largo o de otro producto.
- **Una falla del verificador se corrige en el YAML para que diga lo que dice la ficha.** Nunca se esconde: no le quites `col` a un campo para que pase, no cambies la cita por otra que tenga la cifra en otra columna y no borres el campo. Si la ficha no deja comprobarlo, el campo va con su nota.

## 2. Preparar la carpeta

Lo ideal es `fichas/<tipo>/<marca>/<archivo>.pdf`, por ejemplo `fichas/06-estructura/alurack/…pdf`, con las carpetas de tipo de la sección 11. El indexador saca el tipo y la marca de esas carpetas. La biblioteca de fichas ya viene con ese orden (sección 10). Si las fichas llegan sueltas, propónle al usuario ese orden **y no muevas nada sin su permiso**.

Si hay una lista de productos, va en `fichas/INDICE.csv`, separada por «;». Lleva las columnas `archivo` (la ruta dentro de `fichas/`), `producto`, `documento` (FICHA, MANUAL, GARANTIA o GUIA) y una que empiece por `codigo`. Con ella, el verificador comprueba que el código y el producto de cada equipo coincidan con su ficha. Es opcional: sin ella, la identidad la dan la referencia y la ficha.

El catálogo es una carpeta aparte, con su `catalogo.yaml`:

```yaml
fichas: ../fichas                    # los PDF, relativos a la carpeta del catálogo
indice: ../buscador/fichas.sqlite    # el índice del buscador (opcional)
```

Los YAML van en una subcarpeta por tipo, como las fichas: `catalogo/06-estructura/EST-415-alurack-mrail-4.15.yaml`. El nombre es `<código>-<marca>-<modelo>.yaml` y, sin código, `<marca>-<modelo>.yaml`.

## 3. Qué falta: el inventario

```bash
python scripts/pendientes_catalogo.py --catalogo <carpeta del catálogo>
```

Lista cada ficha que aún no tiene su YAML. Con INDICE.csv, dice qué códigos de cada ficha faltan y cuántas páginas no tienen texto. Los manuales, garantías y guías no cuentan como equipos: sirven de `fuente` de un campo (sección 6). Con `--json` da lo mismo para otro programa. Córrelo al empezar y al terminar. Si son muchas fichas, ve por tipo y di cuántas llevas.

## 4. El índice del buscador y las páginas que son imagen

```bash
python scripts/indexar_fichas.py --fichas <carpeta fichas> --salida <carpeta>/buscador/fichas.sqlite
```

- **El índice.** Arma el índice por página que usa `buscar_fichas.py` (`catalogo_equipos.md`, sección 3) y lo vuelve a armar cada vez que cambia una ficha.
- **Las páginas sin texto.** Una página escaneada o con la tabla como imagen no tiene texto. El indexador avisa las que tienen poco. Mírala como imagen:

  ```bash
  python scripts/leer_pdf.py <ficha.pdf> <página> --imagen pagina.png --dpi 200
  ```

  Abre el PNG. Para una tabla pequeña, recórtala y amplíala antes de leer una cifra.
- **Las páginas con texto y una tabla como imagen.** El indexador y `agregar_ficha.py` solo avisan las páginas con poco texto. Una tabla, o un pedazo de la página, puede ser imagen aunque el resto tenga texto: al leer una ficha, mira cada página como imagen, también las que tienen texto.
- **Transcribir.** Si la página trae cifras, transcríbela en `transcripciones/<tipo>/<marca>/<nombre de la ficha>.md`, dentro de la carpeta del índice (la de `indice:` en `catalogo.yaml`; casi siempre, `buscador/transcripciones/`):

  ```markdown
  ---
  archivo: "<ruta del PDF dentro de fichas/>"
  transcrito: <fecha>
  por: Claude, leyendo la página como imagen
  nota: Texto para el buscador. Antes de usar una cifra de aquí, se comprueba en el PDF.
  ---

  ## Página 2

  <la tabla como texto, una fila por renglón: «rótulo | columna 1 | columna 2»>
  ```

  Copia lo que la página trae, en su idioma. Un dibujo se describe en pocas palabras, entre corchetes, sin rótulos ni nombres que la página no tiene: el buscador cuenta cada palabra, y una inventada hace subir esa página en búsquedas que no son suyas.

  Si solo una parte de la página es imagen, transcribe esa parte: el indexador la suma al texto de la página. Desde entonces el buscador marca toda la página como «leída de imagen», también para las cifras que están en su texto.

  Si no trae cifras (una portada o un dibujo cuyas medidas ya están en texto), anótala en `transcripciones/revisadas.yaml`, con su archivo, su página y el motivo.
- **Lo que se lee de una imagen.** Una cifra que solo está en una imagen va al YAML con `metodo: imagen` (sección 6). El verificador no la puede comparar con el texto: queda para revisarla a ojo, y el sello lo dice. También un plano o un dibujo con cotas dentro de una página con texto.
- **Una ficha que es toda imagen.** Transcríbela entera. El verificador busca la referencia y la potencia en la transcripción y deja la identidad a ojo; si la transcripción no las trae, falla como cualquier ficha. Sin transcripción, la identidad queda a ojo sin comprobar.

## 5. Leer una ficha y decidir sus equipos

Lee todas sus páginas antes de escribir:

```bash
python scripts/leer_pdf.py <ficha.pdf> <página>
```

Y mira cada una como imagen (sección 4): lo que no sale en el texto, solo se ve así.

1. **¿De qué equipos es?** Una ficha puede traer una serie (varias potencias, largos o calibres) y servir para varios códigos. Va un YAML por cada producto que se compra: un código del INDICE.csv o, sin índice, un modelo de la ficha. Si el usuario solo pidió algunos, haz esos.
2. **¿Es la ficha correcta?** Compara el nombre del producto con lo que dice la ficha: el modelo exacto (72HVH no es 72HVHF), la potencia, el largo, el calibre y el tipo de producto. Casos reales:
   - una ficha de 595 a 625 W para un módulo de 645 W;
   - la de un cable de soldador para un cable fotovoltaico;
   - la tabla de un riel sin el renglón de 4,70 m;
   - una ficha de otro fabricante dentro de la del equipo.

   Si no es la correcta: `estado: no-usar`, la nota con lo que trae en realidad y `campos: {}`. El verificador también lo nota si la `referencia` no está en la ficha.

   Una serie sin modelo («Solax X3», sin la potencia del código) también va `no-usar`: no se sabe qué columna es.
3. **¿Cómo está la tabla?**
   - **Una columna por modelo** (la serie de un módulo o de un inversor): el equipo lleva `columna: {encabezado: "<encabezado de su columna>", nombre: <modelo>}` y cada cifra de la tabla `col: true`.
   - **Un renglón por ítem** (rieles, pinzas, cables por calibre): cada cifra lleva `col: {encabezado: <encabezado de su columna>, fila: <texto único del renglón, como su código>}`.
   - **El encabezado se escribe entero:** todas las palabras de su celda, como `"6K PACK"`, `"vs 70"`, `"10.0-3 208-240"` o `LONGITUD TOTAL`. Una sola palabra se confunde con otra columna que empieza igual («LONGITUD» y «LONGITUD DE LA ROSCA»), y el verificador lo avisa. Tampoco sirve un número que aparece en las filas de datos.
   - **Una celda que vale para varias columnas:** `col: {con: <encabezado de otra columna>}`, la que queda al otro lado del centro de la celda, a la misma distancia. Si la celda abarca de la columna 1 a la 4, la 1 va con la 4 y la 2 con la 3. Si tu columna está justo en el centro de la celda, basta `col: true`. Si la celda vale para todas las columnas, va sin `col`.
   - **Una cifra que el verificador no puede ubicar** en su columna, aunque se vea bien: dos subcolumnas sin rótulo bajo un encabezado, o una celda alineada a un lado que abarca varias columnas. Va con `metodo: ojo` y una nota que diga dónde está y cómo se leyó (sección 6). Nunca le quites `col` sin poner `metodo: ojo`.
4. **¿Hay un manual o una garantía del mismo equipo?** Una cifra que la ficha no trae puede salir de ahí, con `fuente` (sección 6).

## 6. Escribir el YAML de un equipo

```yaml
# Catálogo de equipos · leído de la ficha por Claude el <fecha> · lo comprueba verificar_catalogo.py
codigo: EST-415                          # el del INDICE.csv; sin código, se omite y el equipo se nombra por su archivo
tipo: estructura                         # modulo, inversor, microinversor, bateria, controlador, estructura, cable, monitoreo o accesorio
producto: ALURACK ESTRUCTURA MRAIL 4.15 METROS   # el del INDICE.csv, o el nombre del archivo
referencia: ALURACK MRAIL 4.15           # palabras del producto que la ficha debe mencionar: modelo, serie, largo
ficha: 06-estructura/alurack/ALURACK ESTRUCTURA MRAIL ... .pdf   # dentro de la carpeta de las fichas
fecha_ficha: 2024-01                     # la que dice la ficha, si la dice
modelo_en_ficha: ALR002415               # opcional: el ítem o modelo tal como lo escribe la ficha
nominal: 2000                            # potencia del nombre: obligatoria en módulos (W) e inversores (kW); opcional en los demás
fases: 1                                 # inversores (obligatoria) y microinversores (1 o 3)
estado: usar                             # o no-usar, con su nota
nota: >                                  # lo que haga falta saber: por qué no-usar, qué columna se tomó
  …
campos:
  material: {valor: 6005 T6, pagina: 1, cita: "aleación de aluminio 6005 T6 y"}
  largo_m: {valor: 4.15, pagina: 1, cita: "ALR002415 MRAIL 4,15 60 40 4150 6005 T6 0,906", col: {encabezado: LARGO, fila: ALR002415}}
  peso_kg_m: {valor: 0.906, pagina: 1, cita: "ALR002415 MRAIL 4,15 60 40 4150 6005 T6 0,906", col: {encabezado: PESO, fila: ALR002415}}
  distancia_max_apoyos_m: {valor: 2, pagina: 1, cita: "nunca debe ser mayor a 2 m"}
  garantia_anos: {valor: 10, pagina: 3, cita: "…", fuente: 06-estructura/alurack/… GARANTIA.pdf}
  grado_ip: {valor: null, nota: la ficha no lo dice}
```

Cada campo es `{valor, pagina, cita}` y puede llevar:

| Clave | Para qué |
|---|---|
| `col` | `true`, `{con: …}` o `{encabezado: …, fila: …}`, según la tabla (sección 5) |
| `formula` | Una cifra que se calcula con las de la cita, solo con números y + − × ÷: `"8/4"` para 2 entradas por MPPT. Si sus cifras están en dos renglones seguidos, la cita los lleva completos, uno tras otro: `"Number of Inputs 8 Number of MPP Trackers 4"`. Si no van seguidos, `metodo: imagen` y una nota que diga de dónde sale cada cifra |
| `metodo: imagen` | Leída de una imagen; queda para revisarla a ojo |
| `metodo: ojo` | La cita y la cifra están en el texto y se comprueban, pero no su columna (sección 5). Va sin `col` y con `nota` |
| `fuente` | Otro PDF del mismo equipo, dentro de la carpeta de las fichas: la página y la cita son de ese PDF |
| `nota` | Lo que haga falta saber de esa cifra: cuál de dos se tomó, a qué condición corresponde |

Sobre los valores:

- **Número.** En la unidad del nombre del campo. El verificador acepta la cifra de la ficha en W o kW, Wh o kWh, mm o m, g o kg, N o kN, según el campo. También la escrita en la unidad mil veces mayor con su símbolo junto a la cifra: «1.8 kV» o «1,8kVDC» para `tension_dc_v: 1800`.
- **Lista.** Para un rango o un par: `temperatura_operacion_c: [-40, 60]`, `largo_cables_m: [0.40, 0.20]`. Cada cifra debe estar en la cita.
- **Texto.** Como el material, la química, el conductor o la comunicación. Debe estar tal cual en la cita, sin contar mayúsculas.
- **Sí o no** (`true` / `false`). La cita es la frase que lo dice. Una función que la ficha da como opcional no es ni sí ni no: va `null`, con su nota. El verificador avisa si la cita dice «opcional».
- **Un código que es un número** va entre comillas: `modelo_en_ficha: "4000135"`.
- **Un opcional que la ficha no trae** se omite o va `null` con su nota. Un obligatorio, siempre `null` con su nota.

Sobre la identidad:

- **`referencia`** son palabras del nombre del producto que la ficha menciona. No cuentan las tildes ni las mayúsculas («UNION» vale por «Unión»). Si la ficha escribe pegado lo que el nombre separa («M8X25» por «M8 X 25»), deja esas palabras fuera de la referencia y ánclalo con `modelo_en_ficha`.
- **`fecha_ficha`** solo si el documento imprime su fecha. La de lanzamiento de un producto no cuenta.
- **El texto oculto.** Si `leer_pdf.py` da en un renglón palabras que no se ven en la página, copia la cita como la da él.
- **Dónde va el YAML:** en la carpeta de su tipo, aunque su ficha esté en la de otro (el transformador de corriente de una ficha de microinversores va en `08-monitoreo-y-medicion`). Un código va en un solo YAML: si dos personas o dos agentes arman carpetas distintas, el verificador marca el código repetido como falla.
- **Módulos e inversores no admiten campos libres:** solo los de su lista (sección 7).

Un inversor y un microinversor llevan además `variantes_ac`, una por cada tensión AC de la ficha (`catalogo_equipos.md`, sección 4). En el microinversor van también sus `unidades_max_ramal` por tensión, si cambian. Para un inversor:

- **`nominal`** es la potencia del nombre en kW, aunque el nombre la dé en W o VA (`MINI-3600` es 3.6; `XTM 2600`, 2.6). Si es la máxima, escribe también `pac_max_kw`. Si es la de otra condición (Studer: 30 minutos), la nota del equipo dice a cuál corresponde.
- **`eficiencia_pct`** es la europea. Si la ficha no la trae, la CEC, con una nota. Nunca la máxima.
- **Si la potencia baja a una tensión** (un Fronius Primo 15.0-1 da 13,75 kW a 208 V), esa variante lleva su propio `pac_kw`. El motor usa la de la variante elegida.

## 7. Los campos de cada tipo de equipo

Los obligatorios van siempre: si la ficha no los trae, con `valor: null` y su nota.

| Tipo | Obligatorios | Opcionales (los más comunes) |
|---|---|---|
| `modulo` | `pmax_w`, `voc_v`, `isc_a`, `vmp_v`, `imp_a`, `coef_voc_pct_c`, `coef_isc_pct_c`, `coef_pmax_pct_c`, `fusible_max_serie_a`, `bifacial`, `largo_m`, `ancho_m`, `tension_max_sistema_v`, `peso_kg`, `marco_mm` | `coef_vmp_pct_c`, `isc_bnpi_a`, `bifacialidad`, `largo_cables_m`, `largo_cables_horizontal_m`, `zona_sujecion_m` |
| `inversor` | `pac_kw`, `vdc_max_v`, `mppt_min_v`, `mppt_max_v`, `num_mppt`, `entradas_por_mppt`, `imax_mppt_a`, `isc_max_mppt_a`, `afci`, y `variantes_ac` | `eficiencia_pct`, `pac_max_kw`, `pdc_max_recomendada_kwp`, `dps_integrado`, `fusibles_string`, `seccion_ac_min_mm2`, `seccion_ac_max_mm2`, `seccion_tierra_min_mm2`, `rcd_min_ma` |
| `microinversor` | `pac_w`, `num_mppt`, `vdc_max_v`, `mppt_min_v`, `mppt_max_v`, `isc_max_entrada_a` | `pac_max_w`, `potencia_modulo_w`, `entradas_por_mppt`, `imax_entrada_a`, `vdc_arranque_v`, `eficiencia_pct`, `eficiencia_cec_pct`, `unidades_max_ramal`, `peso_kg`, `grado_ip`, `temperatura_operacion_c`, `comunicacion`, y `variantes_ac` |
| `bateria` | `energia_nominal_kwh`, `tension_nominal_v`, `quimica` | `energia_util_kwh`, `capacidad_ah`, `tension_min_v`, `tension_max_v`, `potencia_continua_kw`, `corriente_continua_a`, `profundidad_descarga_pct`, `vida_ciclos`, `modulos_min`, `modulos_max`, `peso_kg`, `grado_ip`, `temperatura_carga_c`, `temperatura_descarga_c`, `garantia_anos`, `comunicacion` |
| `controlador` | `corriente_carga_a`, `voc_max_v`, `tension_bateria_v` | `potencia_pv_max_w`, `mppt_min_v`, `mppt_max_v`, `num_mppt`, `eficiencia_pct`, `peso_kg`, `grado_ip`, `temperatura_operacion_c` |
| `estructura` | `material` | `largo_m`, `alto_mm`, `ancho_mm`, `espesor_mm`, `diametro_mm`, `peso_kg`, `peso_kg_m`, `torque_nm`, `marco_mm`, `distancia_max_apoyos_m`, `tornillo`, `acabado`, `norma`, `resistencia_mpa`, `fluencia_mpa` |
| `cable` | `conductor`, `tension_nominal_v`, `temperatura_max_c` | `seccion_mm2`, `calibre_awg`, `tension_dc_v`, `aislamiento`, `diametro_exterior_mm`, `resistencia_ohm_km`, `ampacidad_a`, `peso_kg_km`, `norma` |
| `monitoreo` | — | `comunicacion`, `alimentacion_v`, `consumo_w`, `grado_ip`, `equipos_max_unidades`, `clase_precision`, `corriente_primaria_a`, `corriente_secundaria_a`, `corriente_secundaria_ma`, `temperatura_operacion_c`, `peso_kg` |
| `accesorio` | — | `corriente_a`, `tension_v`, `seccion_mm2`, `calibre_awg`, `largo_m`, `potencia_w`, `grado_ip`, `temperatura_operacion_c`, `peso_kg` |

**Campos libres.** Desde el microinversor hasta el accesorio, cada tipo admite además los campos que su ficha traiga, si el nombre sigue estas reglas:

- **Nombre:** en minúsculas, sin tildes ni espacios.
- **Cifra:** su unidad va al final del nombre: `_w`, `_kw`, `_kwp`, `_va`, `_kva`, `_wh`, `_kwh`, `_v`, `_kv`, `_mv`, `_a`, `_ma`, `_ah`, `_mm`, `_cm`, `_m`, `_mm2`, `_kg`, `_g`, `_kg_m`, `_g_m`, `_kg_km`, `_ohm_km`, `_nm`, `_n`, `_kn`, `_mpa`, `_kpa`, `_pa`, `_c`, `_grados`, `_pct`, `_hz`, `_db`, `_awg`, `_anos`, `_ciclos` o `_unidades`. Un conteo empieza por `num_`, y una relación sin unidad (DC/AC), por `relacion_`. Por ejemplo, `carga_viento_pa` o `radio_curvatura_mm`.
- **Unidades imperiales:** `_lb`, `_lb_ft`, `_in`, `_ft`, `_ksi` y `_psi`, solo para lo que la ficha da únicamente así. No se convierten.
- **Texto o sí/no:** el nombre es libre, como `certificacion` o `pin_tierra`.

Toma lo que sirve para diseñar, comprar o comparar: medidas, pesos, límites, torques, materiales, rangos, compatibilidades y garantías. No copies el teléfono del fabricante ni los textos de venta.

Un equipo de esos tipos debe traer al menos un campo.

## 8. Verificar y sellar

```bash
python scripts/verificar_catalogo.py --catalogo <carpeta del catálogo> --informe <carpeta del catálogo>/VERIFICACION.md --sello
```

- **Qué comprueba.** La identidad (la ficha menciona la referencia y, si hay, la potencia; el código y el producto coinciden con INDICE.csv), cada cita en su página, cada cifra en su cita, la columna o el renglón y la coherencia. Por ejemplo, Voc > Vmp, la ventana MPPT dentro de la tensión máxima, la energía útil ≤ la nominal y un porcentaje entre 0 y 100.
- **Qué se corrige.** Repite hasta que diga «0 fallas sin anotar». Una falla en un equipo `no-usar` está anotada y no cuenta, salvo un código repetido.
- **Los avisos (`!`).** No cambian el estado, pero léelos: un encabezado que se repite (escríbelo entero), una cifra sin renglón ubicado, un sí/no «opcional», una potencia del nombre que no es la nominal ni la máxima, o un equipo `no-usar` cuya ficha parece corresponder (revisa que la nota diga por qué).
- **El sello.** `--sello` escribe `sello.json`: la huella de cada YAML y su estado (`usar`, `usar tras revisar a ojo`, `con fallas` o `no-usar`). El motor de diseño lo lee. Cada vez que edites un YAML, vuelve a verificar con `--sello`.
- **El buscador.** Al terminar, arma de nuevo el índice si cambiaron las fichas. Después, prueba el buscador con tres preguntas cuya respuesta conozcas: el resultado correcto debe salir entre los 3 primeros.

## 9. Qué decirle al usuario

- **Cuántos equipos quedaron, por tipo,** y cuántas cifras comprobó el verificador en el texto de la ficha.
- **Las fichas equivocadas (`no-usar`),** con lo que traen en realidad. Pídele la correcta a quien la entregó.
- **Las cifras leídas de una imagen,** que alguien debe revisar a ojo.
- **Los campos sin dato** de los obligatorios.
- **Lo que quedó pendiente,** según `pendientes_catalogo.py`.
- **Que el catálogo dice lo que dicen las fichas.** No comprueba que el fabricante no se haya equivocado ni que el equipo comprado sea el de la ficha.

## 10. La biblioteca de fichas

Desde la 1.4.0, las fichas se cargan una sola vez y sirven a todos los proyectos del usuario. La biblioteca es un catálogo como el de la sección 2, en su carpeta personal:

```
<carpeta del usuario>/prediseno-fv/biblioteca/
  fichas/<tipo>/<marca>/<ficha>.pdf
  catalogo/catalogo.yaml          fichas: ../fichas · indice: ../buscador/fichas.sqlite
  catalogo/<tipo>/<equipo>.yaml   uno por equipo (secciones 5 a 7)
  catalogo/sello.json             lo escribe verificar_catalogo.py --sello
  buscador/fichas.sqlite          el índice (sección 4)
  buscador/transcripciones/       las páginas que son imagen
```

- **Dónde está y qué tiene:** `python scripts/biblioteca.py`. Si `<carpeta del usuario>/prediseno-fv/config.yaml` dice `biblioteca: <carpeta>`, la biblioteca es esa (una ruta relativa se cuenta desde `prediseno-fv/`). El script da también la carpeta de su catálogo («Catálogo: …»): esa es la que va en `--catalogo` del buscador, del verificador, de `compatibilidad.py` y de `evidencia.py`.
- **Crearla:** `python scripts/biblioteca.py --crear` la crea vacía. Escribe en la carpeta del usuario: pide permiso antes. No reemplaza nada que ya exista.
- **Usar un catálogo que ya existe:** si el usuario ya armó uno, con su `catalogo/catalogo.yaml`, `python scripts/biblioteca.py --usar <carpeta>` escribe `config.yaml` para que esa carpeta sea su biblioteca. También con permiso. Si `config.yaml` ya dice otra cosa, no lo cambia: díselo.
- **En un diseño:** con el equipo en la biblioteca, basta su código en `modulo.catalogo` o `inversor.catalogo`, sin `proyecto.catalogo_equipos` (`catalogo_equipos.md`, sección 1).

## 11. Agregar una ficha nueva

Cuando el usuario adjunta una ficha o da su ruta y pide «agrégala a mi biblioteca», «agrega esta ficha» o «súmala al catálogo». Es lo mismo de las secciones 4 a 8, para una sola ficha.

1. **El PDF.** Necesitas la ruta del archivo. Si lo adjuntó y no la tienes, pídele que lo arrastre a la conversación o que escriba dónde está.
2. **Qué equipo es.** Lee su primera página con `leer_pdf.py`. El tipo da su carpeta, y la marca, la de adentro:

   | Tipo | Carpeta |
   |---|---|
   | `modulo` | `01-modulos` |
   | `inversor` | `02-inversores` |
   | `microinversor` | `03-microinversores` |
   | `bateria` | `04-baterias` |
   | `controlador` | `05-controladores-de-carga` |
   | `estructura` | `06-estructura` |
   | `cable` | `07-cables` |
   | `monitoreo` | `08-monitoreo-y-medicion` |
   | `accesorio` | `09-accesorios` |

3. **Súmala:**

   ```bash
   python scripts/agregar_ficha.py "<ficha.pdf>" --tipo 01-modulos --marca longi
   ```

   - La copia a `fichas/<tipo>/<marca>/` de la biblioteca y rehace el índice del buscador. Con `--catalogo <carpeta>`, en otro catálogo.
   - Si la misma ficha ya estaba, con cualquier nombre, no la copia otra vez: dice dónde está.
   - Nunca reemplaza otra ficha que tenga su nombre. Si es una versión nueva, dale otro nombre con `--nombre` y pregúntale al usuario qué hacer con la vieja y con sus equipos.
   - El archivo original no se toca. Sin biblioteca, se detiene: pide permiso para crearla (sección 10).
4. **Las páginas que parecen imagen.** El script las nombra, pero solo ve las que tienen poco texto: mira todas como imagen, también las que tienen texto. Las que traigan cifras en imagen, transcríbelas; las demás que nombró, anótalas (sección 4). Después, vuelve a armar el índice.
5. **Sus equipos.** Escribe un YAML por equipo en `catalogo/<carpeta de su tipo>/` (secciones 5 a 7). Si la ficha ya tenía equipos en el catálogo, el script los nombra: revisa que sigan diciendo lo de la ficha.
6. **Verifica y sella** (sección 8) hasta «0 fallas sin anotar».
7. **Prueba que quedó:** hazle al buscador tres preguntas sobre la ficha nueva (sección 8), y corre `pendientes_catalogo.py` (sección 3): ya no debe nombrarla.
8. **Dile al usuario** qué equipos quedaron, con su código; cuáles quedaron `no-usar` y por qué; y cómo nombrarlos en un diseño (`modulo.catalogo: <código>`).

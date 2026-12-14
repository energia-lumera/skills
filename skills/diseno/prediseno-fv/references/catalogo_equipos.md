# Catálogo de equipos verificado

Un catálogo es una carpeta con un archivo YAML por equipo. Cada uno trae las cifras de la ficha técnica de ese equipo, y cada cifra va con la página y la frase de la ficha de donde sale. Un verificador las comprueba contra el PDF y deja su resultado en `sello.json`.

Si el usuario tiene un catálogo, el diseño no copia cifras de la ficha. Nombra el equipo, y el motor toma sus cifras del catálogo y deja en `resumen.md` la página y la cita de cada una. Así nadie copia mal un Voc ni toma la columna de otra potencia.

El motor toma el módulo y el inversor. El catálogo puede traer también microinversores, baterías, controladores, estructura, cables, monitoreo y accesorios: sus cifras las usas tú al responder, con su página. Para armar un catálogo o sumarle fichas, lee `armar_catalogo.md`.

Desde la 1.2.0. Desde la 1.4.0, el catálogo puede ser la biblioteca de fichas del usuario: uno solo para todos sus proyectos (`armar_catalogo.md`, sección 10).

## Contenido

1. Cómo se usa en `diseno.yaml`
2. Qué hacer con cada ERROR y cada AVISO
3. Un dato que no trae el catálogo: el buscador de fichas
4. Cómo está hecho un catálogo
5. Lo que el motor no comprueba
6. ¿Este módulo sirve con este inversor?
7. La evidencia: la página de la ficha con la cifra encuadrada

## 1. Cómo se usa en `diseno.yaml`

```yaml
proyecto:
  catalogo_equipos: ../catalogo   # la carpeta del catálogo: relativa a la del proyecto, o absoluta; sin ella, la biblioteca
modulo:
  catalogo: M-640                 # el código del equipo en el catálogo
inversor:
  catalogo: INV-20K
  vac_v: 220                      # la tensión de la red: obligatoria si el inversor trae varias
```

- **La biblioteca de fichas.** Sin `proyecto.catalogo_equipos`, el motor usa el catálogo de la biblioteca de fichas del usuario (`armar_catalogo.md`, sección 10) y lo dice al empezar: «Catálogo: la biblioteca de fichas, <carpeta>». `resumen.md` lo anota junto a cada equipo. Con la carpeta escrita, manda la del diseño. Desde la 1.4.0.
- **Código.** Es el `codigo` del YAML del equipo. Un equipo sin código se nombra por su archivo, sin «.yaml»: `inversor-8k-us` para `inversor-8k-us.yaml`.
- **Qué toma el motor.** Solo los campos que el diseño no escribe. Los que toma están en la sección 4. Lo que el catálogo no trae se pide o se supone como siempre (`datos_entrada.md`).
- **Lo escrito manda.** Si el diseño escribe un campo con otra cifra, queda la del diseño y el motor avisa la diferencia. Escribe un campo solo si el usuario pide otro valor o si el catálogo no lo trae.
- **Un `null` del catálogo no se toma.** La ficha no trae ese dato: el campo queda como si no hubiera catálogo.
- **Nombre y ficha.** Si el diseño no escribe `nombre`, va el del catálogo. El motor copia el PDF de la ficha a `fichas/` del proyecto y lo pone en `ficha`, si el `catalogo.yaml` dice dónde están las fichas.
- **Cables del módulo.** La ficha suele dar un largo para el módulo vertical y otro para el horizontal. El motor elige según `estructura.orientacion_modulo`, salvo que el diseño escriba `largo_cables_m`.
- **Tensión AC del inversor.** Si la ficha trae varias tensiones (`variantes_ac`), el motor toma la de `inversor.vac_v`, con su corriente máxima y, si cambian, su eficiencia y su potencia (un Fronius Primo 15.0-1 da 13,75 kW a 208 V). Si trae una sola, esa.
- **Un solo equipo del catálogo también vale.** Por ejemplo, el módulo del catálogo y el inversor escrito a mano con su ficha.

No copies las cifras del catálogo a `diseno.yaml`. Si las copias, el diseño deja de seguir al catálogo y `resumen.md` pierde la página de cada una.

## 2. Qué hacer con cada ERROR y cada AVISO

**El motor se detiene (ERROR):**

| El mensaje dice | Qué pasa | Qué hacer |
|---|---|---|
| «falta proyecto.catalogo_equipos» | El diseño nombra un equipo, pero no la carpeta, y no hay biblioteca de fichas | Pon la carpeta del catálogo, o, con permiso del usuario, crea su biblioteca (`armar_catalogo.md`, sección 10) |
| «no existe la carpeta» | La ruta está mal | Revísala con el usuario |
| «no está en el catálogo» | Ese código no está | Revisa el código con el usuario. Si el equipo no está en el catálogo, quita `catalogo` y sigue con su ficha o con «Sin la ficha» (`datos_entrada.md`, sección 3) |
| «está repetido en el catálogo» | Dos archivos tienen ese código | Díselo al usuario: lo corrige quien mantiene el catálogo |
| «no es un módulo» o «no es un inversor» | El código es de otro tipo de equipo | Revisa cuál va en `modulo` y cuál en `inversor` |
| «está marcado «no-usar»» | La ficha de ese equipo está equivocada; la nota dice por qué | Díselo al usuario con la nota. Pide la ficha correcta u otro equipo |
| «no pasó la verificación del catálogo» | Alguna cifra no coincide con la ficha | Lo mismo: no uses sus cifras. Se corrige el catálogo y se vuelve a verificar |
| «tiene varias tensiones AC» | El inversor trae varias y el diseño no dice cuál | Pregunta la tensión de la red y ponla en `inversor.vac_v` |
| «no es una tensión de» | La tensión de la red no está en la ficha de ese inversor | Confirma la tensión con el usuario, o elige otro inversor |

**Nunca escribas a mano las cifras de un equipo «no-usar» o que no pasó la verificación para saltarte el ERROR.** Tampoco las de una ficha parecida, de otra potencia o de otra variante. El ERROR existe porque esas cifras no son las del equipo.

**El motor sigue (AVISO):**

| El mensaje dice | Qué hacer |
|---|---|
| «el diseño dice … y el catálogo …: queda el del diseño» | Pregunta al usuario si el cambio es a propósito. Si no lo es, borra ese campo del diseño y genera otra versión |
| «no tiene sello.json», «no está en el sello.json» o «cambió después de verificarlo» | Las cifras no se comprobaron contra la ficha. Dilo al entregar y pide que se verifique el catálogo |
| «cifras leídas de una imagen» | Se revisaron a ojo, no con el texto de la ficha. Nómbralas al entregar |
| «no dice dónde están sus fichas» o «la ficha … no está» | La ficha oficial queda en los pendientes. Pide el PDF |

Al entregar, di de qué equipo del catálogo salió cada uno, cuántas cifras se tomaron y que cada una va con su página y su cita en `resumen.md` («Datos de los equipos: catálogo»). La memoria de cálculo lo dice en la fila «Datos» del módulo y del inversor.

## 3. Un dato que no trae el catálogo: el buscador de fichas

Para lo que el motor no toma del catálogo, como la garantía, la temperatura de operación, si el inversor admite baterías u otra corriente, busca la página en las fichas:

```bash
python scripts/buscar_fichas.py --catalogo <carpeta del catálogo> "¿Qué temperatura de operación admite el SUN2000-20KTL-M3?"
```

- Usa el índice que dice `indice:` en el `catalogo.yaml`. Sin índice, abre las fichas una por una. Con la biblioteca de fichas, `--catalogo` es la carpeta de su catálogo, la que da `scripts/biblioteca.py`.
- Cada resultado trae el PDF, la página, los conceptos de la pregunta que cubre y un extracto con las palabras encontradas entre «».
- **Abre esa página del PDF y lee la cifra ahí, nunca en el extracto.** El extracto corta frases y mezcla las columnas de una tabla.
- Di de qué ficha y de qué página sacaste el dato.
- Un resultado marcado **«NO USAR»** es una ficha equivocada: no la uses. Uno marcado **«catálogo verificado»** ya tiene sus cifras comprobadas en el catálogo: tómalas de ahí.
- Un resultado marcado **«leída de imagen»** es una página que en el PDF es una imagen: el índice tiene su transcripción, no su texto. Mira la cifra en la imagen de esa página y dilo. En `--json` va como `"leida_de_imagen": true`.
- Opciones: `-n 10` trae más resultados; `--tipo inversores` y `--marca huawei` limitan la búsqueda a una carpeta; `--json` da el resultado para otro programa.

El buscador encuentra palabras, no significados. Lo ayuda un glosario en español y en inglés: «peso» busca también «weight», y «tensión de circuito abierto», «Voc». Si no encuentra algo, prueba con la palabra en inglés o con el modelo exacto.

El índice lo arma `scripts/indexar_fichas.py` (`armar_catalogo.md`, sección 4). Es un SQLite con una tabla FTS5 `paginas`, con una fila por cada página con texto de cada PDF: columnas `texto` y `nombre`, y sin indexar `archivo`, `pagina`, `tipo`, `marca`, `codigos` y `documento`, con el tokenizador `unicode61 remove_diacritics 2`. `archivo` va relativo a la carpeta de las fichas, como `ficha` en el catálogo. Las páginas escaneadas o con la tabla como imagen no tienen texto. Entran solo si alguien las transcribió: entonces van también en una tabla opcional `paginas_de_imagen(archivo, pagina)`, y por eso salen marcadas. Las demás no entran en el índice y hay que mirarlas. Un índice sin esa tabla funciona igual, sin marcas.

## 4. Cómo está hecho un catálogo

```
catalogo/
  catalogo.yaml        # dónde están las fichas y el índice
  sello.json           # lo escribe el verificador
  01-modulos/M-640.yaml
  02-inversores/INV-20K.yaml
```

**`catalogo.yaml`**, con rutas relativas a la carpeta del catálogo:

```yaml
fichas: ../fichas                   # los PDF de las fichas
indice: ../buscador/fichas.sqlite   # el índice del buscador (opcional)
```

**Un YAML por equipo**, en cualquier subcarpeta y con cualquier nombre (el que propone `armar_catalogo.md`, sección 2, dice además la marca y el modelo):

```yaml
codigo: M-640                # opcional: sin código, el equipo se nombra por su archivo
tipo: modulo                 # modulo o inversor; los demás tipos, en armar_catalogo.md
producto: Fabricante LR7-72HVHF 640 W   # el nombre del equipo: con su referencia y su potencia
referencia: LR7-72HVHF       # lo que la ficha debe mencionar
nominal: 640                 # la potencia del nombre: W en módulos, kW en inversores
ficha: 01-modulos/fabricante/ficha-640.pdf   # dentro de la carpeta de las fichas
columna: {encabezado: "640", nombre: LR7-72HVHF-640M}   # la columna de la ficha, si trae varias potencias
estado: usar                 # o no-usar, con su nota
campos:
  voc_v: {valor: 53.7, pagina: 2, cita: "Open Circuit Voltage (Voc/V) 53.70", col: true}
  coef_vmp_pct_c: {valor: null, nota: la ficha no lo dice}
  largo_cables_m: {valor: [0.40, 0.20], pagina: 2, cita: "4mm2, +400, -200mm/±1400mm"}   # módulo vertical: [+, −]
  largo_cables_horizontal_m: {valor: 1.4, pagina: 2, cita: "4mm2, +400, -200mm/±1400mm"}
```

Un inversor trae además `variantes_ac`, una por cada tensión de la ficha:

```yaml
variantes_ac:
  - vac_v: {valor: 220, pagina: 2, cita: "127 Vac / 220 Vac, 3W/N+PE"}
    iac_max_a: {valor: 58.0, pagina: 2, cita: "58.0 A / 220 Vac"}
  - vac_v: {valor: 208, pagina: 2, cita: "120 Vac / 208 Vac, 3W/N+PE"}
    iac_max_a: {valor: 63.2, pagina: 2, cita: "63.2 A / 202 Vac"}   # tal cual: la ficha dice 202
```

Los campos tienen los nombres y las unidades de `convenciones_yaml.md`. El motor toma estos:

- **Módulo:** `pmax_w`, `voc_v`, `isc_a`, `vmp_v`, `imp_a`, `coef_voc_pct_c`, `coef_isc_pct_c`, `coef_pmax_pct_c`, `coef_vmp_pct_c`, `fusible_max_serie_a`, `bifacial`, `isc_bnpi_a`, `bifacialidad`, `largo_m`, `ancho_m`, `peso_kg`, `tension_max_sistema_v`, `marco_mm` y `sujecion_desde_extremo_m`. Además, `largo_cables_m` (vertical) y `largo_cables_horizontal_m`, según la orientación.
- **Inversor:** `pac_kw`, `pac_max_kw`, `eficiencia_pct`, `vdc_max_v`, `mppt_min_v`, `mppt_max_v`, `num_mppt`, `entradas_por_mppt`, `imax_mppt_a`, `isc_max_mppt_a`, `pdc_max_recomendada_kwp`, `seccion_ac_min_mm2`, `seccion_ac_max_mm2`, `seccion_tierra_min_mm2`, `rcd_min_ma`, `dps_integrado`, `afci` y `fusibles_string`. De la variante AC elegida: `vac_v`, `iac_max_a` y, si los trae, `eficiencia_pct` y `pac_kw`.

Otros campos del YAML, como `col`, `formula` o `metodo` (`imagen` u `ojo`), son para el verificador. El motor no los usa.

**`sello.json`** lo escribe el verificador del catálogo, `scripts/verificar_catalogo.py`, cada vez que comprueba las cifras contra los PDF:

```json
{
  "verificado": "2026-12-09",
  "por": "verificar_catalogo.py",
  "equipos": {
    "01-modulos/M-640.yaml": {
      "codigo": "M-640",
      "sha256": "…",
      "estado": "usar",
      "de_imagen": []
    }
  }
}
```

- `estado` es `usar`, `usar tras revisar a ojo`, `con fallas` o `no-usar`. Con `con fallas` o `no-usar`, el motor se detiene.
- `sha256` es la huella del YAML cuando se verificó. Si el YAML cambió después, el motor lo avisa.
- `de_imagen` lista las cifras que se leyeron de una imagen de la ficha y se revisaron a ojo.

## 5. Lo que el motor no comprueba

- **Que las cifras sean las de la ficha.** Eso lo hace el verificador, y el sello lo deja escrito. Sin sello, nadie lo comprobó, y el motor lo avisa.
- **Que la columna sea la del equipo que se compró.** El catálogo la ancla con la potencia del nombre, pero el modelo exacto lo confirma el usuario.
- **Que el fabricante no se haya equivocado en su ficha.**
- **Lo que no está en los campos de la sección 4.** Para eso, el buscador y la ficha.

## 6. ¿Este módulo sirve con este inversor?

Cuando el usuario pregunte si un módulo y un inversor del catálogo sirven juntos, o cuántos módulos van por string, no hagas la cuenta a mano. Ejecuta:

```bash
python scripts/compatibilidad.py --catalogo <carpeta del catálogo> --modulo <código> --inversor <código> --tmin <°C> --vac <V> --evidencia <carpeta>
```

- **`--tmin`** es la temperatura mínima del sitio. Pregúntala o tómala del diseño; nunca la inventes. Con `--diseno diseno.yaml`, el script toma del proyecto el catálogo, los dos equipos, las temperaturas, la tensión máxima, el uso del edificio y la tensión AC.
- **`--vac`** hace falta si el inversor trae varias tensiones AC. **`--vivienda`** aplica el límite de 600 V de 690.7 a una vivienda uni o bifamiliar.
- **`--tension-max`** es el límite de tensión del sistema (1000 V por defecto). Úsalo si el usuario da un límite o si dos fichas del mismo inversor no coinciden: el catálogo copia su ficha y la comprobación usa la cifra más prudente. El informe dice que el límite es más bajo que el del inversor y nombra los dos.
- Toma los equipos como el motor: se detiene con un equipo «no-usar», que no pasó la verificación o que no está en el catálogo, y avisa si el catálogo no tiene sello.
- Calcula con las fórmulas del motor: la tensión en frío, la ventana MPPT en caliente, la corriente por MPPT con el 125 % de 690.8(A)(1) y las combinaciones con una relación DC/AC de 1,15 a 1,35. Cada cifra va con su página y su cita.
- Responde **SIRVEN**, **SIRVEN, CON AVISOS**, **NO SIRVEN** o **FALTAN DATOS**, y sale con 0, 3, 1 o 2. Copia al usuario el veredicto, los módulos por string, los strings por MPPT y la tabla de combinaciones, con los avisos y los supuestos.
- No cuenta la caída de tensión del cable, el espacio en la cubierta, las sombras ni las protecciones: eso lo calcula el diseño. Dilo al entregar.

## 7. La evidencia: la página de la ficha con la cifra encuadrada

Cuando el usuario pregunte de dónde sale una cifra, o quiera ver la prueba, guarda la página de la ficha con la cifra en un recuadro:

```bash
python scripts/evidencia.py --catalogo <carpeta del catálogo> --equipo <código> --campo voc_v --campo isc_a --salida <carpeta>
python scripts/evidencia.py --pdf <ficha.pdf> --pagina 2 --frase "Open Circuit Voltage" --valor 49.72 --salida voc.png
```

- Con el catálogo, toma de su YAML la ficha, la página, la cita y la columna. Sin catálogo, busca la frase en la página: sirve para lo que encontró el buscador de fichas (sección 3).
- Cada PNG muestra un recorte de la página: la cifra en rojo, su renglón y el encabezado de su columna en naranja, y abajo el equipo, el valor, la ficha, la página y la cita. `--entera` guarda además la página completa.
- La cifra se ubica como la comprueba el verificador: el mismo renglón y la misma columna.
- Si no encuentra la cifra, lo dice y encuadra solo la cita. Una página que es imagen, o una cifra con `metodo: imagen`, va entera y sin recuadro: se mira a ojo. Dilo al entregar.
- `compatibilidad.py --evidencia <carpeta>` guarda la evidencia de todas las cifras que deciden la respuesta.

Entrega las imágenes con su ruta completa. Son para que el usuario compruebe la cifra con sus propios ojos: si la imagen y el catálogo no coinciden, manda la ficha y el catálogo se corrige.

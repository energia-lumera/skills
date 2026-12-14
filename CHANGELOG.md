# Cambios

Cada versión del repositorio y de cada Skill. Los paquetes de cada versión (el `.skill`, el manual y el ejemplo) están en la [página de versiones](https://github.com/energia-lumera/skills/releases).

## 1.4.0 · 14 de diciembre de 2026

### prediseno-fv 1.4.0

- **Tu biblioteca de fichas.** Las fichas se cargan una sola vez y sirven a todos tus proyectos: quedan en tu carpeta personal (`prediseno-fv/biblioteca/`), con su catálogo verificado y su buscador. `scripts/biblioteca.py` dice dónde está y qué tiene, la crea vacía (`--crear`) o toma como biblioteca un catálogo que ya armaste (`--usar`). Claude pide permiso antes de escribir en tu carpeta.
- **«Agrega esta ficha».** Adjunta el PDF en el chat, o escribe su ruta, y pide «agrégala a mi biblioteca». `scripts/agregar_ficha.py` la copia a su carpeta sin repetirla ni reemplazar otra, rehace el índice del buscador y dice qué páginas parecen imagen. Después Claude escribe sus equipos, comprueba cada cifra contra el PDF y te da el código de cada uno (`references/armar_catalogo.md`, sección 11).
- **El diseño desde la biblioteca.** Con el código del equipo en `modulo.catalogo` o `inversor.catalogo` y sin `proyecto.catalogo_equipos`, el motor lo busca en la biblioteca y lo dice al empezar; `resumen.md` lo anota junto al equipo. Si el diseño nombra la carpeta de un catálogo, manda esa.
- **Las cifras no cambian.** Con el mismo `diseno.yaml`, la 1.4.0 da las mismas cifras y los mismos planos que la 1.3.1: en el ejemplo ABC, los dos `resumen.json` coinciden campo por campo, salvo la fecha y el número del motor.
- **Los números se repiten.** Antes de la 1.1.0 la numeración era otra, de la 1.4.0 a la 1.22.1. Un `motor` 1.4.0 en el `resumen.json` de un proyecto con `fecha` hasta el 3 de diciembre de 2026 es de la numeración vieja; `SKILL.md` lo explica.

## 1.3.1 · 10 de diciembre de 2026

### prediseno-fv 1.3.1

- **El ejemplo ABC dice lo que dicen sus fichas.** Toma de la ficha oficial de LONGi la bifacialidad (75 %), el peso (32,5 kg) y el fusible máximo en serie (35 A), y de la de Huawei la eficiencia europea (96,7 %): las mismas cifras de su catálogo de prueba, cada una con su cita en `diseno.yaml`. Ya no supone la bifacialidad (0,70), la Isc del módulo bifacial (× 1,10) ni el peso por área.
- **Sus cifras cambian poco.** La v01 pasa de 73,5 a 73,2 MWh/año: la eficiencia, menor, resta, y la cara trasera suma +3,0 % en lugar de +2,8 %. La Isc de diseño pasa de 18,19 a 18,21 A, y la carga sobre la losa, de 25,9 a 25,6 kg/m². La v02 pasa de 37,4 a 37,2 MWh/año. Las verificaciones no cambian.
- **La tensión máxima del inversor sigue en 750 V,** el tope de su MPPT: la ficha de Latinoamérica dice 800 V y otras fichas de Huawei, 750 V. Se usa la más prudente, y ahora lo dice `diseno.yaml`.
- **El motor no cambia.** Con el mismo `diseno.yaml`, la 1.3.1 da las mismas cifras y los mismos planos que la 1.3.0. Las referencias citan la ganancia bifacial nueva del ejemplo: 3,0 % sobre concreto y 7,0 % sobre membrana blanca.

## 1.3.0 · 10 de diciembre de 2026

### prediseno-fv 1.3.0

- **¿Este panel sirve con este inversor?** Con el catálogo verificado, `scripts/compatibilidad.py` responde cuántos módulos van por string (la tensión en frío no pasa del límite y la de operación en caliente entra en la ventana MPPT), cuántos strings caben por MPPT y qué combinaciones dan una relación DC/AC razonable, cada cifra con la página de su ficha. Usa las mismas fórmulas que el motor. Si das un límite de tensión más bajo que el de la ficha, lo usa y lo dice.
- **¿De dónde sale esa cifra?** `scripts/evidencia.py` guarda la página de la ficha con la cifra encuadrada en rojo y su frase en naranja, para mostrarla o revisarla.
- **Un catálogo de prueba en el ejemplo ABC** (`catalogo/`): el módulo LONGi y el inversor Huawei del proyecto, cada cifra con su página de la ficha oficial, y los enlaces para descargarlas. Se prueba en 5 minutos: verificarlo, preguntar si el panel sirve con el inversor y ver de dónde sale una cifra. Muestra también que dos fichas oficiales del mismo inversor pueden no coincidir (800 V y 750 V de tensión máxima de entrada).
- **Las cifras no cambian.** Con el mismo `diseno.yaml`, la 1.3.0 da las mismas cifras y los mismos planos que la 1.2.0. En el ejemplo, la Vmp del módulo ya no figura como supuesto, porque la confirma la ficha oficial de LONGi, y la ficha del inversor se llama como la oficial.
- **Arreglo en la documentación:** el formato de `references/catalogo_equipos.md` muestra `producto` y `nominal`, los campos que pide el verificador; el de la 1.2.0 mostraba solo `nombre`, y el verificador fallaba.

## 1.2.0 · 10 de diciembre de 2026

### prediseno-fv 1.2.0

- **El catálogo verificado de tus equipos.** Claude arma, desde tu carpeta de fichas en PDF, un archivo YAML por equipo con cada cifra, la página y la frase de donde sale, de todos los tipos: módulos, inversores, microinversores, baterías, estructura, cables, monitoreo y accesorios (`references/armar_catalogo.md`).
- **Un verificador sin internet** (`scripts/verificar_catalogo.py`) comprueba cada cifra contra el texto del PDF y deja tres estados: «usar», «usar tras revisar a ojo» (la cifra se leyó de una imagen) y «no usar» (la ficha es de otro equipo, de otra variante o de una serie sin el modelo). También marca un código repetido en dos archivos y sella el catálogo (`sello.json`) para avisar si alguien lo cambia después de verificarlo.
- **El buscador de fichas** (`scripts/indexar_fichas.py` y `scripts/buscar_fichas.py`): encuentra la página que responde una pregunta, sin internet ni modelos de IA, también en las páginas escaneadas que Claude transcribe. Un nombre pegado («CrossRail») se encuentra también por sus partes.
- **El diseño desde el catálogo.** Con `modulo.catalogo` o `inversor.catalogo`, el motor toma las cifras del equipo con su página y se detiene si la ficha está en «no usar» o no pasó la verificación. Si el inversor da menos potencia a una tensión, usa la de esa tensión.
- **Las cifras no cambian.** Sin catálogo, con el mismo `diseno.yaml`, la 1.2.0 da las mismas cifras y los mismos planos que la 1.1.0: en el ejemplo ABC, los dos `resumen.json` coinciden campo por campo, salvo la fecha y el número del motor.
- **Una librería nueva:** `pypdfium2`, para leer el texto de las fichas (licencia BSD-3-Clause o Apache-2.0). La Skill te pide permiso antes de instalarla en su propio entorno.
- **El ejemplo ABC** trae una sección sobre el catálogo y ya enlaza a este repositorio.

## 1.1.0 · 3 de diciembre de 2026

La primera versión pública del repositorio.

### prediseno-fv 1.1.0

- **La primera versión publicada en GitHub**, con licencia MIT.
- **Una numeración nueva.** Antes de publicarse, la Skill se repartió como paquete con otra numeración, de la 1.4.0 a la 1.22.1. La 1.1.0 parte de la 1.22.1: con el mismo `diseno.yaml` da las mismas cifras y los mismos planos (en el ejemplo ABC, los dos `resumen.json` coinciden campo por campo, salvo la fecha y el número del motor). Un proyecto hecho con esa numeración es anterior a esta versión.
- **La estructura predeterminada no nombra ninguna marca.** En losa de concreto, en cualquier país, un proyecto nuevo parte de una lastrada genérica con rieles (módulo horizontal, 10°, 0,5 m entre filas), como supuesto hasta tener el proveedor. La lastrada con platinas de Alurack, la del ejemplo ABC, sigue disponible si se pide.
- **Las buenas prácticas de estanqueidad** salen en la memoria de cálculo solo en lámina o panel sándwich, donde la fijación perfora la cubierta.
- **Las notas de los planos y de la memoria** ya no remiten a documentos del desarrollo, y los mensajes de librerías faltantes remiten al entorno propio de la Skill.
- **Los comentarios del código** conservan la numeración anterior: cuentan cuándo y por qué se tomó cada decisión del motor.
- **Qué hace:** del croquis de campo y las fichas de los equipos a un prediseño completo: hasta 16 planos (PL-00 a PL-15), cálculo eléctrico verificado con el NEC 2023, protección contra descargas atmosféricas con la NFPA 780-2026, producción con el año típico de PVGIS, sombras hora a hora, estructura con el detalle de sus piezas, cantidades, DXF y modelo 3D, con una versión por cada cambio.
- **Se instala** como plugin de Claude Code (`lumera@lumera-skills`) o copiando la carpeta.

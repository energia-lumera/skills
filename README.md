<p align="center">
  <img src="assets/banner.png" alt="LUMERA · Skills para energía solar: del croquis a los planos, con Claude" width="100%">
</p>

# Skills de LUMERA para energía solar

![Versión](https://img.shields.io/badge/versi%C3%B3n-1.4.0-B58A4A?labelColor=0B0B0C)
![Licencia](https://img.shields.io/badge/licencia-MIT-B58A4A?labelColor=0B0B0C)
![Probada en](https://img.shields.io/badge/probada%20en-Claude%20Code-B58A4A?labelColor=0B0B0C)

Skills para que Claude haga contigo trabajo real de energía solar: medir una cubierta, prediseñar el sistema y entender cada cifra antes de llevarla a obra.

Cada Skill trabaja con datos que puedes revisar: marca lo que supuso, dice qué norma verificó y separa lo calculado de lo que falta confirmar. Es una herramienta para aprender y para trabajar mejor, no un reemplazo de quien firma el diseño.

> **English summary below.** These skills currently speak Spanish first, but Claude answers in your language.

---

## Instalación (en 30 segundos)

Elige una sola forma por equipo. Si instalas las dos, tendrás la Skill dos veces.

### 1. Consigue las Skills

<details>
<summary><b>Claude Code, como plugin</b> (recomendado: se actualiza desde aquí)</summary>

En una sesión de Claude Code escribe, uno a la vez:

```
/plugin marketplace add energia-lumera/skills
/plugin install lumera@lumera-skills
```

Abre una sesión nueva. La Skill queda como `/lumera:prediseno-fv`, y Claude también la usa sola cuando le pides algo de paneles solares sobre una cubierta.

Para recibir las versiones nuevas, activa la actualización automática de este marketplace en `/plugin`, pestaña *Marketplaces*.

</details>

<details>
<summary><b>Claude Code, copiando la carpeta</b></summary>

1. Descarga `prediseno-fv-1.4.0.skill` de la [página de versiones](https://github.com/energia-lumera/skills/releases). Es un ZIP.
2. En Windows (PowerShell):

   ```powershell
   $zip = "$env:TEMP\prediseno-fv.zip"
   Copy-Item "$env:USERPROFILE\Downloads\prediseno-fv-1.4.0.skill" $zip -Force
   Expand-Archive $zip "$env:USERPROFILE\.claude\skills" -Force
   ```

   En macOS o Linux:

   ```bash
   unzip ~/Downloads/prediseno-fv-1.4.0.skill -d ~/.claude/skills
   ```

   Si tenías una versión anterior, borra antes su carpeta (`~/.claude/skills/prediseno-fv`) para que no queden archivos que la nueva ya no trae.

3. Comprueba que existe `~/.claude/skills/prediseno-fv/SKILL.md` y abre una sesión nueva.

</details>

<details>
<summary><b>App de Claude</b> (claude.ai, escritorio o web): sin probar todavía</summary>

Sube el mismo `.skill` en *Customize → Skills*, con la ejecución de código activada. Ese camino aún no se ha probado con esta Skill: el motor necesita librerías de Python y descargar el clima de PVGIS, y allí pueden faltar.

</details>

### 2. Python

La Skill usa Python 3.10 o superior. En el primer uso revisa las librerías y te pide permiso antes de instalarlas en su propio entorno (`~/.prediseno-fv/venv`, unos 450 MB), sin tocar el Python de tus otros programas.

### 3. Listo

Pídele a Claude, por ejemplo:

> Necesito el prediseño solar de esta cubierta. Te adjunto el croquis de la visita y las fichas del módulo y del inversor. /prediseno-fv

El [manual de uso](https://github.com/energia-lumera/skills/releases) explica cada paso, qué datos llevar a la visita y cómo leer los resultados.

---

## Por qué existen estas Skills

### 1. Del croquis a los planos se van días

**El problema:** una visita deja un croquis a mano, unas fotos y unas medidas. Pasarlo a planos, cálculo eléctrico, sombras y producción toma días de CAD y hojas de cálculo, y cada cambio obliga a rehacer buena parte.

**La solución:** `prediseno-fv` lleva el croquis a un solo archivo, `diseno.yaml`, y un motor genera todo desde ahí: hasta 16 planos, la memoria de cálculo, las cantidades, el modelo 3D y la ficha resumen.

### 2. Cifras que nadie puede revisar

**El problema:** un número sin fuente no se puede discutir. «Caben 72 paneles» o «salen 73 MWh al año» no dicen de dónde vienen.

**La solución:** cada cifra dice qué es. La producción es una **simulación** con el año típico de PVGIS; la carga sobre la losa, una **estimación**; cada dato que falta queda como `SUPUESTO` para confirmar. Las verificaciones salen en cuatro grupos (OK, advertencias, fallas y **sin verificar**), y sin verificar nunca cuenta como cumple.

### 3. Cada cambio, empezar de nuevo

**El problema:** «¿y con un solo inversor?» no debería costar otra tarde.

**La solución:** lo pides con palabras y sale una versión nueva, con su propio juego de planos. Las anteriores quedan en el historial, para comparar.

### 4. Lo que el croquis no dice

**El problema:** la norma, la estructura, las sombras de un tanque o el paso de los cables se deciden con datos que no siempre están.

**La solución:** la Skill te dice qué falta, qué supuso y qué hay que confirmar en obra. Verifica con el NEC 2023 (NFPA 70) y, para los rayos, con la NFPA 780-2026. Cada país, estado o ciudad adopta su propia edición o norma: lo confirma la autoridad local.

### 5. Fichas que nadie revisa

**El problema:** una carpeta con cientos de fichas en PDF, de varios proveedores. Buscar una cifra toma minutos, y a veces la ficha guardada con el código de un equipo es la de otro.

**La solución:** Claude arma un **catálogo verificado**: un archivo por equipo, con cada cifra, su página y su frase. Un verificador sin internet comprueba cada cifra contra el PDF y marca «no usar» las fichas equivocadas. Después le preguntas a tus fichas y te dice de qué página sacó la respuesta. Las fichas se cargan una sola vez: una nueva se suma adjuntándola al chat.

---

## Las Skills

### Diseño

- **[prediseno-fv](skills/diseno/prediseno-fv/SKILL.md)** `1.4.0`: el prediseño fotovoltaico de una cubierta (losa, lámina, panel sándwich o bodega), desde un croquis de campo y las fichas de los equipos, hasta los planos en PDF, PNG y DXF, el cálculo eléctrico, la producción, las sombras hora a hora y el modelo 3D. Cada cambio sale como una versión nueva. Desde la 1.2.0 arma también el catálogo verificado de tus fichas técnicas y diseña con sus equipos; desde la 1.3.0, te dice si un panel sirve con un inversor y te muestra la página de donde sale cada cifra; desde la 1.4.0, guarda tus fichas en una biblioteca para todos tus proyectos, y una ficha nueva se suma adjuntándola.

### Finanzas

- **Evaluación financiera**: pronto. Lo económico (ahorro, retorno, valor de los excedentes) va aparte, en su propia Skill.

---

## Qué entrega `prediseno-fv`

En cada versión del proyecto:

- **Planos A3** en PDF y PNG, de PL-00 a PL-15: portada e índice, implantación, strings, unifilar, mapa de sombras, detalles, vistas 3D, estructura con el detalle de sus piezas, cableado DC y AC, puesta a tierra, rótulos, cuadros de cables, conexionado de módulos, comunicaciones y protección contra descargas atmosféricas.
- **Ficha resumen** y **memoria de cálculo** en PDF.
- **Cantidades** en Excel y la implantación en **DXF** para CAD.
- **Modelo 3D** interactivo y el estudio de sombras.

### Tus fichas técnicas: el catálogo verificado

Pídele a Claude «arma el catálogo verificado de mis fichas» y dale la carpeta. Queda:

- **Un archivo por equipo**, de todos los tipos (módulos, inversores, microinversores, baterías, estructura, cables, monitoreo y accesorios), con cada cifra, la página y la frase de la ficha de donde sale.
- **Tres estados:** «usar»; «usar tras revisar a ojo», si una cifra salió de una imagen; y «no usar», si la ficha es de otro equipo.
- **Un buscador** que encuentra la página que responde una pregunta, sin internet ni modelos de IA.
- **El diseño desde el catálogo:** con el código de un equipo, el motor toma sus cifras y se detiene si la ficha está equivocada.
- **¿Este panel sirve con este inversor?** Cuántos módulos van por string, cuántos strings por MPPT y qué combinaciones caben, cada cifra con su página (desde la 1.3.0).
- **La evidencia:** la página de la ficha con la cifra encuadrada, para mostrarla o revisarla (desde la 1.3.0).
- **Tu biblioteca de fichas** (desde la 1.4.0): las fichas se cargan una sola vez, en tu carpeta personal, y sirven a todos tus proyectos. Para sumar una, adjunta el PDF y pide «agrégala a mi biblioteca»: Claude la copia sin repetirla, escribe sus equipos y comprueba cada cifra. En un diseño basta el código del equipo.

El catálogo dice lo que dicen las fichas: no comprueba que el fabricante no se haya equivocado.

### El ejemplo: el edificio ABC

Un proyecto completo de un edificio ficticio en Medellín, en la [página de versiones](https://github.com/energia-lumera/skills/releases) (`ABC_FV-ejemplo-1.4.0.zip`):

| Versión | Cambio | Módulos | Potencia | Inversores | Energía (simulación, año 1) |
|---|---|---|---|---|---|
| v01 | Prediseño inicial | 72 × 650 W | 46,8 kWp | 2 × 20 kW | 73,2 MWh/año |
| v02 | «Con un solo inversor» | 36 × 650 W | 23,4 kWp | 1 × 20 kW | 37,2 MWh/año |

Desde la 1.3.0 trae un catálogo de prueba (`catalogo/`) con su módulo y su inversor: descarga las dos fichas oficiales y pruébalo en 5 minutos. Desde la 1.3.1, su `diseno.yaml` usa las cifras de esas fichas, cada una con su cita.

## Límites

Es un **prediseño**. No reemplaza la ingeniería de detalle, una simulación financiable (por ejemplo en PVsyst) ni la firma de un profesional habilitado según el país. Las cifras de energía son simulaciones; las de estructura y carga, estimaciones. Revisa siempre los supuestos antes de construir.

---

## English summary

**LUMERA skills for solar energy**: Agent Skills that help Claude do real solar work with you.

- **prediseno-fv `1.4.0`** turns a hand-drawn roof sketch and the equipment datasheets into a rooftop PV pre-design: up to 16 drawings, PL-00 to PL-15 (PDF, PNG and DXF), electrical checks against the NEC 2023, lightning protection per NFPA 780-2026, hourly shading, yearly energy simulated with PVGIS, bills of quantities and an interactive 3D model. Every change you ask for becomes a new version.
- **Since 1.2.0, a verified equipment catalog:** Claude reads your folder of PDF datasheets and writes one file per product, every figure with its page and sentence. An offline checker verifies each figure against the PDF and flags datasheets that belong to another product. A local search engine finds the page that answers a question, with no internet or AI model.
- **New in 1.3.0:** ask whether a module works with an inverter (modules per string, strings per MPPT and the combinations that fit, each figure with its datasheet page) and get the datasheet page with the figure boxed. The ABC example ships a small catalog to try it in 5 minutes. Since 1.3.1, its design uses the official datasheet figures (bifaciality, weight, series fuse and inverter efficiency).
- **New in 1.4.0, a datasheet library:** load your datasheets once and use them in every project. To add one, attach the PDF in the chat and ask Claude to add it to your library: it copies it without duplicates, writes its products and checks every figure against the PDF.
- **Install (Claude Code):** `/plugin marketplace add energia-lumera/skills`, then `/plugin install lumera@lumera-skills`. Or download the `.skill` file from [Releases](https://github.com/energia-lumera/skills/releases) and unzip it into `~/.claude/skills`.
- **Language:** the skill and its outputs are written in Spanish; Claude talks to you in your language. Labels can be bilingual (Spanish and English) for projects in the United States.
- **It is a pre-design**, not a construction document: a licensed professional must review and sign the final design.
- **Coming soon:** a financial evaluation skill.

---

## Licencia y crédito

[MIT](LICENSE): puedes usar, cambiar y compartir estas Skills, también en tu trabajo, conservando el aviso de la licencia. La ficha resumen lleva en su pie el crédito «Skill de prediseño FV de LUMERA».

Hecho por **LUMERA** · Energía en claro · [Instagram](https://www.instagram.com/energia.lumera/) · [TikTok](https://www.tiktok.com/@energia.lumera) · [YouTube](https://www.youtube.com/channel/UCH85DpUVFdPxOHiM71tf8mQ)

¿Encontraste un error o tienes una idea? Lee [cómo contribuir](CONTRIBUTING.md).

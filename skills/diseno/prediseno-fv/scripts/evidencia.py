"""La evidencia de una cifra: la página de la ficha con la cifra encuadrada, en PNG (desde la 1.3.0).

Uso:
    python evidencia.py --catalogo <carpeta> --equipo <código> --campo voc_v [--campo isc_a ...] [--salida <carpeta>]
    python evidencia.py --pdf <ficha.pdf> --pagina 2 --frase "Open Circuit Voltage" [--valor 49.72] [--salida x.png]

Con el catálogo, toma de su YAML la ficha, la página y la cita de cada campo, y la columna si la ficha trae varias
potencias. Sin catálogo, busca la frase en la página: sirve para lo que encontró el buscador de fichas.

Cada imagen muestra un recorte de la página con:
- la cifra, en un recuadro rojo grueso;
- la frase de la cita (su renglón), en un recuadro naranja delgado;
- en una tabla de varias potencias, el encabezado de la columna del equipo, también en naranja;
- abajo, el equipo, el campo, el valor, la ficha, la página y la cita.

Con --entera guarda además la página completa con los mismos recuadros.

La cifra se ubica como la comprueba el verificador del catálogo (`verificar_catalogo.py`): la cita en el texto de la
página, leído con `leer_pdf.py`, y la cifra en el renglón de la cita y, si la tabla tiene columnas, bajo su encabezado.
Si no la encuentra, lo dice y encuadra solo la cita; si la página es una imagen (escaneada), la guarda entera, sin
recuadro, para mirarla a ojo. Una cifra con `metodo: imagen` se revisó a ojo: va igual, sin recuadro.

Sale con código 1 si alguna cita no está en su página, y con 2 si falta un archivo o un campo.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from leer_pdf import Ficha, normalizar  # noqa: E402
from verificar_catalogo import (MAYOR, POCO_TEXTO, cabeza_sobre, celda, factores, igual, numeros,  # noqa: E402
                                rango_en_renglon, rotulo_de, ubicar, unidad, veces_en_pagina)

RAIZ_CATALOGO = 'catalogo.yaml'
ROJO = (214, 40, 40)
NARANJA = (240, 140, 0)
GRIS = (90, 90, 90)
MARGEN_PT = 36          # alrededor de lo encuadrado, en puntos
DPI = 200
# La unidad que se escribe junto al valor, por el final del nombre del campo (convenciones_yaml.md).
UNIDADES = (('_pct_c', '%/°C'), ('_mm2', 'mm²'), ('_kwh', 'kWh'), ('_kwp', 'kWp'), ('_kw', 'kW'), ('_kva', 'kVA'),
            ('_wh', 'Wh'), ('_w', 'W'), ('_kv', 'kV'), ('_v', 'V'), ('_ma', 'mA'), ('_ah', 'Ah'), ('_a', 'A'),
            ('_mm', 'mm'), ('_kg', 'kg'), ('_m', 'm'), ('_pct', '%'), ('_c', '°C'), ('_nm', 'N·m'), ('_hz', 'Hz'))


# ------------------------------------------------------------------ ubicar la cifra

def objetivos(campo: str, valor, cita: str, formula: str | None = None) -> list[list[float]]:
    """Las cifras que hay que encontrar en la página para un valor del catálogo, una lista por cifra del valor: en su
    escala (kW ↔ W, m ↔ mm), en la unidad mil veces mayor si la cita la escribe así («1.5 kV» por 1500 V) o, con una
    fórmula, las de la fórmula. Como las busca el verificador."""
    if isinstance(valor, bool) or isinstance(valor, str) or valor is None:
        return []
    if formula:
        return [[float(x) for x in re.findall(r'\d+(?:\.\d+)?', formula)]]
    salida = []
    en_cita = numeros(cita)
    u = unidad(campo)
    for v in (valor if isinstance(valor, list) else [valor]):
        if not isinstance(v, (int, float)) or isinstance(v, bool):
            continue
        escalas = [v * k for k in factores(campo)]
        hallados = [e for e in escalas if any(igual(n, e) for n in en_cita)]
        if not hallados and u and MAYOR.get(u[0]):
            hallados = [v / 1000]
        salida.append(hallados or escalas)
    return salida


def _solapan(a, b, holgura: float = 3.0) -> bool:
    """Dos cajas (x0, y0, x1, y1) en el mismo renglón: se solapan en alto, con holgura."""
    return min(a[3], b[3]) + holgura >= max(a[1], b[1])


UNIDAD_SUELTA = re.compile(r'^(?:[kKMm]?(?:W|Wp|Wh|V|VA|A|Ah|Hz)|Vdc|Vac|VDC|VAC|%|°C|℃|mm|cm|m|kg|g|N·?m|Nm|'
                           r'mm²|mm2|Ω|kΩ|MΩ|lb|in|ft)[.,;:)]?$')


def con_unidad(palabras: list, w) -> tuple[float, float, float, float]:
    """La caja de la cifra con su unidad, si va suelta justo a la derecha («90 V», «57.7 A»)."""
    alto = max(w[3] - w[1], 1.0)
    siguientes = sorted((p for p in palabras if p is not w and _solapan(p, w, 0.5) and 0 <= p[0] - w[2] <= 0.6 * alto),
                        key=lambda p: p[0])
    if siguientes and UNIDAD_SUELTA.match(normalizar(siguientes[0][4])):
        p = siguientes[0]
        return (w[0], min(w[1], p[1]), p[2], max(w[3], p[3]))
    return tuple(w[:4])


def _caja_celda(palabras: list, w) -> tuple[float, float, float, float]:
    """La caja de toda la celda de una palabra («57.7 A», «200 ~ 750 V»)."""
    x0, x1, _ = celda(palabras, w)
    dentro = [p for p in palabras if p[0] >= x0 - 0.5 and p[2] <= x1 + 0.5 and _solapan(p, w, 0.5)]
    return (x0, min(p[1] for p in dentro), x1, max(p[3] for p in dentro))


def _en_columna(ficha: Ficha, pagina: int, palabras: list, cita: str, metas: list[list[float]], encabezado: str,
                con: str | None, fila: str | None) -> tuple[list, list, str]:
    """La cifra bajo su columna, con las reglas de comprobar_columna del verificador: el renglón de su `fila` o del
    rótulo de la cita; bajo el encabezado o su celda, o centrada entre dos encabezados con `con`. Devuelve (cajas de la
    cifra, cajas de los encabezados, detalle); sin cifra, ([], [], por qué)."""
    planas = [m for lista in metas for m in lista]
    valores = [w for w in palabras if any(igual(n, m) for n in numeros(w[4]) for m in planas)]
    cabezas = ubicar(palabras, encabezado)
    if not cabezas:
        return [], [], f'no se encontró el encabezado «{encabezado}»: se encuadra la cita'
    vecinas = ubicar(palabras, con) if con else []
    if con and not vecinas:
        return [], [], f'no se encontró el encabezado «{con}»: se encuadra la cita'
    en_fila = []
    if fila:
        for _, y0, _, y1 in ficha.buscar(pagina, fila):
            en_fila += [w for w in valores if y0 - 3 <= (w[1] + w[3]) / 2 <= y1 + 3]
    else:
        rotulo = rotulo_de(cita)
        if len(rotulo) >= 4:
            for _, y0, _, y1 in ficha.buscar(pagina, rotulo):
                en_fila += [w for w in valores if y0 - 3 <= (w[1] + w[3]) / 2 <= y1 + 3]
        if not en_fila and veces_en_pagina(ficha, pagina, cita) == 1:
            for _, y0, _, y1 in ficha.buscar(pagina, cita):
                en_fila += [w for w in valores if y0 - 3 <= (w[1] + w[3]) / 2 <= y1 + 3]
    extremos = (metas[0], metas[-1]) if len(metas) >= 2 else None
    for w in en_fila or valores:
        x0, x1, _ = celda(palabras, w)
        puntos = ((w[0] + w[2]) / 2, (x0 + x1) / 2, *rango_en_renglon(palabras, w, extremos))
        h, _ = cabeza_sobre(palabras, cabezas, w, encabezado)
        if h is None:
            continue
        if con:
            v, _ = cabeza_sobre(palabras, vecinas, w, con)
            if v is None:
                continue
            c1, c2 = (h[0] + h[2]) / 2, (v[0] + v[2]) / 2
            bien = min(abs(x - (c1 + c2) / 2) for x in puntos) <= 0.3 * abs(c1 - c2)
            cabezas_dibujo, que = [h[:4], v[:4]], f'celda compartida de «{encabezado}» y «{con}»'
        else:
            c0, c1_, _ = celda(palabras, h)
            tramos = [(a - max(3.0, 0.25 * (b - a)), b + max(3.0, 0.25 * (b - a))) for a, b in ((h[0], h[2]), (c0, c1_))]
            bien = any(a <= x <= b for a, b in tramos for x in puntos)
            cabezas_dibujo, que = [h[:4]], f'columna «{encabezado}»'
        if bien:
            # Un rango («200 ~ 750 V», «313.6 V ~ 403.2 V»): toda la celda y la de su otro extremo, en el renglón.
            cajas = [_caja_celda(palabras, w)]
            if extremos:
                for p in palabras:
                    if p is not w and _solapan(p, w, 0.5) and 0 <= p[0] - x1 <= 2.5 * max(w[3] - w[1], 1.0) and \
                            any(igual(n, o) for n in numeros(p[4]) for o in extremos[1]):
                        cajas.append(_caja_celda(palabras, p))
            return cajas, cabezas_dibujo, que
    return [], [], f'la cifra no quedó bajo «{encabezado}»: se encuadra la cita'


def ubicar_cifra(ficha: Ficha, pagina: int, cita: str, campo: str = '', valor=None, col=None,
                 encabezado_equipo: str | None = None, formula: str | None = None) -> dict:
    """Dónde está la cifra en la página, como la comprueba el verificador.

    col es el del campo en el catálogo: None, true (la columna del equipo, encabezado_equipo), {con: …} (celda
    compartida) o {encabezado: …, fila: …}. Devuelve {'estado', 'renglon', 'cifra', 'encabezado', 'detalle'} con
    cajas (x0, y0, x1, y1) en puntos, origen arriba a la izquierda. estado: «cifra» (encontró la cifra), «cita» (solo
    la cita), «imagen» (la página no tiene texto) o «no-esta» (la cita no está en la página)."""
    salida = {'estado': 'no-esta', 'renglon': [], 'cifra': [], 'encabezado': [], 'detalle': ''}
    if len(normalizar(ficha.texto(pagina))) < POCO_TEXTO:
        salida.update(estado='imagen', detalle='la página es una imagen: la cifra se mira a ojo')
        return salida
    renglon = ficha.buscar(pagina, cita) if cita else []
    if not renglon:
        salida['detalle'] = f'la cita no está en la página {pagina}'
        return salida
    salida.update(estado='cita', renglon=renglon)
    metas = objetivos(campo, valor, cita, formula)
    if not metas:
        salida['detalle'] = 'un texto o un sí/no: la evidencia es la cita'
        return salida
    palabras = ficha.palabras(pagina)
    if col:
        encabezado = (col.get('encabezado') if isinstance(col, dict) else None) or encabezado_equipo
        con = col.get('con') if isinstance(col, dict) else None
        fila = col.get('fila') if isinstance(col, dict) else None
        if encabezado:
            cifra, cabezas, detalle = _en_columna(ficha, pagina, palabras, cita, metas, encabezado, con, fila)
            if fila:
                salida['renglon'] = renglon + ficha.buscar(pagina, fila)
            if cifra:
                salida.update(estado='cifra', cifra=cifra, encabezado=cabezas, detalle=detalle)
            else:
                salida['detalle'] = detalle
            return salida
    # Sin columnas: la cifra dentro de la caja de la cita o, si no, en su renglón.
    planas = [m for lista in metas for m in lista]
    en_renglon = [w for w in palabras if any(igual(n, m) for n in numeros(w[4]) for m in planas)
                  and any(_solapan(w, r) for r in renglon)]
    dentro = [w for w in en_renglon if any(w[0] >= r[0] - 1 and w[2] <= r[2] + 1 and _solapan(w, r, 1.0)
                                           for r in renglon)]
    elegidas = dentro or en_renglon
    if elegidas:
        salida.update(estado='cifra', cifra=[con_unidad(palabras, w) for w in elegidas],
                      detalle='en el renglón de la cita')
    else:
        salida['detalle'] = 'la cifra no está como palabra en el renglón de la cita: se encuadra la cita'
    return salida


# ------------------------------------------------------------------ dibujar

def _fuente(tam: int):
    from PIL import ImageFont
    try:
        import matplotlib
        ruta = Path(matplotlib.get_data_path()) / 'fonts' / 'ttf' / 'DejaVuSans.ttf'
        return ImageFont.truetype(str(ruta), tam)
    except Exception:  # noqa: BLE001 — sin matplotlib, la letra de Pillow
        return ImageFont.load_default()


def unidad_de(campo: str) -> str:
    for sufijo, simbolo in UNIDADES:
        if campo.endswith(sufijo):
            return simbolo
    return ''


def texto_valor(valor, campo: str) -> str:
    u = unidad_de(campo)
    if isinstance(valor, bool):
        return 'sí' if valor else 'no'
    if isinstance(valor, list):
        return ' a '.join(f'{v:g}' if isinstance(v, (int, float)) else str(v) for v in valor) + (f' {u}' if u else '')
    if isinstance(valor, (int, float)):
        return f'{valor:g}' + (f' {u}' if u else '')
    return str(valor)


def dibujar(ficha: Ficha, pagina: int, hallado: dict, leyenda: list[str], salida: Path, entera: bool = False,
            dpi: int = DPI) -> list[Path]:
    """Guarda el recorte (y, con entera, la página completa) con los recuadros y la leyenda abajo."""
    from PIL import ImageDraw
    escala = dpi / 72
    pdf_pagina = ficha._pdf[pagina - 1]
    try:
        imagen = pdf_pagina.render(scale=escala).to_pil().convert('RGB')
        ancho_pt, alto_pt = pdf_pagina.get_size()
    finally:
        pdf_pagina.close()
    trazo = max(2, round(escala * 1.0))
    dibujo = ImageDraw.Draw(imagen)
    # Cada recuadro va por fuera de su texto, sin taparlo: la holgura más el grosor del trazo.
    for cajas, color, grosor, (hx, hy) in ((hallado['renglon'], NARANJA, trazo, (2.0, 2.0)),
                                           (hallado['encabezado'], NARANJA, trazo, (2.0, 2.0)),
                                           (hallado['cifra'], ROJO, trazo + 2, (1.5, 2.5))):
        for x0, y0, x1, y1 in cajas:
            dibujo.rectangle([x0 * escala - hx * escala - grosor, y0 * escala - hy * escala - grosor,
                              x1 * escala + hx * escala + grosor, y1 * escala + hy * escala + grosor],
                             outline=color, width=grosor)
    cajas = hallado['renglon'] + hallado['encabezado'] + hallado['cifra']
    guardadas = []
    if cajas:
        x0 = max(0.0, min(c[0] for c in cajas) - MARGEN_PT)
        y0 = max(0.0, min(c[1] for c in cajas) - MARGEN_PT)
        x1 = min(ancho_pt, max(c[2] for c in cajas) + MARGEN_PT)
        y1 = min(alto_pt, max(c[3] for c in cajas) + MARGEN_PT)
        # Un recorte angosto se ensancha: que se lea el renglón entero alrededor de la cifra.
        if x1 - x0 < 0.6 * ancho_pt:
            extra = (0.6 * ancho_pt - (x1 - x0)) / 2
            x0, x1 = max(0.0, x0 - extra), min(ancho_pt, x1 + extra)
        recorte = imagen.crop((round(x0 * escala), round(y0 * escala), round(x1 * escala), round(y1 * escala)))
    else:
        recorte = imagen
    guardadas.append(_con_leyenda(recorte, leyenda, salida))
    if entera and cajas:
        guardadas.append(_con_leyenda(imagen, leyenda, salida.with_name(salida.stem + '-pagina' + salida.suffix)))
    return guardadas


def _partir(linea: str, fuente, ancho: int) -> list[str]:
    """Los renglones de una línea de la leyenda que caben en el ancho, medidos con su letra. Una palabra más larga que
    el renglón (el nombre de un archivo) se parte donde llegue."""
    def mide(t: str) -> float:
        return fuente.getlength(t) if hasattr(fuente, 'getlength') else 7 * len(t)
    renglones, actual = [], ''
    for palabra in linea.split(' '):
        prueba = f'{actual} {palabra}' if actual else palabra
        if mide(prueba) <= ancho:
            actual = prueba
            continue
        if actual:
            renglones.append(actual)
        while mide(palabra) > ancho:
            corte = max(1, max(i for i in range(1, len(palabra) + 1) if mide(palabra[:i]) <= ancho))
            renglones.append(palabra[:corte])
            palabra = palabra[corte:]
        actual = palabra
    renglones.append(actual)
    return renglones


def _con_leyenda(imagen, leyenda: list[str], salida: Path) -> Path:
    from PIL import Image, ImageDraw
    tam = max(14, imagen.width // 55)
    fuente = _fuente(tam)
    renglones = [r for linea in leyenda for r in _partir(linea, fuente, imagen.width - round(1.6 * tam))]
    alto_leyenda = (len(renglones) + 1) * round(tam * 1.35)
    lienzo = Image.new('RGB', (imagen.width, imagen.height + alto_leyenda), 'white')
    lienzo.paste(imagen, (0, 0))
    d = ImageDraw.Draw(lienzo)
    d.line([(0, imagen.height), (imagen.width, imagen.height)], fill=GRIS, width=2)
    y = imagen.height + round(tam * 0.6)
    for i, r in enumerate(renglones):
        d.text((round(tam * 0.8), y), r, fill=(0, 0, 0) if i == 0 else GRIS, font=fuente)
        y += round(tam * 1.35)
    salida.parent.mkdir(parents=True, exist_ok=True)
    lienzo.save(salida)
    return salida


# ------------------------------------------------------------------ catálogo

def equipos(carpeta: Path) -> dict[str, list[tuple[Path, dict]]]:
    """{código: [(ruta, datos)]}: un YAML por equipo, en cualquier subcarpeta; sin código, el nombre del archivo."""
    salida: dict[str, list[tuple[Path, dict]]] = {}
    for ruta in sorted(carpeta.rglob('*.yaml')):
        if ruta.parent == carpeta and ruta.name == RAIZ_CATALOGO:
            continue
        try:
            datos = yaml.safe_load(ruta.read_text(encoding='utf-8'))
        except (yaml.YAMLError, UnicodeDecodeError):
            continue
        if isinstance(datos, dict) and datos.get('tipo'):
            clave = str(datos['codigo']).strip() if datos.get('codigo') not in (None, '') else ruta.stem
            salida.setdefault(clave, []).append((ruta, datos))
    return salida


def carpeta_fichas(catalogo: Path, fichas: Path | None) -> Path:
    if fichas:
        return fichas
    conf = {}
    if (catalogo / RAIZ_CATALOGO).exists():
        conf = yaml.safe_load((catalogo / RAIZ_CATALOGO).read_text(encoding='utf-8')) or {}
    if not conf.get('fichas'):
        sys.exit(f'ERROR: el {RAIZ_CATALOGO} del catálogo no dice dónde están las fichas («fichas:»); usa --fichas')
    return (catalogo / str(conf['fichas'])).resolve()


def entradas_de(datos: dict, campo: str, vac: float | None) -> list[tuple[str, dict]]:
    """[(etiqueta, entrada)] del campo: de `campos` o, si es de una tensión, de cada variante AC (o de la pedida)."""
    salida = []
    e = (datos.get('campos') or {}).get(campo)
    if isinstance(e, dict):
        salida.append((campo, e))
    for v in datos.get('variantes_ac') or []:
        if not isinstance(v, dict) or not isinstance(v.get(campo), dict):
            continue
        t = (v.get('vac_v') or {}).get('valor') if isinstance(v.get('vac_v'), dict) else None
        if vac is not None and (t is None or not igual(float(t), float(vac))):
            continue
        salida.append((f'{campo} a {t:g} V' if isinstance(t, (int, float)) else campo, v[campo]))
    return salida


def evidencia_de_campo(fichas: Path, codigo: str, datos: dict, campo: str, etiqueta: str, entrada: dict,
                       salida: Path, entera: bool = False, dpi: int = DPI, abiertas: dict | None = None) -> dict:
    """Ubica y dibuja la evidencia de un campo del catálogo. Devuelve lo hallado, con 'archivos' y 'ficha'."""
    abiertas = {} if abiertas is None else abiertas
    valor, pagina, cita = entrada.get('valor'), entrada.get('pagina'), str(entrada.get('cita') or '')
    nombre = datos.get('nombre') or datos.get('producto') or codigo
    if valor is None:
        return {'estado': 'sin-dato', 'detalle': entrada.get('nota') or 'la ficha no trae el dato', 'archivos': []}
    ruta = str(entrada.get('fuente') or datos.get('ficha') or '')
    pdf = fichas / ruta
    if not ruta or not pdf.is_file():
        return {'estado': 'sin-ficha', 'detalle': f'no está la ficha {pdf}', 'archivos': []}
    if pdf not in abiertas:
        abiertas[pdf] = Ficha(pdf)
    ficha = abiertas[pdf]
    col = entrada.get('col')
    if entrada.get('metodo') == 'imagen':
        hallado = {'estado': 'imagen', 'renglon': [], 'cifra': [], 'encabezado': [],
                   'detalle': 'leída de una imagen de la ficha: revisada a ojo'}
    else:
        hallado = ubicar_cifra(ficha, int(pagina), cita, campo, valor, col,
                               (datos.get('columna') or {}).get('encabezado'), entrada.get('formula'))
    # el código, solo si el nombre no lo dice ya; una cifra calculada, con su fórmula («2 (8/4)»)
    quien = nombre if str(codigo) in str(nombre) else f'{nombre} ({codigo})'
    formula = f' ({entrada["formula"]})' if entrada.get('formula') else ''
    leyenda = [f'{quien} · {etiqueta} = {texto_valor(valor, campo)}{formula}',
               f'{Path(ruta).name}, página {pagina} · «{cita}»']
    if hallado['encabezado']:
        leyenda.append(hallado['detalle'][:1].upper() + hallado['detalle'][1:])
    if hallado['estado'] != 'cifra':
        leyenda.append(hallado['detalle'][:1].upper() + hallado['detalle'][1:])
    archivo = salida / f'{_seguro(codigo)}-{_seguro(etiqueta)}.png'
    hallado['archivos'] = [str(p) for p in dibujar(ficha, int(pagina), hallado, leyenda, archivo, entera, dpi)]
    hallado['ficha'] = ruta
    return hallado


def _seguro(texto: str) -> str:
    return re.sub(r'[^A-Za-z0-9._-]+', '-', str(texto)).strip('-') or 'campo'


# ------------------------------------------------------------------ programa

def main() -> int:
    sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description='La página de la ficha con la cifra encuadrada, en PNG.')
    ap.add_argument('--catalogo', type=Path, help='carpeta del catálogo verificado')
    ap.add_argument('--fichas', type=Path, help='carpeta de las fichas (por defecto, la del catalogo.yaml)')
    ap.add_argument('--equipo', help='código del equipo en el catálogo (o el nombre de su archivo, sin .yaml)')
    ap.add_argument('--campo', action='append', default=[], help='campo del equipo (se puede repetir); sin él, todos')
    ap.add_argument('--vac', type=float, help='la tensión AC, para los campos de una variante del inversor')
    ap.add_argument('--pdf', type=Path, help='sin catálogo: la ficha')
    ap.add_argument('--pagina', type=int, help='sin catálogo: la página, desde 1')
    ap.add_argument('--frase', help='sin catálogo: la frase que se encuadra')
    ap.add_argument('--valor', type=float, action='append', help='sin catálogo: la cifra que se encuadra en rojo')
    ap.add_argument('--salida', type=Path, default=Path('evidencia'),
                    help='carpeta de las imágenes (con --pdf, también un archivo .png)')
    ap.add_argument('--entera', action='store_true', help='guarda además la página completa')
    ap.add_argument('--dpi', type=int, default=DPI)
    args = ap.parse_args()

    if args.pdf:
        if not args.pdf.is_file() or not args.pagina or not args.frase:
            print('ERROR: --pdf necesita el archivo, --pagina y --frase', file=sys.stderr)
            return 2
        salida = args.salida if args.salida.suffix.lower() == '.png' else args.salida / f'{_seguro(args.pdf.stem)}-p{args.pagina}.png'
        valor = (args.valor[0] if len(args.valor) == 1 else args.valor) if args.valor else None
        with Ficha(args.pdf) as ficha:
            hallado = ubicar_cifra(ficha, args.pagina, args.frase, '', valor)
            leyenda = [f'{args.pdf.name}, página {args.pagina} · «{args.frase}»']
            if hallado['estado'] != 'cifra' and valor is not None or hallado['estado'] in ('imagen', 'no-esta'):
                leyenda.append(hallado['detalle'][:1].upper() + hallado['detalle'][1:])
            archivos = dibujar(ficha, args.pagina, hallado, leyenda, salida, args.entera, args.dpi)
        print(f'{hallado["estado"]}: {hallado["detalle"]}')
        for a in archivos:
            print(f'  {a}')
        return 1 if hallado['estado'] == 'no-esta' else 0

    if not args.catalogo or not args.equipo:
        print('ERROR: usa --catalogo y --equipo, o --pdf, --pagina y --frase', file=sys.stderr)
        return 2
    hallados = equipos(args.catalogo).get(args.equipo, [])
    if len(hallados) != 1:
        print(f'ERROR: {args.equipo} ' + ('no está en el catálogo' if not hallados else 'está repetido en el catálogo'),
              file=sys.stderr)
        return 2
    _, datos = hallados[0]
    fichas = carpeta_fichas(args.catalogo, args.fichas)
    campos = args.campo or list((datos.get('campos') or {}).keys())
    abiertas: dict = {}
    peor = 0
    try:
        for campo in campos:
            entradas = entradas_de(datos, campo, args.vac)
            if not entradas:
                print(f'{campo}: no está en {args.equipo}')
                peor = max(peor, 2)
                continue
            for etiqueta, entrada in entradas:
                r = evidencia_de_campo(fichas, args.equipo, datos, campo, etiqueta, entrada, args.salida,
                                       args.entera, args.dpi, abiertas)
                print(f'{etiqueta}: {r["estado"]} · {r["detalle"]}')
                for a in r['archivos']:
                    print(f'  {a}')
                if r['estado'] == 'no-esta':
                    peor = max(peor, 1)
                elif r['estado'] == 'sin-ficha':
                    peor = max(peor, 2)
    finally:
        for f in abiertas.values():
            f.cerrar()
    return peor


if __name__ == '__main__':
    sys.exit(main())

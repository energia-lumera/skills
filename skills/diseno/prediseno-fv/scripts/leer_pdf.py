"""Lee el texto de las fichas técnicas en PDF, con PDFium (pypdfium2).

Lo usan el indexador del buscador de fichas y el verificador del catálogo de equipos.
pypdfium2 se publica con licencia BSD-3-Clause o Apache-2.0, y trae PDFium, de licencias
permisivas: se puede repartir con la skill.

El texto sale por renglones, de arriba abajo y de izquierda a derecha, como se lee una
tabla: el rótulo de una fila queda junto a sus cifras. Así se arma:

1. Palabras: las letras seguidas, en el orden del PDF, hasta un espacio, un cambio de línea
   base o un salto hacia atrás. Un superíndice o un subíndice (4mm², Voc) sigue en el
   renglón de la letra anterior. Una letra dibujada dos veces en el mismo lugar (la
   negrita falsa de algunas fichas) se lee una vez.
2. Renglones: las palabras derechas cuya línea base está a menos de medio tamaño de letra
   de la palabra anterior del renglón. El texto girado va en renglones aparte, ubicados
   por su posición en la página.

Lo que no hace: no lee imágenes (una página escaneada no tiene texto: para leerla, guárdala
con `imagen` y mírala) y no distingue el texto tapado por un dibujo, que también sale.

Para mirar una página:
    python leer_pdf.py <ficha.pdf> <página> [--imagen salida.png] [--dpi 150]
"""

from __future__ import annotations

import argparse
import ctypes
import math
import re
import sys
import unicodedata
from pathlib import Path
from typing import NamedTuple

import pypdfium2 as pdfium
import pypdfium2.raw as raw

GUIONES = str.maketrans({'−': '-', '–': '-', '—': '-', '‐': '-', '‑': '-'})
# Marcas de PDFium que no son letras: guion de fin de renglón y similares.
NO_LETRAS = {0x02, 0xFFFE, 0xFEFF}
# Un espacio que no separa dos cifras: se puede quitar sin juntar dos números.
ESPACIO_SIN_CIFRAS = re.compile(r'(?<!\d) | (?!\d)')

TOL_PALABRA = 0.3   # una palabra sigue si su línea base cambia menos que esto × tamaño
TOL_RENGLON = 0.5   # un renglón sigue si la línea base cambia menos que esto × tamaño
TOL_DOBLE = 0.1     # una letra igual a menos de esto × tamaño de otra es la misma, dibujada dos veces
TAM_INDICE = 0.85   # una letra más pequeña que esto × la anterior, pegada a ella, es un superíndice o subíndice


def normalizar(texto: str) -> str:
    """NFKC (ligaduras, ℃, paréntesis anchos), guiones y espacios uniformes."""
    texto = unicodedata.normalize('NFKC', texto).translate(GUIONES)
    return re.sub(r'\s+', ' ', texto).strip()


def compactar(texto: str) -> str:
    """Sin espacios, salvo los que separan dos cifras: «8/16 cadenas» = «8/16cadenas», «1 100» ≠ «1100»."""
    return ESPACIO_SIN_CIFRAS.sub('', texto)


class Palabra(NamedTuple):
    """Una palabra y su caja, en puntos, con el origen arriba a la izquierda de la página."""
    x0: float
    y0: float
    x1: float
    y1: float
    texto: str


class _Letra(NamedTuple):
    c: str
    u0: float      # inicio y fin a lo largo del renglón
    u1: float
    v: float       # línea base, hacia abajo
    tam: float     # tamaño de la letra, en puntos
    giro: int      # 0 derecha; 1, 2 y 3: 90°, 180° y 270°
    caja: tuple[float, float, float, float]
    objeto: int    # el objeto de texto del PDF del que sale


class _Palabra(NamedTuple):
    u0: float
    u1: float
    v: float
    tam: float
    giro: int
    caja: tuple[float, float, float, float]
    texto: str


def _letras(pagina) -> list[_Letra | None]:
    """Las letras de la página en el orden del PDF; None donde hay un espacio."""
    _, alto = pagina.get_size()
    tp = pagina.get_textpage()
    try:
        x, y = ctypes.c_double(), ctypes.c_double()
        izq, der, aba, arr = (ctypes.c_double() for _ in range(4))
        m = raw.FS_MATRIX()
        salida: list[_Letra | None] = []
        for i in range(tp.count_chars()):
            u = raw.FPDFText_GetUnicode(tp, i)
            if not u:
                continue
            c = chr(u)
            if c.isspace() or u in NO_LETRAS:
                salida.append(None)
                continue
            raw.FPDFText_GetCharOrigin(tp, i, ctypes.byref(x), ctypes.byref(y))
            raw.FPDFText_GetCharBox(tp, i, ctypes.byref(izq), ctypes.byref(der), ctypes.byref(aba), ctypes.byref(arr))
            raw.FPDFText_GetMatrix(tp, i, ctypes.byref(m))
            # El tamaño del PDF (Tf) va multiplicado por la escala de la matriz del texto.
            tam = (raw.FPDFText_GetFontSize(tp, i) or 1.0) * (math.hypot(m.c, m.d) or 1.0)
            giro = round(math.degrees(math.atan2(m.b, m.a)) / 90) % 4
            X, Y = x.value, alto - y.value
            caja = (izq.value, alto - arr.value, der.value, alto - aba.value)
            x0, y0, x1, y1 = caja
            if giro == 0:
                u0, u1, v = x0, x1, Y
            elif giro == 1:    # se lee hacia arriba
                u0, u1, v = -y1, -y0, -X
            elif giro == 2:    # al revés
                u0, u1, v = -x1, -x0, -Y
            else:              # se lee hacia abajo
                u0, u1, v = y0, y1, X
            objeto = ctypes.cast(raw.FPDFText_GetTextObject(tp, i), ctypes.c_void_p).value or 0
            salida.append(_Letra(c, u0, u1, v, max(tam, 0.1), giro, caja, objeto))
        return salida
    finally:
        tp.close()


def _palabras(letras: list[_Letra | None]) -> list[_Palabra]:
    salida: list[_Palabra] = []
    actual: list[_Letra] = []
    vistas: dict[tuple, list[_Letra]] = {}
    anterior: _Letra | None = None

    def cerrar() -> None:
        if actual:
            cajas = [le.caja for le in actual]
            salida.append(_Palabra(min(le.u0 for le in actual), max(le.u1 for le in actual), actual[0].v,
                                   max(le.tam for le in actual), actual[0].giro,
                                   (min(c[0] for c in cajas), min(c[1] for c in cajas),
                                    max(c[2] for c in cajas), max(c[3] for c in cajas)),
                                   ''.join(le.c for le in actual)))
            actual.clear()

    for le in letras:
        if le is None:
            cerrar()
            continue
        # Negrita falsa: la misma letra otra vez, casi en el mismo lugar, desde otro objeto de texto.
        # Del mismo objeto no: PDFium separa una ligadura («ﬀ») en letras con la misma caja.
        celda = (le.c, le.giro, int(le.u0), int(le.v))
        doble = False
        for du in (-1, 0, 1):
            for dv in (-1, 0, 1):
                for otra in vistas.get((le.c, le.giro, celda[2] + du, celda[3] + dv), ()):
                    lim = TOL_DOBLE * le.tam
                    if (otra.objeto != le.objeto and abs(otra.u0 - le.u0) < lim and abs(otra.u1 - le.u1) < lim
                            and abs(otra.v - le.v) < lim):
                        doble = True
        if doble:
            continue
        vistas.setdefault(celda, []).append(le)
        # Superíndice o subíndice: más pequeño, junto a la letra anterior y algo más arriba o abajo.
        if (anterior and le.giro == anterior.giro and le.tam < TAM_INDICE * anterior.tam
                and abs(le.v - anterior.v) < 0.9 * anterior.tam
                and -0.3 * anterior.tam < le.u0 - anterior.u1 < anterior.tam):
            le = le._replace(v=anterior.v, tam=anterior.tam)
        anterior = le
        if actual:
            p = actual[-1]
            t = max(p.tam, le.tam)
            if le.giro != p.giro or abs(le.v - p.v) > TOL_PALABRA * t or le.u0 < p.u0 - 0.3 * t:
                cerrar()
        actual.append(le)
    cerrar()
    return salida


def _renglones(palabras: list[_Palabra]) -> list[list[_Palabra]]:
    """Renglones de arriba abajo; en cada uno, las palabras de izquierda a derecha."""
    filas: list[tuple[float, list[_Palabra]]] = []   # (arriba, palabras)
    actual: list[_Palabra] = []
    for w in sorted((w for w in palabras if w.giro == 0), key=lambda w: (w.v, w.u0)):
        if actual and abs(w.v - actual[-1].v) <= TOL_RENGLON * min(w.tam, actual[0].tam):
            actual.append(w)
        else:
            if actual:
                filas.append((actual[0].v, actual))
            actual = [w]
    if actual:
        filas.append((actual[0].v, actual))
    # El texto girado: un renglón por línea, ubicado por la parte de arriba de su caja.
    giradas: dict[tuple[int, int], list[_Palabra]] = {}
    for w in palabras:
        if w.giro != 0:
            giradas.setdefault((w.giro, round(w.v)), []).append(w)
    for grupo in giradas.values():
        filas.append((min(w.caja[1] for w in grupo), grupo))
    filas.sort(key=lambda f: f[0])
    return [sorted(f[1], key=lambda w: w.u0) for f in filas]


class Ficha:
    """Un PDF abierto. Las páginas se cuentan desde 1, como en el visor."""

    def __init__(self, ruta: str | Path):
        self.ruta = Path(ruta)
        self._pdf = pdfium.PdfDocument(str(self.ruta))
        self._renglones: dict[int, list[list[_Palabra]]] = {}

    def __enter__(self) -> Ficha:
        return self

    def __exit__(self, *_) -> None:
        self.cerrar()

    def cerrar(self) -> None:
        self._pdf.close()

    def __len__(self) -> int:
        return len(self._pdf)

    def renglones(self, numero: int) -> list[list[_Palabra]]:
        if numero not in self._renglones:
            if not 1 <= numero <= len(self):
                raise IndexError(f'la ficha tiene {len(self)} páginas, no {numero}')
            pagina = self._pdf[numero - 1]
            try:
                self._renglones[numero] = _renglones(_palabras(_letras(pagina)))
            finally:
                pagina.close()
        return self._renglones[numero]

    def texto(self, numero: int) -> str:
        """El texto de la página, un renglón por línea."""
        return '\n'.join(' '.join(w.texto for w in fila) for fila in self.renglones(numero))

    def palabras(self, numero: int) -> list[Palabra]:
        """Las palabras de la página con su caja, en el orden del texto."""
        return [Palabra(*w.caja, w.texto) for fila in self.renglones(numero) for w in fila]

    def buscar(self, numero: int, frase: str) -> list[tuple[float, float, float, float]]:
        """Las cajas donde está la frase: una por renglón que ocupa. Sin distinguir mayúsculas.

        Busca primero la frase tal cual (normalizada) y, si no está, sin contar los espacios
        que no separan dos cifras, como compara el verificador.
        """
        for modo in (normalizar, lambda t: compactar(normalizar(t))):
            aguja = modo(frase).lower()
            if not aguja:
                return []
            tramos, partes, pos = [], [], 0
            previo = ''
            for i, fila in enumerate(self.renglones(numero)):
                for w in fila:
                    t = modo(w.texto).lower()
                    if not t:
                        continue
                    if partes and (modo is normalizar or (previo[-1:].isdigit() and t[:1].isdigit())):
                        partes.append(' ')
                        pos += 1
                    tramos.append((pos, pos + len(t), i, w))
                    partes.append(t)
                    pos += len(t)
                    previo = t
            pajar = ''.join(partes)
            cajas = []
            inicio = pajar.find(aguja)
            while inicio >= 0:
                fin = inicio + len(aguja)
                por_fila: dict[int, list[_Palabra]] = {}
                for a, b, i, w in tramos:
                    if a < fin and b > inicio:
                        por_fila.setdefault(i, []).append(w)
                for ws in por_fila.values():
                    cajas.append((min(w.caja[0] for w in ws), min(w.caja[1] for w in ws),
                                  max(w.caja[2] for w in ws), max(w.caja[3] for w in ws)))
                inicio = pajar.find(aguja, inicio + 1)
            if cajas:
                return cajas
        return []

    def imagen(self, numero: int, salida: str | Path, dpi: int = 150) -> Path:
        """Guarda la página como PNG (necesita Pillow, que llega con matplotlib)."""
        pagina = self._pdf[numero - 1]
        try:
            pagina.render(scale=dpi / 72).to_pil().save(salida)
        finally:
            pagina.close()
        return Path(salida)


def main() -> int:
    sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description='Muestra el texto de una página de un PDF, como lo leen el '
                                             'buscador y el verificador.')
    ap.add_argument('pdf', type=Path)
    ap.add_argument('pagina', type=int)
    ap.add_argument('--imagen', type=Path, help='guarda además la página como PNG')
    ap.add_argument('--dpi', type=int, default=150)
    args = ap.parse_args()
    with Ficha(args.pdf) as ficha:
        print(ficha.texto(args.pagina))
        if args.imagen:
            print(f'\nImagen: {ficha.imagen(args.pagina, args.imagen, args.dpi)}', file=sys.stderr)
    return 0


if __name__ == '__main__':
    sys.exit(main())

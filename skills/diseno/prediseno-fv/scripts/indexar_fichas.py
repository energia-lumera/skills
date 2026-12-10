"""Arma el índice de búsqueda de las fichas técnicas: una fila por cada página con texto.

Uso:
    python indexar_fichas.py --fichas <carpeta fichas> --salida <archivo .sqlite>

Usa SQLite FTS5, que viene con Python, y el texto de leer_pdf.py (PDFium). Sin red, sin
APIs y sin modelos: la búsqueda es por palabras (BM25). El texto se normaliza (NFKC) para
que las ligaduras de los PDF («Eﬃciency») se encuentren como «Efficiency», y el tokenizador
quita las tildes («tensión» = «tension»).

Cada página lleva su archivo, su número y, si las fichas van en carpetas
<tipo>/<marca>/<archivo>.pdf, el tipo de equipo y la marca. Si la carpeta de las fichas
tiene INDICE.csv (separado por «;», con las columnas archivo, producto, documento y una que
empiece por «codigo»), cada página lleva también los códigos, productos y tipo de documento
de su ficha, y el nombre del producto se busca con más peso. Un nombre pegado («CrossRail»)
se busca también por sus partes («Cross», «Rail»).

Las páginas que son imagen (escaneadas, o con la tabla como imagen) entran con su
transcripción: un .md por PDF en la carpeta de transcripciones (por defecto, la carpeta
«transcripciones» junto al índice), con «archivo:» en su encabezado y una sección
«## Página N» por página. Su texto se suma al que tenga la página, y la página queda en la
tabla «paginas_de_imagen»: el buscador la marca «leída de imagen», para revisar la cifra en
el PDF. Una transcripción que no corresponde a ninguna página detiene el índice: así se
nota si un PDF cambió de nombre. Las páginas sin texto y sin transcripción no entran.

Una página con poco texto propio (menos de POCO_TEXTO letras) puede ser imagen con solo un
título encima. Si no está transcrita ni anotada en «revisadas.yaml» (en la misma carpeta de
transcripciones: archivo, pagina y motivo de cada página que se miró y no necesita
transcripción, como una portada), queda listada para revisarla. Es un aviso: el índice se
escribe igual.
"""

from __future__ import annotations

import argparse
import csv
import datetime
import os
import re
import sqlite3
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from leer_pdf import Ficha, normalizar  # noqa: E402

MIN_CARACTERES = 30
POCO_TEXTO = 80
JUNTURA = re.compile(r'(?<=[a-z])(?=[A-Z])')


def partes_pegadas(nombre: str) -> list[str]:
    """Las partes de los nombres pegados («CrossRail» → Cross, Rail), de 3 letras o más.

    Un producto suele pegar la palabra común a su marca: así «riel» encuentra el CrossRail.
    Solo parte donde una minúscula va seguida de una mayúscula: «LONGi» y «SUN2000» quedan
    enteros.
    """
    extra: list[str] = []
    for palabra in re.findall(r'[^\W\d_]+', nombre):
        trozos = [t for t in JUNTURA.split(palabra) if len(t) >= 3]
        if len(trozos) > 1:
            extra.extend(trozos)
    return extra


def leer_transcripciones(carpeta: Path) -> dict[tuple[str, int], str]:
    """{(archivo, página): texto} de las transcripciones de la carpeta (un .md por PDF)."""
    import yaml

    textos: dict[tuple[str, int], str] = {}
    if not carpeta.is_dir():
        return textos
    for md in sorted(carpeta.rglob('*.md')):
        bruto = md.read_text(encoding='utf-8')
        partes = bruto.split('---', 2)
        if not bruto.startswith('---') or len(partes) < 3:
            sys.exit(f'{md}: falta el encabezado con «archivo:»')
        cabeza = yaml.safe_load(partes[1]) or {}
        archivo = cabeza.get('archivo')
        if not archivo:
            sys.exit(f'{md}: falta «archivo:» en el encabezado')
        secciones = re.split(r'^## Página (\d+)[ \t]*$', partes[2], flags=re.M)
        for numero, texto in zip(secciones[1::2], secciones[2::2]):
            clave = (str(archivo), int(numero))
            if clave in textos:
                sys.exit(f'{md}: la página {numero} está dos veces')
            textos[clave] = texto.strip()
    return textos


def leer_revisadas(carpeta: Path) -> set[tuple[str, int]]:
    """Páginas con poco texto que ya se miraron y no necesitan transcripción (revisadas.yaml)."""
    import yaml

    ruta = carpeta / 'revisadas.yaml'
    if not ruta.is_file():
        return set()
    revisadas = set()
    for entrada in yaml.safe_load(ruta.read_text(encoding='utf-8')) or []:
        if not entrada.get('archivo') or not entrada.get('pagina') or not entrada.get('motivo'):
            sys.exit(f'{ruta}: cada página lleva archivo, pagina y motivo ({entrada})')
        revisadas.add((str(entrada['archivo']), int(entrada['pagina'])))
    return revisadas


def main() -> int:
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--fichas', type=Path, required=True)
    ap.add_argument('--salida', type=Path, required=True)
    ap.add_argument('--transcripciones', type=Path,
                    help='carpeta con las transcripciones de las páginas que son imagen '
                         '(por defecto, «transcripciones» junto al índice)')
    args = ap.parse_args()
    carpeta_transcripciones = args.transcripciones or args.salida.parent / 'transcripciones'
    transcripciones = leer_transcripciones(carpeta_transcripciones)
    revisadas = leer_revisadas(carpeta_transcripciones)
    usadas: set[tuple[str, int]] = set()
    por_revisar: list[tuple[str, int, int]] = []
    paginas_vistas: set[tuple[str, int]] = set()

    por_archivo: dict[str, list[dict]] = defaultdict(list)
    ruta_indice = args.fichas / 'INDICE.csv'
    hay_indice = ruta_indice.is_file()
    if hay_indice:
        with open(ruta_indice, encoding='utf-8-sig', newline='') as f:
            for fila in csv.DictReader(f, delimiter=';'):
                fila['codigo'] = next((v or '' for k, v in fila.items()
                                       if k and k.strip().lower().startswith('codigo')), '')
                por_archivo[fila['archivo']].append(fila)

    args.salida.parent.mkdir(parents=True, exist_ok=True)
    temporal = args.salida.with_suffix('.tmp')
    if temporal.exists():
        temporal.unlink()
    con = sqlite3.connect(temporal)
    con.executescript('''
        CREATE TABLE documentos(
            archivo TEXT PRIMARY KEY, tipo TEXT, marca TEXT, codigos TEXT, productos TEXT,
            documento TEXT, paginas INTEGER, paginas_con_texto INTEGER);
        CREATE VIRTUAL TABLE paginas USING fts5(
            texto, nombre,
            archivo UNINDEXED, pagina UNINDEXED, tipo UNINDEXED, marca UNINDEXED,
            codigos UNINDEXED, documento UNINDEXED,
            tokenize = "unicode61 remove_diacritics 2");
        CREATE TABLE meta(clave TEXT PRIMARY KEY, valor TEXT);
        CREATE TABLE paginas_de_imagen(archivo TEXT, pagina INTEGER, PRIMARY KEY (archivo, pagina));
    ''')

    sin_indice, sin_texto, ilegibles = [], [], []
    total_paginas = total_con_texto = 0
    pdfs = sorted(args.fichas.rglob('*.pdf'))
    for pdf in pdfs:
        rel = pdf.relative_to(args.fichas).as_posix()
        partes = rel.split('/')
        tipo = partes[0] if len(partes) > 1 else ''
        marca = partes[1] if len(partes) > 2 else ''
        filas = por_archivo.get(rel, [])
        if hay_indice and not filas:
            sin_indice.append(rel)
        codigos = ' '.join(sorted({f['codigo'] for f in filas if f['codigo']}))
        productos = ' | '.join(sorted({(f.get('producto') or '').strip() for f in filas} - {''}))
        documento = '/'.join(sorted({f.get('documento') or '' for f in filas} - {''}))
        if hay_indice and not filas:
            documento = 'SIN ÍNDICE'
        # El nombre se busca aparte, con más peso: así «20KTL» encuentra su ficha.
        nombre = ' '.join(x for x in (pdf.stem, codigos, productos) if x)
        nombre = ' '.join([nombre, *partes_pegadas(nombre)])
        con_texto = 0
        try:
            ficha = Ficha(pdf)
        except Exception as error:   # PDF dañado o con clave: se avisa y se sigue
            ilegibles.append((rel, str(error) or type(error).__name__))
            continue
        with ficha:
            paginas = len(ficha)
            for i in range(1, paginas + 1):
                texto = normalizar(ficha.texto(i))
                transcrita = transcripciones.get((rel, i))
                paginas_vistas.add((rel, i))
                if len(texto) < POCO_TEXTO and not transcrita and (rel, i) not in revisadas:
                    por_revisar.append((rel, i, len(texto)))
                if transcrita:
                    usadas.add((rel, i))
                    texto = (texto + ' ' + normalizar(transcrita)).strip()
                if len(texto) < MIN_CARACTERES:
                    continue
                con_texto += 1
                con.execute('INSERT INTO paginas VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
                            (texto, nombre, rel, i, tipo, marca, codigos, documento))
                if transcrita:
                    con.execute('INSERT INTO paginas_de_imagen VALUES (?, ?)', (rel, i))
        con.execute('INSERT INTO documentos VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
                    (rel, tipo, marca, codigos, productos, documento, paginas, con_texto))
        total_paginas += paginas
        total_con_texto += con_texto
        if con_texto == 0:
            sin_texto.append(rel)

    sobran = sorted(set(transcripciones) - usadas)
    if sobran:
        con.close()
        temporal.unlink()
        print('Transcripciones que no corresponden a ninguna página (¿cambió el nombre del PDF?):',
              file=sys.stderr)
        for rel, i in sobran:
            print(f'  {rel}, pág. {i}', file=sys.stderr)
        print('No se escribió el índice.', file=sys.stderr)
        return 1

    hoy = datetime.date.today().isoformat()
    for clave, valor in (('fecha', hoy), ('documentos', len(pdfs)), ('paginas', total_paginas),
                         ('paginas_con_texto', total_con_texto), ('paginas_de_imagen', len(usadas))):
        con.execute('INSERT INTO meta VALUES (?, ?)', (clave, str(valor)))
    con.commit()
    con.close()
    os.replace(temporal, args.salida)

    print(f'{len(pdfs)} PDF · {total_paginas} páginas · {total_con_texto} con texto en el índice'
          f' ({len(usadas)} leídas de imagen)')
    print(f'Índice: {args.salida} ({args.salida.stat().st_size / 1e6:.1f} MB)')
    if sin_texto:
        print(f'\n{len(sin_texto)} PDF sin ninguna página con texto (se leen como imagen):')
        for rel in sin_texto:
            print(f'  {rel}')
    if por_revisar:
        print(f'\nPáginas con menos de {POCO_TEXTO} letras propias, sin transcripción ni revisión '
              f'({len(por_revisar)}). Pueden ser imagen: míralas y transcríbelas, o anótalas en '
              'revisadas.yaml con su motivo:')
        for rel, i, n in por_revisar:
            print(f'  {rel}, pág. {i} ({n} letras)')
    viejas = sorted(revisadas - paginas_vistas)
    if viejas:
        print(f'\nPáginas de revisadas.yaml que ya no existen ({len(viejas)}; ¿cambió el nombre del PDF?):')
        for rel, i in viejas:
            print(f'  {rel}, pág. {i}')
    if sin_indice:
        print(f'\n{len(sin_indice)} PDF que no están en INDICE.csv:')
        for rel in sin_indice:
            print(f'  {rel}')
    if ilegibles:
        print(f'\n{len(ilegibles)} PDF que no se pudieron abrir (¿dañados o con clave?); no están en el índice:')
        for rel, error in ilegibles:
            print(f'  {rel}: {error}')
    return 0


if __name__ == '__main__':
    sys.exit(main())

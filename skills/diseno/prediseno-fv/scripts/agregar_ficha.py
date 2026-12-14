"""Suma una o varias fichas técnicas en PDF a la biblioteca de fichas (o a otro catálogo).

Uso:
    python agregar_ficha.py <ficha.pdf> [<otra.pdf> ...] --tipo 01-modulos --marca longi
                            [--nombre <archivo.pdf>] [--catalogo <carpeta del catálogo>] [--json]

Hace la parte mecánica de agregar una ficha, para que después solo falte leerla:

1. Comprueba que cada archivo sea un PDF que se puede abrir.
2. Si la misma ficha (el mismo contenido) ya está en la biblioteca, con cualquier nombre, no la copia otra vez.
3. La copia a fichas/<tipo>/<marca>/, con su nombre o con --nombre. Nunca reemplaza un archivo: si ya hay otra
   ficha con ese nombre, se detiene (puede ser una versión nueva: dale otro nombre con --nombre).
4. Rehace el índice del buscador, si el catálogo tiene uno («indice:» en catalogo.yaml).
5. Dice, de cada ficha, cuántas páginas tiene, cuáles parecen imagen y si ya tiene equipos en el catálogo.

Después, Claude lee la ficha y escribe un YAML por equipo (armar_catalogo.md, secciones 5 a 7), y verifica y sella
el catálogo con verificar_catalogo.py --sello. El archivo original no se toca.

Sin --catalogo, usa la biblioteca de fichas (biblioteca.py). --tipo es una de las carpetas de tipo de
armar_catalogo.md (01-modulos … 09-accesorios) o una que ya exista en fichas/. Sin red ni APIs.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import time
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from biblioteca import TIPOS, carpeta_biblioteca, carpeta_fichas, catalogo_biblioteca, ruta_indice  # noqa: E402
from indexar_fichas import leer_revisadas, leer_transcripciones  # noqa: E402
from leer_pdf import Ficha  # noqa: E402
from pendientes_catalogo import POCO_TEXTO, equipos_del_catalogo  # noqa: E402


def slug(texto: str) -> str:
    """«Huawei Solar» → «huawei-solar»: minúsculas, sin tildes, con guiones."""
    t = unicodedata.normalize('NFKD', texto).encode('ascii', 'ignore').decode('ascii').lower()
    return re.sub(r'[^a-z0-9]+', '-', t).strip('-')


def huella(ruta: Path) -> str:
    h = hashlib.sha256()
    with open(ruta, 'rb') as f:
        for bloque in iter(lambda: f.read(1 << 20), b''):
            h.update(bloque)
    return h.hexdigest()


def es_pdf(ruta: Path) -> str | None:
    """None si es un PDF que se puede abrir; si no, el motivo."""
    if not ruta.is_file():
        return 'no existe o no es un archivo'
    with open(ruta, 'rb') as f:
        if not f.read(1024).lstrip().startswith(b'%PDF-'):
            return 'no es un PDF'
    try:
        with Ficha(ruta) as ficha:
            if len(ficha) == 0:
                return 'el PDF no tiene páginas'
    except Exception as error:   # dañado o con clave
        return f'el PDF no se puede abrir ({error or type(error).__name__})'
    return None


def paginas_imagen(pdf: Path, rel: str, leidas: set) -> tuple[int, list[int]]:
    with Ficha(pdf) as f:
        n = len(f)
        return n, [i + 1 for i in range(n) if len(f.texto(i + 1).strip()) < POCO_TEXTO and (rel, i + 1) not in leidas]


def main() -> int:
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('pdf', type=Path, nargs='+', help='la ficha o las fichas en PDF')
    ap.add_argument('--tipo', required=True, help='carpeta de tipo: ' + ', '.join(TIPOS))
    ap.add_argument('--marca', required=True, help='la marca, que da el nombre de su carpeta: «longi»')
    ap.add_argument('--nombre', help='otro nombre para el archivo en la biblioteca (con una sola ficha)')
    ap.add_argument('--catalogo', type=Path, help='la carpeta de otro catálogo; por defecto, el de la biblioteca')
    ap.add_argument('--json', action='store_true', help='el resultado como JSON')
    args = ap.parse_args()

    def salir(msg: str, codigo: int = 2) -> int:
        print(f'ERROR: {msg}', file=sys.stderr)
        return codigo

    if args.catalogo is not None:
        catalogo = args.catalogo.expanduser().resolve()
        if not (catalogo / 'catalogo.yaml').is_file():
            return salir(f'{catalogo} no tiene catalogo.yaml: no es la carpeta de un catálogo')
        donde = f'el catálogo {catalogo.as_posix()}'
    else:
        biblioteca = carpeta_biblioteca()
        catalogo = catalogo_biblioteca(biblioteca)
        if catalogo is None:
            return salir(f'no hay biblioteca de fichas en {biblioteca.as_posix()}. Créala con biblioteca.py --crear '
                         '(pide antes permiso al usuario), o di cuál catálogo usar con --catalogo')
        donde = f'la biblioteca {biblioteca.as_posix()}'
    fichas = carpeta_fichas(catalogo)
    if fichas is None:
        return salir(f'el catalogo.yaml de {catalogo.as_posix()} no dice dónde están las fichas («fichas:»)')
    fichas.mkdir(parents=True, exist_ok=True)

    tipo = args.tipo.strip().strip('/')
    existentes = sorted(d.name for d in fichas.iterdir() if d.is_dir())
    if tipo not in TIPOS and tipo not in existentes:
        return salir(f'--tipo {tipo}: usa una de ' + ', '.join(TIPOS)
                     + (f' (o una que ya existe en fichas/: {", ".join(existentes)})' if existentes else ''))
    marca = slug(args.marca)
    if not marca:
        return salir('--marca: falta la marca')
    if args.nombre and len(args.pdf) > 1:
        return salir('--nombre va con una sola ficha')
    nombre = None
    if args.nombre:
        nombre = Path(args.nombre).name.strip()
        if not nombre or nombre != args.nombre.strip() or nombre in ('.', '..'):
            return salir('--nombre: solo el nombre del archivo, sin carpetas')
        if not nombre.lower().endswith('.pdf'):
            nombre += '.pdf'

    # Lo que ya hay: la huella de cada PDF de la biblioteca, para no copiar dos veces la misma ficha.
    por_huella: dict[str, str] = {}
    for p in sorted(fichas.rglob('*.pdf')):
        por_huella.setdefault(huella(p), p.relative_to(fichas).as_posix())

    resultados, rechazadas = [], []
    for pdf in args.pdf:
        origen = pdf.expanduser()
        motivo = es_pdf(origen)
        if motivo:
            rechazadas.append({'archivo': str(pdf), 'motivo': motivo})
            continue
        h = huella(origen)
        if h in por_huella:
            resultados.append({'archivo': por_huella[h], 'estado': 'ya estaba', 'origen': str(pdf)})
            continue
        destino = fichas / tipo / marca / (nombre or origen.name)
        rel = destino.relative_to(fichas).as_posix()
        if destino.exists():
            rechazadas.append({'archivo': str(pdf), 'motivo': f'ya hay otra ficha llamada {rel}, con otro contenido. '
                               '¿Es una versión nueva? Dale otro nombre con --nombre; no se reemplaza'})
            continue
        destino.parent.mkdir(parents=True, exist_ok=True)
        with open(origen, 'rb') as f_in, open(destino, 'xb') as f_out:
            shutil.copyfileobj(f_in, f_out)
        shutil.copystat(origen, destino)
        if huella(destino) != h:
            destino.unlink()
            rechazadas.append({'archivo': str(pdf), 'motivo': 'la copia salió distinta del original; se borró'})
            continue
        por_huella[h] = rel
        resultados.append({'archivo': rel, 'estado': 'agregada', 'origen': str(pdf)})

    indice = ruta_indice(catalogo)
    indice_info = None
    if indice is not None and any(r['estado'] == 'agregada' for r in resultados):
        t0 = time.monotonic()
        proc = subprocess.run([sys.executable, str(Path(__file__).resolve().parent / 'indexar_fichas.py'),
                               '--fichas', str(fichas), '--salida', str(indice)],
                              capture_output=True, text=True, encoding='utf-8', errors='replace')
        indice_info = {'ok': proc.returncode == 0, 'segundos': round(time.monotonic() - t0, 1),
                       'salida': (proc.stdout.strip().splitlines() or [''])[0],
                       'error': proc.stderr.strip() if proc.returncode else ''}

    transcripciones = indice.parent / 'transcripciones' if indice is not None else None
    leidas = set()
    if transcripciones is not None:
        leidas = set(leer_transcripciones(transcripciones)) | leer_revisadas(transcripciones)
    equipos = equipos_del_catalogo(catalogo)
    for r in resultados:
        paginas, imagen = paginas_imagen(fichas / r['archivo'], r['archivo'], leidas)
        r.update({'paginas': paginas, 'paginas_imagen': imagen,
                  'en_catalogo': [e['yaml'] for e in equipos if e['ficha'] == r['archivo']]})

    salida = {'donde': donde, 'catalogo': catalogo.as_posix(), 'fichas': fichas.as_posix(),
              'resultados': resultados, 'rechazadas': rechazadas, 'indice': indice_info}
    falla = bool(rechazadas) or (indice_info is not None and not indice_info['ok'])
    if args.json:
        print(json.dumps(salida, ensure_ascii=False, indent=2))
        return 1 if falla else 0

    print(f'En {donde}:')
    for r in resultados:
        n_img = len(r['paginas_imagen'])
        img = (f'; {n_img} parece{"" if n_img == 1 else "n"} imagen ({", ".join(map(str, r["paginas_imagen"]))}): '
               'léela' + ('' if n_img == 1 else 's') + ' mirando la página' if n_img else '; todas con texto')
        print(f'  {r["estado"].capitalize()}: {r["archivo"]} ({r["paginas"]} página{"" if r["paginas"] == 1 else "s"}'
              f'{img})')
        if r['estado'] == 'ya estaba' and Path(r['origen']).name != Path(r['archivo']).name:
            print(f'    (la misma ficha que {r["origen"]}, con otro nombre)')
    for x in rechazadas:
        print(f'  No se agregó {x["archivo"]}: {x["motivo"]}')
    if indice_info is not None:
        if indice_info['ok']:
            print(f'Índice del buscador rehecho en {indice_info["segundos"]} s: {indice_info["salida"]}')
        else:
            print(f'El índice del buscador no se pudo rehacer: {indice_info["error"]}')
    faltan = [r for r in resultados if not r['en_catalogo']]
    for r in resultados:
        if r['en_catalogo']:
            print(f'Ya en el catálogo: {r["archivo"]} → {", ".join(r["en_catalogo"])}')
    if any(r['estado'] == 'agregada' for r in resultados):
        # El aviso de arriba solo ve las páginas con poco texto: una tabla que es imagen puede ir en una que sí lo tiene
        print('Mira cada página como imagen (leer_pdf.py --imagen), también las que tienen texto: una tabla puede ser '
              'imagen y no salir en el texto')
    if faltan:
        print('Falta el YAML de sus equipos: ' + ', '.join(r['archivo'] for r in faltan))
        print(f'Siguiente: lee cada ficha con leer_pdf.py y escribe un YAML por equipo en {catalogo.as_posix()}/'
              f'{tipo}/ (armar_catalogo.md, secciones 5 a 7). Después: verificar_catalogo.py --catalogo '
              f'"{catalogo.as_posix()}" --sello')
    return 1 if falla else 0


if __name__ == '__main__':
    sys.exit(main())

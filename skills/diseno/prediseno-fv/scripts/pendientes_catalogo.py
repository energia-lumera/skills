"""Lo que le falta a un catálogo de equipos: las fichas y los códigos que aún no tienen su YAML.

Uso:
    python pendientes_catalogo.py --catalogo <carpeta del catálogo> [--fichas <carpeta>] [--json]

La carpeta de las fichas sale de `catalogo.yaml` (`fichas: ../fichas`) si no se da --fichas. Recorre todos los PDF
de esa carpeta y dice, de cada uno:

- si ya tiene equipos en el catálogo (un YAML cuya `ficha` es ese PDF) y cuáles;
- con INDICE.csv (separado por «;», con archivo, producto, documento y una columna que empiece por «codigo»): los
  códigos de esa ficha que aún no tienen su YAML. Los documentos que no son ficha (MANUAL, GARANTIA, GUIA) no
  se cuentan como equipos: sirven de `fuente` de un campo;
- sin INDICE.csv: cada PDF sin ningún equipo en el catálogo;
- cuántas de sus páginas no tienen texto (son imagen) y aún no están transcritas ni anotadas en `revisadas.yaml`
  (en la carpeta de transcripciones: por defecto, «transcripciones» junto al índice de `catalogo.yaml`): esas cifras
  se leen mirando la página (`leer_pdf.py <pdf> <página> --imagen pagina.png`) y van con `metodo: imagen`.

Avisa también de los YAML cuya ficha ya no existe. No escribe nada. Sin red ni APIs.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from indexar_fichas import leer_revisadas, leer_transcripciones  # noqa: E402
from leer_pdf import Ficha  # noqa: E402

RAIZ_CATALOGO = 'catalogo.yaml'
POCO_TEXTO = 200          # una página con menos letras que esto se toma como imagen
NO_EQUIPO = ('MANUAL', 'GARANTIA', 'GUIA')


def leer_indice(ruta: Path) -> list[dict] | None:
    if not ruta.is_file():
        return None
    with open(ruta, encoding='utf-8-sig', newline='') as f:
        filas = list(csv.DictReader(f, delimiter=';'))
    for fila in filas:
        fila['codigo'] = next((v or '' for k, v in fila.items() if k and k.strip().lower().startswith('codigo')), '')
    return filas


def equipos_del_catalogo(carpeta: Path) -> list[dict]:
    salida = []
    for ruta in sorted(carpeta.rglob('*.yaml')):
        if ruta.parent == carpeta and ruta.name == RAIZ_CATALOGO:
            continue
        datos = yaml.safe_load(ruta.read_text(encoding='utf-8')) or {}
        if isinstance(datos, dict) and datos.get('tipo'):
            salida.append({'yaml': ruta.relative_to(carpeta).as_posix(), 'codigo': datos.get('codigo'),
                           'ficha': datos.get('ficha'), 'estado': datos.get('estado', 'usar')})
    return salida


def main() -> int:
    sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--catalogo', type=Path, required=True)
    ap.add_argument('--fichas', type=Path, help='por defecto, la de catalogo.yaml')
    ap.add_argument('--transcripciones', type=Path,
                    help='por defecto, «transcripciones» junto al índice de catalogo.yaml')
    ap.add_argument('--json', action='store_true', help='el resultado como JSON')
    args = ap.parse_args()

    raiz = args.catalogo / RAIZ_CATALOGO
    conf = (yaml.safe_load(raiz.read_text(encoding='utf-8')) or {}) if raiz.exists() else {}
    if args.transcripciones is None and conf.get('indice'):
        args.transcripciones = (args.catalogo / conf['indice']).resolve().parent / 'transcripciones'
    leidas = set()
    if args.transcripciones is not None:
        leidas = set(leer_transcripciones(args.transcripciones)) | leer_revisadas(args.transcripciones)
    if args.fichas is None:
        if not conf.get('fichas'):
            print(f'Falta --fichas, o «fichas:» en {raiz}', file=sys.stderr)
            return 2
        args.fichas = (args.catalogo / conf['fichas']).resolve()
    if not args.fichas.is_dir():
        print(f'No existe la carpeta de las fichas: {args.fichas}', file=sys.stderr)
        return 2

    indice = leer_indice(args.fichas / 'INDICE.csv')
    equipos = equipos_del_catalogo(args.catalogo) if args.catalogo.is_dir() else []
    por_ficha: dict[str, list[dict]] = {}
    for e in equipos:
        por_ficha.setdefault(e['ficha'], []).append(e)
    codigos_hechos = {e['codigo'] for e in equipos if e['codigo']}

    documentos = []
    for pdf in sorted(args.fichas.rglob('*.pdf')):
        rel = pdf.relative_to(args.fichas).as_posix()
        with Ficha(pdf) as f:
            paginas = len(f)
            imagen = [i + 1 for i in range(paginas)
                      if len(f.texto(i + 1).strip()) < POCO_TEXTO and (rel, i + 1) not in leidas]
        filas = [x for x in indice if x.get('archivo') == rel] if indice is not None else []
        es_ficha = not any((x.get('documento') or '').strip().upper() in NO_EQUIPO for x in filas) and \
            not any(p in pdf.stem.upper() for p in NO_EQUIPO)
        codigos = sorted({x['codigo'] for x in filas if x['codigo']})
        hechos = por_ficha.get(rel, [])
        if indice is not None and codigos:
            faltan = [c for c in codigos if c not in codigos_hechos]
        else:
            faltan = [] if hechos else ['(sin equipos)']
        documentos.append({'archivo': rel, 'es_ficha': es_ficha, 'paginas': paginas, 'paginas_imagen': imagen,
                           'codigos': codigos, 'en_catalogo': [e['yaml'] for e in hechos],
                           'no_usar': [e['yaml'] for e in hechos if e['estado'] == 'no-usar'],
                           'faltan': faltan if es_ficha else []})

    existentes = {d['archivo'] for d in documentos}
    huerfanos = [e['yaml'] for e in equipos if e['ficha'] not in existentes]
    fichas = [d for d in documentos if d['es_ficha']]
    pendientes = [d for d in fichas if d['faltan']]
    resumen = {'fichas': len(fichas), 'otros_documentos': len(documentos) - len(fichas),
               'equipos_en_catalogo': len(equipos),
               'no_usar': sum(1 for e in equipos if e['estado'] == 'no-usar'),
               'fichas_pendientes': len(pendientes),
               'codigos_pendientes': sum(len(d['faltan']) for d in pendientes if d['codigos']),
               'paginas_imagen_pendientes': sum(len(d['paginas_imagen']) for d in pendientes),
               'yaml_sin_ficha': huerfanos, 'con_indice': indice is not None}

    if args.json:
        print(json.dumps({'resumen': resumen, 'pendientes': pendientes}, ensure_ascii=False, indent=2))
        return 0
    print(f'{resumen["fichas"]} fichas ({resumen["otros_documentos"]} documentos más: manuales, garantías, guías) · '
          f'{resumen["equipos_en_catalogo"]} equipos en el catálogo ({resumen["no_usar"]} no-usar)')
    if indice is None:
        print('Sin INDICE.csv: cada ficha cuenta como un equipo; una ficha de varios modelos lleva un YAML por modelo.')
    print(f'Pendientes: {resumen["fichas_pendientes"]} fichas'
          + (f', {resumen["codigos_pendientes"]} códigos' if indice is not None else '')
          + f', {resumen["paginas_imagen_pendientes"]} páginas sin texto en ellas (sin transcribir ni revisar)')
    for d in pendientes:
        marca = f' · {len(d["paginas_imagen"])} pág. sin texto ({", ".join(map(str, d["paginas_imagen"]))})' \
            if d['paginas_imagen'] else ''
        faltan = '' if d['faltan'] == ['(sin equipos)'] else f' · faltan {", ".join(d["faltan"])}'
        print(f'  {d["archivo"]}{faltan}{marca}')
    for h in huerfanos:
        print(f'AVISO: {h}: su ficha ya no está en la carpeta de las fichas')
    return 0


if __name__ == '__main__':
    sys.exit(main())

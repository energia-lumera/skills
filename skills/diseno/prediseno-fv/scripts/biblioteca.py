"""La biblioteca de fichas: un solo catálogo de equipos para todos los proyectos.

Uso:
    python biblioteca.py                 # dónde está y qué tiene
    python biblioteca.py --crear         # la crea vacía, si no existe (pide antes permiso al usuario)
    python biblioteca.py --usar <carpeta>  # usar como biblioteca una carpeta que ya tiene catalogo/
    python biblioteca.py --json

Las fichas se cargan una vez y quedan para todos los proyectos: un diseño nombra el equipo (modulo.catalogo,
inversor.catalogo) y, sin proyecto.catalogo_equipos, el motor lo busca aquí. Una ficha nueva se suma con
agregar_ficha.py.

Dónde vive: <carpeta del usuario>/prediseno-fv/biblioteca, salvo que <carpeta del usuario>/prediseno-fv/config.yaml
diga otra cosa («biblioteca: <carpeta>»). Por dentro:

    biblioteca/
      fichas/<tipo>/<marca>/<ficha>.pdf
      catalogo/catalogo.yaml             fichas: ../fichas · indice: ../buscador/fichas.sqlite
      catalogo/<tipo>/<equipo>.yaml      uno por equipo, con su página y su cita (armar_catalogo.md)
      catalogo/sello.json                lo escribe verificar_catalogo.py --sello
      buscador/fichas.sqlite             lo escribe indexar_fichas.py
      buscador/transcripciones/          las páginas que son imagen

Sin red ni APIs. --crear y --usar escriben solo en <carpeta del usuario>/prediseno-fv y nunca reemplazan un archivo.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import yaml

CARPETA_USUARIO = 'prediseno-fv'
CONFIG = 'config.yaml'
CATALOGO, RAIZ_CATALOGO, SELLO = 'catalogo', 'catalogo.yaml', 'sello.json'
RAIZ_NUEVA = 'fichas: ../fichas\nindice: ../buscador/fichas.sqlite\n'
# Las carpetas de tipo que propone armar_catalogo.md (las de las fichas y las del catálogo).
TIPOS = ('01-modulos', '02-inversores', '03-microinversores', '04-baterias', '05-controladores-de-carga',
         '06-estructura', '07-cables', '08-monitoreo-y-medicion', '09-accesorios')
LEEME = """# Biblioteca de fichas

Las fichas técnicas de tus equipos, cargadas una vez para todos tus proyectos. La arma y la amplía la Skill
`prediseno-fv`: para sumar una ficha, adjúntala o di dónde está y pídele a Claude «agrégala a mi biblioteca».

- `fichas/`: los PDF, por tipo y marca. No cambies sus nombres: el catálogo los cita.
- `catalogo/`: un archivo por equipo, cada cifra con la página y la frase de la ficha de donde sale; `sello.json`
  dice cuáles se comprobaron contra el PDF.
- `buscador/`: el índice para encontrar la página que responde una pregunta.

El catálogo dice lo que dicen las fichas: antes de comprar, pide la ficha vigente a tu proveedor.
"""


def raiz_usuario() -> Path:
    return Path.home() / CARPETA_USUARIO


def leer_config() -> dict:
    ruta = raiz_usuario() / CONFIG
    if not ruta.is_file():
        return {}
    try:
        datos = yaml.safe_load(ruta.read_text(encoding='utf-8')) or {}
    except yaml.YAMLError as ex:
        sys.exit(f'ERROR: {ruta} no se puede leer como YAML: {getattr(ex, "problem", None) or ex}')
    if not isinstance(datos, dict):
        sys.exit(f'ERROR: {ruta} debe ser un mapa («biblioteca: <carpeta>»)')
    return datos


def carpeta_biblioteca() -> Path:
    """La carpeta de la biblioteca: la de config.yaml («biblioteca:», relativa a <usuario>/prediseno-fv si no es
    absoluta) o <usuario>/prediseno-fv/biblioteca. Exista o no."""
    txt = str(leer_config().get('biblioteca') or '').strip()
    if not txt:
        return raiz_usuario() / 'biblioteca'
    ruta = Path(txt).expanduser()
    return ruta if ruta.is_absolute() else raiz_usuario() / ruta


def catalogo_biblioteca(carpeta: Path | None = None) -> Path | None:
    """La carpeta del catálogo de la biblioteca, si existe con su catalogo.yaml; si no, None."""
    cat = (carpeta or carpeta_biblioteca()) / CATALOGO
    return cat if (cat / RAIZ_CATALOGO).is_file() else None


def config_catalogo(catalogo: Path) -> dict:
    datos = yaml.safe_load((catalogo / RAIZ_CATALOGO).read_text(encoding='utf-8')) or {}
    return datos if isinstance(datos, dict) else {}


def carpeta_fichas(catalogo: Path) -> Path | None:
    conf = config_catalogo(catalogo)
    return (catalogo / str(conf['fichas'])).resolve() if conf.get('fichas') else None


def ruta_indice(catalogo: Path) -> Path | None:
    conf = config_catalogo(catalogo)
    return (catalogo / str(conf['indice'])).resolve() if conf.get('indice') else None


def crear_biblioteca(carpeta: Path) -> list[str]:
    """Crea lo que falte de la biblioteca vacía. Nunca reemplaza un archivo. Devuelve lo que creó."""
    creados = []
    for sub in ('fichas', CATALOGO, 'buscador/transcripciones'):
        d = carpeta / sub
        if not d.is_dir():
            d.mkdir(parents=True)
            creados.append(sub + '/')
    for rel, texto in ((f'{CATALOGO}/{RAIZ_CATALOGO}', RAIZ_NUEVA), ('LEEME.md', LEEME)):
        ruta = carpeta / rel
        if not ruta.exists():
            with open(ruta, 'x', encoding='utf-8', newline='\n') as f:
                f.write(texto)
            creados.append(rel)
    return creados


def usar_carpeta(carpeta: Path) -> Path:
    """Escribe <usuario>/prediseno-fv/config.yaml para que la biblioteca sea `carpeta`, que ya tiene catalogo/ con su
    catalogo.yaml. No reemplaza un config.yaml que diga otra cosa."""
    carpeta = carpeta.expanduser().resolve()
    if catalogo_biblioteca(carpeta) is None:
        sys.exit(f'ERROR: {carpeta} no tiene {CATALOGO}/{RAIZ_CATALOGO}: no es una biblioteca de fichas')
    ruta = raiz_usuario() / CONFIG
    actual = leer_config()
    if actual.get('biblioteca'):
        if carpeta_biblioteca().resolve() == carpeta:
            return carpeta
        sys.exit(f'ERROR: {ruta} ya dice «biblioteca: {actual["biblioteca"]}». Cámbialo a mano si el usuario lo pide')
    if ruta.exists():
        sys.exit(f'ERROR: {ruta} ya existe: agrégale «biblioteca: {carpeta.as_posix()}» a mano si el usuario lo pide')
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with open(ruta, 'x', encoding='utf-8', newline='\n') as f:
        f.write(f'biblioteca: {json.dumps(carpeta.as_posix(), ensure_ascii=False)}\n')
    return carpeta


def estado(carpeta: Path) -> dict:
    cat = catalogo_biblioteca(carpeta)
    info = {'biblioteca': carpeta.as_posix(), 'existe': cat is not None,
            'config': (raiz_usuario() / CONFIG).as_posix() if leer_config().get('biblioteca') else None}
    if cat is None:
        return info
    fichas = carpeta_fichas(cat)
    indice = ruta_indice(cat)
    equipos = [r for r in cat.rglob('*.yaml') if not (r.parent == cat and r.name == RAIZ_CATALOGO)]
    sello = {}
    if (cat / SELLO).is_file():
        try:
            sello = json.loads((cat / SELLO).read_text(encoding='utf-8'))
        except json.JSONDecodeError:
            sello = {}
    estados: dict[str, int] = {}
    for e in (sello.get('equipos') or {}).values():
        estados[e.get('estado', '?')] = estados.get(e.get('estado', '?'), 0) + 1
    info.update({'catalogo': cat.as_posix(), 'fichas': fichas.as_posix() if fichas else None,
                 'pdf': len(list(fichas.rglob('*.pdf'))) if fichas and fichas.is_dir() else 0,
                 'equipos': len(equipos), 'verificado': sello.get('verificado'), 'estados': estados,
                 'indice': indice.as_posix() if indice else None,
                 'indice_existe': bool(indice and indice.is_file())})
    return info


def main() -> int:
    sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    g = ap.add_mutually_exclusive_group()
    g.add_argument('--crear', action='store_true', help='crea la biblioteca vacía si no existe')
    g.add_argument('--usar', type=Path, metavar='CARPETA',
                   help='usar como biblioteca una carpeta que ya tiene catalogo/catalogo.yaml')
    ap.add_argument('--json', action='store_true', help='el resultado como JSON')
    args = ap.parse_args()

    creados = []
    if args.usar:
        usar_carpeta(args.usar)
    carpeta = carpeta_biblioteca()
    if args.crear:
        creados = crear_biblioteca(carpeta)
    info = estado(carpeta)
    if creados:
        info['creados'] = creados
    if args.json:
        print(json.dumps(info, ensure_ascii=False, indent=2))
        return 0
    print(f'Biblioteca de fichas: {info["biblioteca"]}' + (f' (de {info["config"]})' if info['config'] else ''))
    if not info['existe']:
        print('No existe todavía. Créala con --crear (pide antes permiso al usuario) o apunta a una que ya tenga '
              'catalogo/ con --usar <carpeta>.')
        return 0
    if creados:
        print('Creado: ' + ', '.join(creados))
    est = ', '.join(f'{n} {k}' for k, n in sorted(info['estados'].items())) or 'sin sello'
    print(f'{info["pdf"]} PDF en fichas/ · {info["equipos"]} equipos en el catálogo ({est})'
          + (f' · verificado el {info["verificado"]}' if info['verificado'] else ' · sin verificar'))
    print(f'Catálogo: {info["catalogo"]}')
    print('Índice del buscador: ' + (info['indice'] if info['indice_existe'] else 'sin armar todavía'))
    return 0


if __name__ == '__main__':
    sys.exit(main())

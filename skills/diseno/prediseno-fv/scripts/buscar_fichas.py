"""Busca en las fichas técnicas las páginas que mejor responden una pregunta.

Uso:
    python buscar_fichas.py --catalogo <carpeta del catálogo> "¿Cuántos MPPT tiene el SUN2000-50KTL-M3?"
    python buscar_fichas.py --indice fichas.sqlite --tipo inversores --marca huawei -n 5 "..."
    python buscar_fichas.py --catalogo <carpeta> --json "..."

Con --catalogo, el índice es el que dice «indice:» en el catalogo.yaml de esa carpeta
(references/catalogo_equipos.md). Sin red, sin APIs y sin modelos.

El índice no lo arma este script: es un SQLite con una tabla FTS5 «paginas» (texto, nombre
y, sin indexar, archivo, pagina, tipo, marca, codigos y documento), una fila por cada
página con texto de cada PDF, con el tokenizador «unicode61 remove_diacritics 2». El
archivo va relativo a la carpeta de las fichas, como «ficha:» en el catálogo. Si trae la
tabla «paginas_de_imagen» (archivo, pagina), esas páginas salen marcadas «leída de
imagen»: su texto es una transcripción de la página, y la cifra se revisa en el PDF.

Cómo busca:
1. Parte la pregunta en conceptos y quita las palabras vacías («qué», «el», «de»).
2. Cada concepto se amplía con su grupo del glosario, en español y en inglés, porque
   casi todas las fichas están en inglés: «peso» busca también «weight» y «kg».
3. Trae de SQLite FTS5 las 200 páginas con mejor BM25 (el nombre del archivo pesa más).
4. Las reordena por cuántos conceptos de la pregunta cubre cada página, pesando más los
   raros (un modelo como «50ktl» pesa más que «inversor»). Un concepto que está en el
   nombre del archivo pesa 1,5 veces. A igual cobertura, manda BM25.
5. Arriba van máximo 2 páginas de un mismo documento; las demás pasan al final, para que
   los primeros resultados muestren fuentes distintas.

Además de las palabras sueltas, busca el código completo del modelo («48-X» como frase,
para no perder la «X») y la cifra pegada a su unidad («4 mm²» encuentra «4MM2»).

Si encuentra el catálogo verificado (la carpeta `catalogo` junto a la del índice, o la de
--catalogo), marca cada resultado cuya ficha esté en él: «catálogo» si sus valores ya
están verificados y «NO USAR» si la ficha está equivocada, con la nota del catálogo.

El glosario se escribió antes de probar el buscador con las preguntas de prueba. Lo
agregado después está marcado.

El buscador encuentra la página; la cifra se lee en la página, nunca en el extracto.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sqlite3
import sys
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

CANDIDATOS = 200
PESO_NOMBRE = 3.0
BONO_NOMBRE = 1.5
MAX_POR_DOCUMENTO = 2
UNIDAD = re.compile(r'[a-z]{1,3}\d?')
CODIGO = re.compile(r'[^\W_]+(?:[-./][^\W_]+)+')

VACIAS = set('''
a al algo alguna alguno algunos ante como con cual cuales cuando cuanto cuanta cuantos
cuantas de del donde e el ella ellos en entre es esa ese eso esta este esto estos estas
hay la las le les lo los mas me mi mis muy ni no nos o para pero por porque puede pueden
que se segun ser si sin sobre son su sus tan te tiene tienen tu un una unos unas usa uso y ya
sirve sirven llega llegan debe deben hace hacen da dan cual
the of what how many much is are does do which for to in on with and or an it its
this that there can my
'''.split())

# Grupos de sinónimos. Las frases van con espacio. Todo sin tildes y en minúsculas.
GLOSARIO: list[list[str]] = [
    # Magnitudes eléctricas
    ['eficiencia', 'rendimiento', 'efficiency'],
    ['potencia', 'power'],
    ['corriente', 'intensidad', 'current'],
    ['tension', 'voltaje', 'voltage'],
    ['circuito abierto', 'open circuit', 'voc'],
    ['cortocircuito', 'corto circuito', 'short circuit', 'isc'],
    ['entrada', 'input'],
    ['salida', 'output'],
    ['arranque', 'arranca', 'arrancar', 'encendido', 'startup', 'start'],
    ['maximo', 'maxima', 'max', 'maximum'],
    ['minimo', 'minima', 'min', 'minimum'],
    ['nominal', 'rated'],
    ['coeficiente', 'coefficient'],
    ['temperatura', 'temperature'],
    ['frecuencia', 'frequency'],
    ['serie', 'series'],
    ['fusible', 'fuse'],
    ['arco', 'arc', 'afci'],
    ['sobretension', 'dps', 'surge', 'spd', 'arrester'],
    ['proteccion', 'protection'],
    ['grado de proteccion', 'ingress protection', 'ip65', 'ip66', 'ip67', 'ip68', 'nema'],
    ['aislamiento', 'insulation', 'isolation'],
    ['factor de potencia', 'power factor'],
    # Mecánica y montaje
    ['peso', 'pesa', 'pesan', 'weight', 'kg'],
    ['dimensiones', 'medidas', 'tamano', 'dimensions', 'size'],
    ['par de apriete', 'par de montaje', 'apriete', 'aprietan', 'apretar', 'torque', 'nm'],
    ['tornillo', 'perno', 'screw', 'bolt'],
    ['grapa', 'abrazadera', 'clamp'],
    ['grapa final', 'grapa de extremo', 'end clamp', 'eclamp'],
    ['grapa intermedia', 'grapa central', 'mid clamp', 'mclamp'],
    ['riel', 'perfil', 'rail'],
    ['marco', 'frame'],
    ['viento', 'wind'],
    ['nieve', 'snow'],
    ['techo', 'cubierta', 'roof'],
    ['tierra', 'puesta a tierra', 'ground', 'grounding', 'earth'],
    # Equipos
    ['inversor', 'inverter'],
    ['microinversor', 'microinverter'],
    ['modulo', 'panel', 'module'],
    ['bateria', 'battery'],
    ['optimizador', 'optimizer'],
    ['cable', 'conductor'],
    ['conector', 'connector'],
    ['medidor', 'contador', 'meter'],
    # Baterías
    ['capacidad', 'almacena', 'almacenamiento', 'capacity', 'storage'],
    ['energia', 'energy', 'kwh'],
    ['ciclo', 'cycle'],
    ['profundidad de descarga', 'depth of discharge', 'dod'],
    ['carga', 'charge', 'charging'],
    ['descarga', 'discharge', 'discharging'],
    ['compatible', 'admite', 'soporta', 'compatibility', 'supported'],
    # Comunicación
    ['distancia', 'alcance', 'distance'],
    ['comunicacion', 'senal', 'communication', 'signal'],
    ['dispositivo', 'equipo', 'device'],
    # Otros
    ['garantia', 'warranty', 'guarantee'],
    ['ano', 'anos', 'year'],
    ['red', 'grid'],
    ['monofasico', 'monofasica', 'single phase'],
    ['trifasico', 'trifasica', 'three phase'],
    ['bifacial', 'bifacialidad', 'bifaciality'],
    # Agregado tras la primera corrida de pruebas (9-12-2026).
    ['solar', 'fotovoltaico', 'fotovoltaica', 'photovoltaic', 'pv'],
]


def plano(texto: str) -> str:
    """Minúsculas, sin tildes y con NFKC, como el tokenizador unicode61 del índice."""
    texto = unicodedata.normalize('NFKC', texto).lower()
    texto = unicodedata.normalize('NFD', texto)
    return ''.join(c for c in texto if not unicodedata.combining(c))


def palabras(texto: str) -> list[str]:
    return re.findall(r'[^\W_]+', plano(texto))


def raiz(palabra: str) -> str:
    """Quita el plural, solo en palabras sin cifras de 5 letras o más."""
    if len(palabra) < 5 or not palabra.isalpha():
        return palabra
    if palabra.endswith('es') and len(palabra) >= 6:
        return palabra[:-2]
    if palabra.endswith('s'):
        return palabra[:-1]
    return palabra


@dataclass
class Termino:
    tokens: tuple[str, ...]
    prefijo: bool | None = None

    def __post_init__(self) -> None:
        if self.prefijo is None:
            # Palabras sueltas sin cifras de 4 letras o más: «bateria*» encuentra «baterias».
            t = self.tokens
            self.prefijo = len(t) == 1 and t[0].isalpha() and len(t[0]) >= 4

    def fts(self) -> str:
        return f'"{" ".join(self.tokens)}"' + ('*' if self.prefijo else '')

    def esta_en(self, palabras: set[str], unido: str) -> bool:
        if len(self.tokens) > 1:
            return f' {" ".join(self.tokens)} ' in unido
        t = self.tokens[0]
        if self.prefijo:
            return any(p.startswith(t) for p in palabras)
        return t in palabras


@dataclass
class Concepto:
    nombre: str
    terminos: list[Termino]
    idf: float = 0.0

    def fts(self) -> str:
        return ' OR '.join(t.fts() for t in self.terminos)

    def esta_en(self, palabras: set[str], unido: str) -> bool:
        return any(t.esta_en(palabras, unido) for t in self.terminos)


@dataclass
class Fila:
    archivo: str
    pagina: int
    codigos: str
    documento: str
    tipo: str
    marca: str
    bm25: float
    extracto: str
    palabras: set[str]
    unido: str
    palabras_nombre: set[str]
    unido_nombre: str
    cubiertos: list[str] = field(default_factory=list)
    puntaje: float = 0.0
    catalogo: str = ''
    no_usar: str = ''
    de_imagen: bool = False

    def resumen(self) -> dict:
        datos = {'archivo': self.archivo, 'pagina': self.pagina, 'codigos': self.codigos,
                 'documento': self.documento, 'puntaje': round(self.puntaje, 2),
                 'cubre': self.cubiertos, 'extracto': self.extracto}
        if self.catalogo:
            datos['catalogo'] = self.catalogo
        if self.no_usar:
            datos['no_usar'] = self.no_usar
        if self.de_imagen:
            datos['leida_de_imagen'] = True
        return datos


def _glosario() -> dict[str, list[str]]:
    """Cada forma (y su raíz) apunta a su grupo."""
    indice: dict[str, list[str]] = {}
    for grupo in GLOSARIO:
        for forma in grupo:
            indice.setdefault(forma, grupo)
            if ' ' not in forma:
                indice.setdefault(raiz(forma), grupo)
    return indice


GRUPO_DE = _glosario()


def conceptos_de(pregunta: str) -> list[Concepto]:
    tokens = palabras(pregunta)
    usados = [False] * len(tokens)
    conceptos: list[Concepto] = []
    vistos: set[int] = set()

    def agregar(grupo: list[str]) -> None:
        if id(grupo) in vistos:
            return
        vistos.add(id(grupo))
        terminos = []
        for forma in grupo:
            partes = tuple(raiz(p) for p in forma.split()) if ' ' not in forma else tuple(forma.split())
            terminos.append(Termino(partes))
        conceptos.append(Concepto(grupo[0], terminos))

    # Primero las frases del glosario («circuito abierto», «grapa final»).
    frases = sorted((f for f in GRUPO_DE if ' ' in f), key=lambda f: -len(f.split()))
    for frase in frases:
        partes = frase.split()
        n = len(partes)
        for i in range(len(tokens) - n + 1):
            if not any(usados[i:i + n]) and tokens[i:i + n] == partes:
                agregar(GRUPO_DE[frase])
                for j in range(i, i + n):
                    usados[j] = True

    for i, t in enumerate(tokens):
        if usados[i] or t in VACIAS or len(t) < 2:
            continue
        grupo = GRUPO_DE.get(t) or GRUPO_DE.get(raiz(t))
        if grupo:
            agregar(grupo)
        elif t not in {c.nombre for c in conceptos}:
            conceptos.append(Concepto(t, [Termino((raiz(t),))]))

    # El código completo del modelo, con sus letras sueltas: «48-X», «SUN2000-50KTL-M3».
    for m in CODIGO.finditer(plano(pregunta)):
        partes = tuple(re.findall(r'[^\W_]+', m.group()))
        nombre = ' '.join(partes)
        if nombre not in {c.nombre for c in conceptos}:
            conceptos.append(Concepto(nombre, [Termino(partes)]))

    # La cifra y su unidad, separadas o juntas: «4 mm²» encuentra «4MM2» y «720 W», «720WP».
    for cifra, unidad in zip(tokens, tokens[1:]):
        if cifra.isdigit() and UNIDAD.fullmatch(unidad) and unidad not in VACIAS:
            nombre = f'{cifra} {unidad}'
            if nombre not in {c.nombre for c in conceptos}:
                conceptos.append(Concepto(nombre, [Termino((cifra, unidad)),
                                                   Termino((cifra + unidad,), prefijo=True)]))
    return conceptos


def _filas(con: sqlite3.Connection, consulta: str, filtros: str, valores: list) -> list[Fila]:
    sql = f'''
        SELECT archivo, pagina, codigos, documento, tipo, marca, texto, nombre,
               bm25(paginas, 1.0, {PESO_NOMBRE}),
               snippet(paginas, 0, '«', '»', ' … ', 24)
        FROM paginas WHERE paginas MATCH ? {filtros}
        ORDER BY bm25(paginas, 1.0, {PESO_NOMBRE}) LIMIT {CANDIDATOS}'''
    filas = []
    for (archivo, pagina, codigos, documento, tipo, marca, texto, nombre, bm25,
         extracto) in con.execute(sql, [consulta, *valores]):
        lista, del_nombre = palabras(texto), palabras(nombre)
        filas.append(Fila(archivo, int(pagina), codigos, documento, tipo, marca, bm25, extracto,
                          set(lista) | set(del_nombre), ' ' + ' '.join(lista) + ' | '
                          + ' '.join(del_nombre) + ' ',
                          set(del_nombre), ' ' + ' '.join(del_nombre) + ' '))
    return filas


def buscar(con: sqlite3.Connection, pregunta: str, n: int = 5, tipo: str | None = None,
           marca: str | None = None) -> tuple[list[Concepto], list[Fila]]:
    conceptos = conceptos_de(pregunta)
    if not conceptos:
        return [], []
    filtros, valores = '', []
    if tipo:
        filtros += ' AND tipo LIKE ?'
        valores.append(f'%{tipo}%')
    if marca:
        filtros += ' AND marca LIKE ?'
        valores.append(f'%{marca}%')

    total = con.execute(f'SELECT count(*) FROM paginas WHERE 1 {filtros}', valores).fetchone()[0]
    for c in conceptos:
        df = con.execute(f'SELECT count(*) FROM paginas WHERE paginas MATCH ? {filtros}',
                         [c.fts(), *valores]).fetchone()[0]
        c.idf = math.log((total - df + 0.5) / (df + 0.5) + 1)

    consulta = ' OR '.join(f'({c.fts()})' for c in conceptos)
    filas = _filas(con, consulta, filtros, valores)
    for f in filas:
        f.cubiertos, f.puntaje = [], 0.0
        for c in conceptos:
            if c.esta_en(f.palabras, f.unido):
                f.cubiertos.append(c.nombre)
                en_nombre = c.esta_en(f.palabras_nombre, f.unido_nombre)
                f.puntaje += c.idf * (BONO_NOMBRE if en_nombre else 1.0)
    filas.sort(key=lambda f: (-f.puntaje, f.bm25))
    arriba, despues, cuenta = [], [], {}
    for f in filas:
        cuenta[f.archivo] = cuenta.get(f.archivo, 0) + 1
        (arriba if cuenta[f.archivo] <= MAX_POR_DOCUMENTO else despues).append(f)
    elegidas = (arriba + despues)[:n]
    de_imagen = paginas_de_imagen(con)
    for f in elegidas:
        f.de_imagen = (f.archivo, f.pagina) in de_imagen
    return conceptos, elegidas


def paginas_de_imagen(con: sqlite3.Connection) -> set[tuple[str, int]]:
    """Las páginas cuyo texto, o parte de él, se transcribió de una imagen (tabla opcional del índice)."""
    if not con.execute("SELECT 1 FROM sqlite_master WHERE name = 'paginas_de_imagen'").fetchone():
        return set()
    return {(a, int(p)) for a, p in con.execute('SELECT archivo, pagina FROM paginas_de_imagen')}


def leer_catalogo(carpeta: Path) -> dict[str, list[dict]]:
    """De cada ficha del catálogo, sus equipos: el archivo .yaml, el código, el estado y la nota de cada uno. Una
    ficha de una serie trae varios (un .yaml por código), y alguno puede estar marcado «no-usar» y otro no."""
    import yaml

    fichas: dict[str, list[dict]] = {}
    for archivo in sorted(carpeta.rglob('*.yaml')):
        datos = yaml.safe_load(archivo.read_text(encoding='utf-8')) or {}
        if isinstance(datos, dict) and datos.get('ficha'):
            fichas.setdefault(datos['ficha'], []).append({
                'yaml': archivo.relative_to(carpeta).as_posix(),
                'codigo': datos.get('codigo') or archivo.stem,
                'estado': datos.get('estado', ''),
                'nota': ' '.join(str(datos.get('nota', '')).split())})
    return fichas


def anotar(filas: list[Fila], catalogo: dict[str, list[dict]]) -> None:
    """«NO USAR» si todos los equipos de la ficha lo están; si no, los que sí están verificados, y los que no se
    pueden usar, con su código."""
    for f in filas:
        equipos = catalogo.get(f.archivo)
        if not equipos:
            continue
        malos = [e for e in equipos if e['estado'] == 'no-usar']
        buenos = [e for e in equipos if e['estado'] != 'no-usar']
        if not buenos:
            notas = list(dict.fromkeys(e['nota'] for e in malos if e['nota']))
            f.no_usar = ' '.join(notas) or 'Ficha marcada «no-usar» en el catálogo.'
            continue
        f.catalogo = ', '.join(e['yaml'] for e in buenos)
        if malos:
            f.no_usar = 'solo para ' + ', '.join(e['codigo'] for e in malos) + ': ' + \
                        ' '.join(dict.fromkeys(e['nota'] for e in malos if e['nota']))


def indice_del_catalogo(carpeta: Path | None) -> Path | None:
    """El índice que dice «indice:» el catalogo.yaml de la carpeta del catálogo, relativo a ella."""
    import yaml

    if carpeta is None or not (carpeta / 'catalogo.yaml').is_file():
        return None
    conf = yaml.safe_load((carpeta / 'catalogo.yaml').read_text(encoding='utf-8')) or {}
    if not isinstance(conf, dict) or not conf.get('indice'):
        return None
    ruta = Path(str(conf['indice'])).expanduser()
    return ruta if ruta.is_absolute() else carpeta / ruta


def main() -> int:
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('pregunta')
    ap.add_argument('--indice', type=Path,
                    help='el índice .sqlite (por defecto, el de «indice:» en el catalogo.yaml de --catalogo)')
    ap.add_argument('-n', type=int, default=5)
    ap.add_argument('--tipo', help='parte de la carpeta: «inversores», «01-modulos»')
    ap.add_argument('--marca', help='carpeta de la marca: «huawei»')
    ap.add_argument('--catalogo', type=Path,
                    help='carpeta del catálogo verificado (por defecto, ../catalogo)')
    ap.add_argument('--json', action='store_true')
    args = ap.parse_args()

    indice = args.indice or indice_del_catalogo(args.catalogo)
    if indice is None:
        print('Falta el índice: usa --indice o --catalogo con «indice:» en su catalogo.yaml', file=sys.stderr)
        return 2
    if not indice.is_file():
        print(f'No encuentro el índice: {indice}', file=sys.stderr)
        return 2
    con = sqlite3.connect(f'file:{indice.resolve().as_posix()}?mode=ro', uri=True)
    conceptos, filas = buscar(con, args.pregunta, args.n, args.tipo, args.marca)
    carpeta = args.catalogo or indice.resolve().parent.parent / 'catalogo'
    if carpeta.is_dir():
        anotar(filas, leer_catalogo(carpeta))
    elif args.catalogo:
        print(f'No encuentro el catálogo: {carpeta}', file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps({'pregunta': args.pregunta,
                          'conceptos': [c.nombre for c in conceptos],
                          'resultados': [f.resumen() for f in filas]},
                         ensure_ascii=False, indent=2))
        return 0
    print('Busca: ' + ' · '.join(f'{c.nombre} ({c.idf:.1f})' for c in conceptos))
    if not filas:
        print('Sin resultados.')
        return 1
    for i, f in enumerate(filas, start=1):
        print(f'\n{i}. {f.archivo} · pág. {f.pagina}' + (f' · {f.documento}' if f.documento else '')
              + (f' · {f.codigos}' if f.codigos else ''))
        if f.no_usar:
            print(f'   NO USAR: {f.no_usar}')
        if f.catalogo:
            print(f'   catálogo verificado: {f.catalogo}')
        if f.de_imagen:
            print('   leída de imagen: la página es imagen y su texto es una transcripción; '
                  'revisa la cifra en el PDF')
        print(f'   cubre: {", ".join(f.cubiertos)} · puntaje {f.puntaje:.1f}')
        print(f'   {f.extracto}')
    return 0


if __name__ == '__main__':
    sys.exit(main())

"""Verifica el catálogo de equipos contra sus fichas técnicas en PDF.

Uso:
    python verificar_catalogo.py --catalogo <carpeta> [--fichas <carpeta>] [--transcripciones <carpeta>]
                                 [--informe VERIFICACION.md] [--sello] [--solo <código o archivo>]

La carpeta de las fichas sale de `catalogo.yaml`, en la raíz del catálogo (`fichas: ../fichas`), si no se da
--fichas; la de las transcripciones de las páginas que son imagen, de su `indice` (`transcripciones` junto a él). Con
--sello escribe `sello.json` en el catálogo: la huella (SHA-256) de cada archivo, su resultado, lo leído de una imagen
(`de_imagen`) y lo demás que quedó a ojo (`a_ojo`). La skill prediseno-fv lo lee: no usa un equipo con fallas y avisa
si su archivo cambió después de verificarlo.

Cada archivo YAML del catálogo describe un equipo: un módulo o un inversor, con
los campos que pide la skill prediseno-fv, o cualquier otro equipo de la carpeta
de fichas (microinversor, batería, controlador, estructura, cable, monitoreo o
accesorio), con los de su lista y campos libres con su unidad en el nombre
(references/catalogo_equipos.md). Cada cifra o dato lleva la página y la frase de
la ficha de donde sale. El verificador comprueba, sin red ni APIs, solo con el
texto del PDF, como lo lee leer_pdf.py:

1. Identidad: que la ficha exista, que la referencia del producto esté en ella y
   que la potencia del nombre aparezca (sin contar tildes ni mayúsculas). Así se
   detectan las fichas cruzadas. Si la carpeta de las fichas tiene INDICE.csv
   (columnas archivo, producto y codigo, separadas por «;»), también que el equipo
   figure en él con ese código y ese producto. Si la ficha es toda imagen, la
   referencia se busca en su transcripción y la identidad queda a ojo.
2. Citas: que la frase esté en esa página y que la cifra esté en la frase. La frase
   se compara sin contar los espacios que no separan dos cifras: «8/16 cadenas» vale
   por «8/16cadenas», pero «1 100» no vale por «1100». Una cifra puede estar en la
   unidad mil veces mayor con su símbolo: «1.8 kV» por 1800 V.
3. Columnas: en las fichas de una serie (varias potencias en una tabla), que la
   cifra o su celda esté debajo del encabezado de su columna, por su posición en la
   página. El encabezado puede ser de varias palabras («6K PACK»), y una celda
   compartida debe quedar centrada entre las dos columnas que se nombran.
4. Coherencia: Voc > Vmp, Isc > Imp, Pmax ≈ Vmp × Imp, signos de los
   coeficientes, ventana MPPT dentro de la tensión máxima, corriente AC que
   alcanza para la potencia de esa tensión, etc.
5. Un solo YAML por código (o, sin código, por nombre de archivo): si se repite, el
   motor no sabría cuál usar. Cuenta como falla aunque el equipo sea «no-usar».

Lo que se leyó de una imagen (`metodo: imagen`) no se puede comprobar así, y una
columna que el verificador no ubica (`metodo: ojo`, con su nota) tampoco: quedan
listados para revisarlos a ojo. Un campo sin dato (`valor: null`) debe decir por
qué en `nota`.

Sale con código 1 si hay una falla que no estaba anotada.
"""

from __future__ import annotations

import argparse
import csv
import datetime
import hashlib
import json
import math
import re
import sys
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from indexar_fichas import leer_transcripciones  # noqa: E402
from leer_pdf import Ficha, compactar, normalizar  # noqa: E402

CAMPOS = {
    'modulo': {
        'obligatorios': [
            'pmax_w', 'voc_v', 'isc_a', 'vmp_v', 'imp_a',
            'coef_voc_pct_c', 'coef_isc_pct_c', 'coef_pmax_pct_c',
            'fusible_max_serie_a', 'bifacial', 'largo_m', 'ancho_m',
            'tension_max_sistema_v', 'peso_kg', 'marco_mm',
        ],
        'opcionales': [
            'coef_vmp_pct_c', 'isc_bnpi_a', 'bifacialidad', 'largo_cables_m', 'largo_cables_horizontal_m',
            'sujecion_desde_extremo_m', 'zona_sujecion_m',
        ],
    },
    'inversor': {
        'obligatorios': [
            'pac_kw', 'vdc_max_v', 'mppt_min_v', 'mppt_max_v', 'num_mppt',
            'entradas_por_mppt', 'imax_mppt_a', 'isc_max_mppt_a', 'afci',
        ],
        'opcionales': [
            'eficiencia_pct', 'pac_max_kw', 'pdc_max_recomendada_kwp',
            'dps_integrado', 'fusibles_string', 'seccion_ac_min_mm2',
            'seccion_ac_max_mm2', 'seccion_tierra_min_mm2', 'rcd_min_ma',
        ],
        # Van en cada variante de `variantes_ac` (eficiencia_pct, aquí o en campos). pac_kw, solo si la potencia
        # baja a esa tensión (un Fronius Primo de 15 kW da 13,75 kW a 208 V): entonces manda la de la variante.
        'por_tension': ['vac_v', 'iac_max_a', 'eficiencia_pct', 'pac_kw'],
    },
    # Los equipos que el motor no diseña: el catálogo guarda sus cifras con su página y su cita, para que Claude
    # las use y las cite. Además de los campos de su lista admiten campos libres (`libres`): un número con su
    # unidad al final del nombre (SUFIJOS) o un texto, que debe estar en la cita (references/catalogo_equipos.md).
    'microinversor': {
        'obligatorios': ['pac_w', 'num_mppt', 'vdc_max_v', 'mppt_min_v', 'mppt_max_v', 'isc_max_entrada_a'],
        'opcionales': ['pac_max_w', 'potencia_modulo_w', 'entradas_por_mppt', 'imax_entrada_a', 'vdc_arranque_v',
                       'eficiencia_pct', 'eficiencia_cec_pct', 'eficiencia_mppt_pct', 'unidades_max_ramal', 'peso_kg',
                       'grado_ip', 'temperatura_operacion_c', 'comunicacion'],
        'por_tension': ['vac_v', 'iac_max_a', 'eficiencia_pct', 'unidades_max_ramal'],
        'variantes_opcionales': True,
        'libres': True,
    },
    'bateria': {
        'obligatorios': ['energia_nominal_kwh', 'tension_nominal_v', 'quimica'],
        'opcionales': ['energia_util_kwh', 'capacidad_ah', 'tension_min_v', 'tension_max_v', 'potencia_continua_kw',
                       'potencia_pico_kw', 'corriente_continua_a', 'corriente_pico_a', 'profundidad_descarga_pct',
                       'vida_ciclos', 'modulos_min', 'modulos_max', 'peso_kg', 'grado_ip', 'temperatura_carga_c',
                       'temperatura_descarga_c', 'garantia_anos', 'comunicacion'],
        'libres': True,
    },
    'controlador': {
        'obligatorios': ['corriente_carga_a', 'voc_max_v', 'tension_bateria_v'],
        'opcionales': ['potencia_pv_max_w', 'mppt_min_v', 'mppt_max_v', 'num_mppt', 'eficiencia_pct', 'peso_kg',
                       'grado_ip', 'temperatura_operacion_c', 'comunicacion'],
        'libres': True,
    },
    'estructura': {
        'obligatorios': ['material'],
        'opcionales': ['largo_m', 'alto_mm', 'ancho_mm', 'espesor_mm', 'diametro_mm', 'peso_kg', 'peso_kg_m',
                       'torque_nm', 'marco_mm', 'distancia_max_apoyos_m', 'tornillo', 'acabado', 'norma',
                       'resistencia_mpa', 'fluencia_mpa'],
        'libres': True,
    },
    'cable': {
        'obligatorios': ['conductor', 'tension_nominal_v', 'temperatura_max_c'],
        'opcionales': ['seccion_mm2', 'calibre_awg', 'tension_dc_v', 'aislamiento', 'diametro_exterior_mm',
                       'resistencia_ohm_km', 'ampacidad_a', 'peso_kg_km', 'norma'],
        'libres': True,
    },
    'monitoreo': {'obligatorios': [], 'opcionales': ['comunicacion', 'alimentacion_v', 'consumo_w', 'grado_ip',
                                                     'equipos_max_unidades', 'clase_precision',
                                                     'corriente_primaria_a', 'corriente_secundaria_a',
                                                     'corriente_secundaria_ma', 'temperatura_operacion_c',
                                                     'peso_kg'], 'libres': True},
    'accesorio': {'obligatorios': [], 'opcionales': ['corriente_a', 'tension_v', 'seccion_mm2', 'calibre_awg',
                                                     'largo_m', 'potencia_w', 'grado_ip', 'temperatura_operacion_c',
                                                     'peso_kg'], 'libres': True},
}

# La unidad de un campo libre va al final de su nombre: la buscan en este orden (la más larga primero) y dice qué
# escalas acepta entre el valor del catálogo y la cifra de la ficha. Un conteo empieza por «num_» o termina en
# «_unidades»; una relación sin unidad (DC/AC) empieza por «relacion_». Las imperiales (_lb, _in, _ksi…) son para
# lo que la ficha solo da así: no se convierten.
SUFIJOS = (
    ('_ohm_km', (1,)), ('_kg_km', (1,)), ('_kg_m', (1,)), ('_g_m', (1,)), ('_lb_ft', (1,)), ('_mm2', (1,)),
    ('_grados', (1,)), ('_lb', (1,)), ('_in', (1,)), ('_ft', (1,)), ('_ksi', (1,)), ('_psi', (1,)),
    ('_kwh', (1, 1000)), ('_kwp', (1, 1000)),
    ('_kva', (1, 1000)), ('_kw', (1, 1000)), ('_wh', (1,)), ('_va', (1,)), ('_w', (1,)), ('_kv', (1, 1000)),
    ('_mv', (1,)), ('_v', (1,)), ('_ma', (1,)), ('_ah', (1,)), ('_a', (1,)), ('_mm', (1,)), ('_cm', (1,)),
    ('_m', (1, 1000)), ('_kg', (1, 1000)), ('_g', (1,)), ('_pct', (1,)), ('_c', (1,)), ('_nm', (1,)),
    ('_kn', (1, 1000)), ('_n', (1,)), ('_mpa', (1,)), ('_kpa', (1,)), ('_pa', (1,)), ('_hz', (1,)), ('_db', (1,)),
    ('_awg', (1,)), ('_anos', (1,)), ('_ciclos', (1,)), ('_unidades', (1,)),
)

# La unidad mil veces mayor, si la ficha escribe así la cifra: 1800 V como «1.8 kV», 64 g como «0.064 kg». Solo vale
# con el símbolo escrito junto a la cifra, para no tomar una llamada de nota («1») por 1000 V.
MAYOR = {'_v': 'kV', '_w': 'kW', '_wh': 'kWh', '_va': 'kVA', '_g': 'kg', '_n': 'kN', '_pa': 'kPa', '_ma': 'A',
         '_mm': 'm'}

POCO_TEXTO = 200    # una página con menos letras que esto es imagen (como en pendientes_catalogo.py)
# Dos palabras de un renglón son de la misma celda si las separa menos que esto × su alto. Medido en las fichas: el
# espacio entre palabras es de 0,4 a 0,6 veces su alto; el hueco entre dos columnas, de 1,6 veces o más.
HUECO_CELDA = 0.75
# Entre dos palabras de un encabezado escrito entero («vs 70», «LONGITUD TOTAL»): con letra pequeña el espacio llega a
# 0,76 veces el alto (Studer), y sigue lejos del hueco entre columnas.
HUECO_FRASE = 1.2

NUM = re.compile(r'[-+]?\d+(?:[.,]\d+)*')

# Categorías de cada comprobación.
OK = 'ok'
FALLA = 'falla'
AVISO = 'aviso'
OJO = 'imagen'      # leído de una imagen: revisar a ojo
SIN_DATO = 'sin dato'


def candidatos(token: str) -> set[float]:
    """Valores posibles de un número escrito: con punto o coma decimal, o de miles.

    «1,100» puede ser 1100 o 1,1; «0.045» solo 0,045 (un grupo de miles no empieza
    por 0). Con un guion delante se acepta también el positivo: puede ser un rango.
    """
    negativo = token.startswith('-')
    t = token.lstrip('+-')
    partes = re.split(r'[.,]', t)
    valores: set[float] = set()
    if len(partes) == 1:
        valores.add(float(t))
    else:
        primero = partes[0]
        if all(len(p) == 3 for p in partes[1:]) and 1 <= len(primero) <= 3 and not primero.startswith('0'):
            valores.add(float(''.join(partes)))
        if all(len(p) == 3 for p in partes[1:-1]):
            valores.add(float(''.join(partes[:-1]) + '.' + partes[-1]))
    if negativo:
        valores |= {-v for v in valores}
    return valores


def numeros(texto: str) -> set[float]:
    salida: set[float] = set()
    for m in NUM.finditer(normalizar(texto)):
        salida |= candidatos(m.group())
    return salida


def igual(a: float, b: float) -> bool:
    return math.isclose(a, b, rel_tol=1e-6, abs_tol=1e-9)


def unidad(campo: str) -> tuple[str, tuple[float, ...]] | None:
    """(sufijo, escalas) de la unidad al final del nombre del campo; None si no termina en una conocida."""
    for sufijo, escalas in SUFIJOS:
        if campo.endswith(sufijo):
            return sufijo, escalas
    return None


def factores(campo: str) -> tuple[float, ...]:
    """Escalas aceptadas entre el valor del catálogo y el de la ficha: kW ↔ W, kWh ↔ Wh, m ↔ mm, kg ↔ g, kN ↔ N."""
    if campo == 'bifacialidad':
        return (1, 100)           # fracción ↔ %
    u = unidad(campo)
    return u[1] if u else (1,)


def en_unidad_mayor(campo: str, v: float, cita: str) -> bool:
    """La cifra está en la cita en la unidad mil veces mayor, con su símbolo junto a ella (MAYOR)."""
    u = unidad(campo)
    simbolo = MAYOR.get(u[0]) if u else None
    if not simbolo:
        return False
    # Puede llevar pegado AC o DC («1,8kVDC»), pero no otra unidad («1 kVA» no es 1000 V).
    patron = r'([-+]?\d+(?:[.,]\d+)*)\s*' + re.escape(simbolo) + r'(?:AC|DC|CA|CC|ac|dc)?(?![A-Za-z])'
    return any(igual(c, v / 1000) for m in re.finditer(patron, normalizar(cita)) for c in candidatos(m.group(1)))


def plano(texto) -> str:
    """Para comparar palabras: sin tildes y en mayúsculas («Diámetro» = «DIAMETRO», «Unión» = «UNION»)."""
    t = unicodedata.normalize('NFKD', normalizar(str(texto)))
    return ''.join(c for c in t if not unicodedata.combining(c)).upper()


def tokens(texto) -> set[str]:
    return {t for t in re.split(r'[^A-Z0-9]+', plano(texto)) if t}


@dataclass
class Resultado:
    campo: str
    categoria: str
    detalle: str


@dataclass
class Equipo:
    archivo: Path
    datos: dict
    resultados: list[Resultado] = field(default_factory=list)
    identidad_ok: bool = True

    def nota(self, campo: str, categoria: str, detalle: str) -> None:
        self.resultados.append(Resultado(campo, categoria, detalle))

    @property
    def nombre(self) -> str:
        codigo = self.datos.get('codigo') or 'sin código'
        return f'{codigo} · {self.datos.get("producto", "?")}'

    def cuenta(self, categoria: str) -> int:
        return sum(1 for r in self.resultados if r.categoria == categoria)


class Fichas:
    """Abre cada PDF una vez y guarda el texto normalizado de cada página."""

    def __init__(self, carpeta: Path, transcripciones: dict[tuple[str, int], str] | None = None):
        self.carpeta = carpeta
        self.transcripciones = transcripciones or {}   # {(ficha, página): texto} de las páginas que son imagen
        self._fichas: dict[str, Ficha] = {}
        self._texto: dict[tuple[str, int], str] = {}

    def ficha(self, ruta: str) -> Ficha:
        if ruta not in self._fichas:
            self._fichas[ruta] = Ficha(self.carpeta / ruta)
        return self._fichas[ruta]

    def paginas(self, ruta: str) -> int:
        return len(self.ficha(ruta))

    def texto(self, ruta: str, pagina: int) -> str:
        clave = (ruta, pagina)
        if clave not in self._texto:
            self._texto[clave] = normalizar(self.ficha(ruta).texto(pagina))
        return self._texto[clave]

    def texto_total(self, ruta: str) -> str:
        return ' '.join(self.texto(ruta, i + 1) for i in range(self.paginas(ruta)))

    def es_imagen(self, ruta: str) -> bool:
        """Ninguna página de la ficha tiene texto: es un escaneo o una imagen."""
        return all(len(self.texto(ruta, i + 1)) < POCO_TEXTO for i in range(self.paginas(ruta)))

    def transcrito(self, ruta: str) -> str:
        """El texto de las transcripciones de la ficha (buscador/transcripciones), o '' si no tiene."""
        return ' '.join(normalizar(t) for (archivo, _), t in sorted(self.transcripciones.items()) if archivo == ruta)


def cita_en(cita: str, texto: str) -> bool:
    """La cita está en el texto normalizado de la página, o lo está sin contar los espacios
    que no separan dos cifras (la ficha puede juntar dos palabras o separar un signo)."""
    cita = normalizar(cita)
    return bool(cita) and (cita in texto or compactar(cita) in compactar(texto))


def leer_indice(ruta: Path) -> list[dict] | None:
    """Las filas de INDICE.csv; None si no hay. El código va en la primera columna que empiece por
    «codigo» («codigo», «codigo proveedor»...)."""
    if not ruta.is_file():
        return None
    with open(ruta, encoding='utf-8-sig', newline='') as f:
        filas = list(csv.DictReader(f, delimiter=';'))
    for fila in filas:
        fila['codigo'] = next((v or '' for k, v in fila.items() if k and k.strip().lower().startswith('codigo')), '')
    return filas


def nominal_en_nombre(nombre: str, nominal: float) -> bool:
    """La potencia nominal está en el nombre: como número o dentro de un rango «a-b», en su unidad o en la mil veces
    menor (un inversor de 3,6 kW se llama «MINI-3600»; un Studer de 2,6 kVA, «XTM 2600»)."""
    texto = normalizar(str(nombre))
    objetivos = (nominal, nominal * 1000)
    for m in re.finditer(r'(\d+(?:\.\d+)?)\s*-\s*(\d+(?:\.\d+)?)', texto):
        a, b = float(m.group(1)), float(m.group(2))
        if a < b and any(a <= o <= b for o in objetivos):
            return True
    return any(igual(float(m.group(1)), o) for m in re.finditer(r'(\d+(?:\.\d+)?)', texto) for o in objetivos)


RANGO_POTENCIA = re.compile(
    r'(\d+(?:[.,]\d+)?)\s*(kW|Wp|W)?\s*(?:-|~|a|to)\s*(\d+(?:[.,]\d+)?)\s*(kW|Wp|W|M)\b')


def rango_de_potencia(texto: str, nominal: float) -> str | None:
    """Un rango de potencias de la serie («3.8 kW a 15.0 kW», «595~625M») que cubre la nominal.

    Exige la unidad después de la segunda cifra: así no cuenta un rango de altitud o de
    temperatura («0 - 4,000 m»).
    """
    for m in RANGO_POTENCIA.finditer(texto):
        a = float(m.group(1).replace(',', '.'))
        b = float(m.group(3).replace(',', '.'))
        if a < b and (a <= nominal <= b or a <= nominal * 1000 <= b):
            return m.group(0)
    return None


# ---------------------------------------------------------------- identidad

def verificar_identidad(eq: Equipo, fichas: Fichas, indice: list[dict] | None) -> None:
    d = eq.datos
    ficha = d.get('ficha')
    if not ficha or not (fichas.carpeta / ficha).exists():
        eq.nota('ficha', FALLA, f'no existe la ficha «{ficha}»')
        eq.identidad_ok = False
        return

    if indice is not None:
        codigo = d.get('codigo')
        filas = [f for f in indice if f['archivo'] == ficha and (f['codigo'] or None) == codigo]
        if not filas:
            eq.nota('indice', FALLA, f'INDICE.csv no tiene una fila con el código {codigo} y esa ficha')
        elif not any(f['producto'].strip() == d.get('producto', '').strip() for f in filas):
            eq.nota('indice', FALLA, f'el producto no coincide con INDICE.csv: «{filas[0]["producto"]}»')
        else:
            eq.nota('indice', OK, 'código, producto y ficha coinciden con INDICE.csv')

    # Una ficha que es solo imagen no tiene texto que comparar. Su identidad se lee en la transcripción de sus páginas
    # (buscador/transcripciones), si la tiene, y queda para revisarla a ojo; sin transcripción, también a ojo. Si la
    # transcripción no menciona la referencia, falla como cualquier ficha.
    imagen = fichas.es_imagen(ficha)
    transcrito = fichas.transcrito(ficha) if imagen else ''
    texto = fichas.texto_total(ficha) + (' ' + transcrito if transcrito else '')
    en_ficha = tokens(texto)

    def comprobar(campo: str, encontrado: bool, que: str, si_falla: str, critico: bool = True) -> None:
        if imagen and (encontrado or not transcrito):
            detalle = (f'la ficha es imagen; según su transcripción, {que}' if encontrado
                       else 'la ficha es imagen y no tiene transcripción: no se pudo comprobar')
            eq.nota(campo, OJO, f'{detalle}; revisar a ojo')
        elif encontrado:
            eq.nota(campo, OK, que)
        else:
            eq.nota(campo, FALLA, si_falla)
            if critico:
                eq.identidad_ok = False

    referencia = tokens(d.get('referencia', ''))
    if not referencia:
        eq.nota('referencia', FALLA, 'falta `referencia`')
        eq.identidad_ok = False
    else:
        fuera_del_nombre = referencia - tokens(d.get('producto', ''))
        if fuera_del_nombre:
            eq.nota('referencia', FALLA, f'la referencia no sale del nombre del producto: {sorted(fuera_del_nombre)}')
            eq.identidad_ok = False
        # Una palabra sin cifras (BIFACIAL, PRIMO) también vale pegada a otra («720BIFACIAL»),
        # porque la extracción a veces junta palabras. Una con cifras (72HVH) debe estar exacta:
        # así 72HVH no se confunde con 72HVHF.
        compacto = re.sub(r'[^A-Z0-9]', '', plano(texto))
        faltan = {t for t in referencia - en_ficha if not (t.isalpha() and len(t) >= 4 and t in compacto)}
        comprobar('referencia', not faltan, f'la ficha menciona {" ".join(sorted(referencia))}',
                  f'la ficha no menciona {sorted(faltan)}: es de otro equipo o de otra variante')

    nominal = d.get('nominal')
    if nominal is None:
        # La potencia del nombre ancla la columna de un módulo o de un inversor. Los demás equipos pueden no
        # tener una (un riel, un conector): su identidad la dan la referencia y el índice.
        if not CAMPOS.get(d.get('tipo'), {}).get('libres'):
            eq.nota('nominal', FALLA, 'falta `nominal`')
            eq.identidad_ok = False
    elif not isinstance(nominal, (int, float)) or isinstance(nominal, bool):
        eq.nota('nominal', FALLA, f'`nominal` debe ser un número: {nominal!r}')
        eq.identidad_ok = False
    else:
        if not nominal_en_nombre(d.get('producto', ''), nominal):
            eq.nota('nominal', FALLA, f'{nominal} no está en el nombre del producto')
            eq.identidad_ok = False
        objetivos = [nominal * k for k in (1, 1000)]
        rango = rango_de_potencia(texto, nominal)
        if any(igual(n, o) for n in numeros(texto) for o in objetivos):
            comprobar('nominal', True, f'la ficha trae la potencia {nominal}', '')
        elif rango:
            # Más débil: la cifra no está escrita (p. ej., la tabla es una imagen), pero la
            # serie de la ficha la cubre.
            comprobar('nominal', True, f'la potencia {nominal} está dentro del rango «{rango}» de la ficha', '')
        else:
            comprobar('nominal', False, f'que traiga la potencia {nominal}',
                      f'la ficha no trae la potencia {nominal}: es de otra serie')

    modelo = d.get('modelo_en_ficha')
    if modelo:
        faltan = tokens(modelo) - en_ficha
        comprobar('modelo_en_ficha', not faltan, f'la ficha trae «{modelo}»', f'«{modelo}» no está en la ficha',
                  critico=False)


# ------------------------------------------------------------------ columnas

def rotulo_de(cita: str) -> str:
    """El rótulo de la fila: el texto de la cita antes de su primera cifra."""
    m = re.search(r'\d', cita)
    return cita[: m.start()].strip(' :-') if m else ''


def ubicar(palabras: list, frase: str) -> list[tuple]:
    """Dónde está la frase: una o varias palabras seguidas, de izquierda a derecha, en un mismo renglón, sin contar
    tildes ni mayúsculas. Se ordenan por su x: el PDF no siempre las guarda en el orden en que se leen («vs vs 70
    120»). Entre dos palabras de la frase cabe un espacio, no el hueco entre dos columnas.
    Da (x0, y0, x1, y1, texto) de cada aparición."""
    partes = plano(frase).split()
    salida = []
    for w in palabras if partes else ():
        if plano(w[4]) != partes[0]:
            continue
        alto = max(w[3] - w[1], 1.0)
        # Del mismo renglón si se solapan en alto: las cifras suben más que las minúsculas («vs» y «70»).
        derecha = sorted((p for p in palabras if p is not w and p[0] >= w[2] - 0.5 and
                          min(p[3], w[3]) - max(p[1], w[1]) > 0.5 * min(alto, max(p[3] - p[1], 1.0))),
                         key=lambda p: p[0])
        grupo = [w]
        for p, parte in zip(derecha, partes[1:]):
            if plano(p[4]) != parte or p[0] - grupo[-1][2] > HUECO_FRASE * alto:
                break
            grupo.append(p)
        if len(grupo) == len(partes):
            salida.append((min(g[0] for g in grupo), min(g[1] for g in grupo), max(g[2] for g in grupo),
                           max(g[3] for g in grupo), ' '.join(g[4] for g in grupo)))
    return salida


def celda(palabras: list, w) -> tuple[float, float, str]:
    """La celda de una palabra o frase: ella y sus vecinas de renglón separadas por un espacio, no por el hueco entre
    dos columnas («313.6 V ~ 403.2 V», «2409 / 5310.94», «6K PACK», «100 ± 2»). Da sus bordes y su texto."""
    alto = max(w[3] - w[1], 1.0)
    hueco = HUECO_CELDA * alto
    renglon = [p for p in palabras if min(p[3], w[3]) - max(p[1], w[1]) > 0.5 * alto]
    x0, x1, izq, der = w[0], w[2], [], []
    for p in sorted((p for p in renglon if p[2] <= w[0] + 0.5), key=lambda p: -p[2]):
        if x0 - p[2] > hueco:
            break
        izq.insert(0, p[4])
        x0 = p[0]
    for p in sorted((p for p in renglon if p[0] >= w[2] - 0.5), key=lambda p: p[0]):
        if p[0] - x1 > hueco:
            break
        der.append(p[4])
        x1 = p[2]
    return x0, x1, ' '.join(izq + [w[4]] + der)


def cabeza_sobre(palabras: list, cabezas: list, w, frase: str) -> tuple[tuple | None, bool]:
    """El encabezado más cercano por encima de la palabra (la tabla puede repetirse). Si en ese renglón la frase
    aparece más de una vez («DIÁMETRO» y «DIÁMETRO DE LA CABEZA»), vale la que es toda su celda; si no hay una sola
    así, es ambiguo: da (None, True)."""
    arriba = [h for h in cabezas if h[3] <= w[1] + 1]
    if not arriba:
        return min(cabezas, key=lambda c: abs(c[1] - w[1])), False
    # Del mismo renglón si se solapan en alto: dos celdas de un renglón no empiezan a la misma altura si su letra es
    # de otro tamaño (los dos «DIÁMETRO» de Alurack, a 3 pt).
    cerca = max(arriba, key=lambda c: c[1])
    mismas = [c for c in arriba if min(c[3], cerca[3]) - max(c[1], cerca[1]) >
              0.5 * min(max(c[3] - c[1], 1.0), max(cerca[3] - cerca[1], 1.0))]
    if len(mismas) == 1:
        return mismas[0], False
    enteras = [c for c in mismas if plano(celda(palabras, c)[2]) == plano(frase)]
    return (enteras[0], False) if len(enteras) == 1 else (None, True)


def veces_en_pagina(ficha: Ficha, pagina: int, cita: str) -> int:
    """Cuántas veces está la cita en la página (sin contar los espacios que no separan cifras, si así no está)."""
    texto, c = normalizar(ficha.texto(pagina)), normalizar(cita)
    return texto.count(c) or compactar(texto).count(compactar(c))


def rango_en_renglon(palabras: list, w, extremos: tuple[list[float], list[float]] | None) -> list[float]:
    """Si la palabra es la primera cifra de un rango de la lista («313.6 V ~ 403.2 V») y la última está a su derecha en
    el mismo renglón, cerca, el centro de todo el rango: el símbolo del medio no siempre llega como palabra."""
    if not extremos or not any(igual(n, o) for n in numeros(w[4]) for o in extremos[0]):
        return []
    alto = max(w[3] - w[1], 1.0)
    x0, x1, _ = celda(palabras, w)
    centros = []
    for p in palabras:
        if min(p[3], w[3]) - max(p[1], w[1]) > 0.5 * alto and 0 <= p[0] - x1 <= 2.5 * alto and \
                any(igual(n, o) for n in numeros(p[4]) for o in extremos[1]):
            centros.append((x0 + celda(palabras, p)[1]) / 2)
    return centros


def comprobar_columna(ficha: Ficha, pagina: int, encabezado: str, cita: str,
                      objetivos: list[float], con: str | None, fila: str | None = None,
                      extremos: tuple[list[float], list[float]] | None = None) -> tuple[str, str]:
    """La cifra está bajo su columna o, con `con`, en la celda que comparte con esa otra columna. Con `fila`, además,
    en el renglón de ese texto (el código o el nombre del ítem en una tabla con un producto por renglón).

    El encabezado puede ser de varias palabras («6K PACK»). Se mira la cifra y su celda: una celda de varias palabras
    («2409 / 5310.94») va centrada bajo su encabezado aunque cada palabra no lo esté. Con `extremos` (las escalas de la
    primera y la última cifra de un rango), también el centro del rango entero."""
    palabras = ficha.palabras(pagina)
    cabezas = ubicar(palabras, encabezado)
    if not cabezas:
        return AVISO, f'no se encontró el encabezado «{encabezado}» en la página: columna sin comprobar'
    vecinas = ubicar(palabras, con) if con else []
    if con and not vecinas:
        return AVISO, f'no se encontró el encabezado «{con}» en la página: celda compartida sin comprobar'

    valores = []
    for w in palabras:
        if any(igual(n, o) for n in numeros(w[4]) for o in objetivos):
            valores.append(w)
    if not valores:
        return FALLA, 'la cifra no aparece como palabra en la página'

    # Solo las de la fila: la que se pide con `fila` o, si no, la del rótulo de la cita, si se encuentra.
    en_fila = []
    if fila:
        cajas = ficha.buscar(pagina, fila)
        if not cajas:
            return FALLA, f'no se encontró la fila «{fila}» en la página'
        for _, y0, _, y1 in cajas:
            en_fila += [w for w in valores if y0 - 3 <= (w[1] + w[3]) / 2 <= y1 + 3]
        if not en_fila:
            return FALLA, f'la cifra no está en la fila de «{fila}»: ¿la de otro ítem?'
        lugar = f'en la fila de «{fila}»'
    else:
        # El renglón de la cifra: el de su rótulo (el texto de la cita antes de la primera cifra) o, si la cita no
        # lo trae o no se halla, el de la cita misma, si está una sola vez en la página.
        rotulo = rotulo_de(cita)
        if len(rotulo) >= 4:
            for _, y0, _, y1 in ficha.buscar(pagina, rotulo):
                en_fila += [w for w in valores if y0 - 3 <= (w[1] + w[3]) / 2 <= y1 + 3]
        lugar = 'en su fila'
        if not en_fila and veces_en_pagina(ficha, pagina, cita) == 1:
            for _, y0, _, y1 in ficha.buscar(pagina, cita):
                en_fila += [w for w in valores if y0 - 3 <= (w[1] + w[3]) / 2 <= y1 + 3]
            lugar = 'en el renglón de la cita'
    candidatas = en_fila or valores

    peor, ambiguo = None, False
    for w in candidatas:
        x0, x1, _ = celda(palabras, w)
        # La cifra sola, toda su celda y, si es un rango, el rango entero.
        puntos = ((w[0] + w[2]) / 2, (x0 + x1) / 2, *rango_en_renglon(palabras, w, extremos))
        h, dudoso = cabeza_sobre(palabras, cabezas, w, encabezado)
        if h is None:
            ambiguo = ambiguo or dudoso
            continue
        if con:
            # Celda compartida: centrada entre las dos columnas, no bajo una sola. Una cifra
            # que solo es de una de ellas queda a media distancia del centro y no pasa.
            v, dudoso = cabeza_sobre(palabras, vecinas, w, con)
            if v is None:
                ambiguo = ambiguo or dudoso
                continue
            c1, c2 = (h[0] + h[2]) / 2, (v[0] + v[2]) / 2
            centro, tramo = (c1 + c2) / 2, abs(c1 - c2)
            distancia = min(abs(x - centro) for x in puntos)
            bien = distancia <= 0.3 * tramo
            que = f'celda compartida de «{encabezado}» y «{con}»'
        else:
            # Bajo el encabezado o bajo toda su celda («6K» de «6K PACK»), con una holgura de un cuarto de su ancho.
            c0, c1, _ = celda(palabras, h)
            tramos = [(a - max(3.0, 0.25 * (b - a)), b + max(3.0, 0.25 * (b - a))) for a, b in ((h[0], h[2]), (c0, c1))]
            bien = any(a <= x <= b for a, b in tramos for x in puntos)
            distancia = min(min(abs(x - h[0]), abs(x - h[2])) for x in puntos)
            que = f'columna «{encabezado}»'
        if bien:
            if en_fila:
                return OK, f'{que} comprobada {lugar}'
            return AVISO, (f'{que} comprobada, pero no se ubicó el renglón de la cifra (la cita no lleva su rótulo o '
                           f'se repite en la página): revisar a ojo que sea la de su renglón')
        if peor is None or distancia < peor:
            peor = distancia
    if peor is None and ambiguo:
        nombres = f'«{encabezado}»' + (f' o «{con}»' if con else '')
        return AVISO, (f'el encabezado {nombres} se repite en su renglón: escribe todas las palabras de su celda '
                       f'(como «6K PACK»); columna sin comprobar')
    if con:
        return FALLA, f'la cifra no está centrada entre «{encabezado}» y «{con}» (a {peor:.0f} pt): ¿no es compartida?'
    return FALLA, f'la cifra no está bajo «{encabezado}» (a {peor:.0f} pt de la columna): ¿otra columna o celda compartida?'


# -------------------------------------------------------------------- campos

def verificar_campo(eq: Equipo, fichas: Fichas, nombre: str, entrada, etiqueta: str) -> None:
    d = eq.datos
    if not isinstance(entrada, dict) or 'valor' not in entrada:
        eq.nota(etiqueta, FALLA, 'debe ser {valor, pagina, cita} o {valor: null, nota}')
        return
    valor = entrada['valor']
    if valor is None:
        if entrada.get('nota'):
            eq.nota(etiqueta, SIN_DATO, entrada['nota'])
        else:
            eq.nota(etiqueta, FALLA, 'sin dato y sin `nota` que diga por qué')
        return

    pagina = entrada.get('pagina')
    cita = str(entrada.get('cita', ''))
    metodo = entrada.get('metodo')
    if metodo == 'imagen':
        eq.nota(etiqueta, OJO, f'{valor} · p. {pagina}: «{cita}» (de una imagen: revisar a ojo)')
        return
    # `metodo: ojo`: la cita y la cifra están en el texto y se comprueban, pero no su columna, que el verificador no
    # puede ubicar (subcolumnas sin rótulo, una celda alineada a un lado, un plano de taller). Lo comprobó quien lo
    # leyó, y la nota dice cómo; queda para revisarlo a ojo.
    a_ojo = metodo == 'ojo'
    if a_ojo and not entrada.get('nota'):
        eq.nota(etiqueta, FALLA, '`metodo: ojo` necesita su `nota`: dónde está la cifra y por qué no se comprueba')
        return
    if metodo is not None and not a_ojo:
        eq.nota(etiqueta, FALLA, f'`metodo` es imagen u ojo, no {metodo!r}')
        return
    bien = OJO if a_ojo else OK
    sufijo = f' (columna comprobada a ojo: {entrada["nota"]})' if a_ojo else ''

    # `fuente`: otro documento del mismo equipo (su manual, su garantía), en la carpeta de las fichas, cuando la
    # cifra no está en la ficha.
    ruta = entrada.get('fuente') or d['ficha']
    if not (fichas.carpeta / ruta).is_file():
        eq.nota(etiqueta, FALLA, f'no existe la fuente «{ruta}»')
        return
    donde = f'{"de " + Path(ruta).name + ", " if entrada.get("fuente") else ""}p. {pagina}'
    total = fichas.paginas(ruta)
    if not isinstance(pagina, int) or not 1 <= pagina <= total:
        eq.nota(etiqueta, FALLA, f'página {pagina} fuera de {"la fuente" if entrada.get("fuente") else "la ficha"} '
                                 f'({total} páginas)')
        return
    if not cita_en(cita, fichas.texto(ruta, pagina)):
        eq.nota(etiqueta, FALLA, f'la cita no está en la página {pagina}: «{cita}»')
        return

    if a_ojo and entrada.get('col'):
        eq.nota(etiqueta, FALLA, '`metodo: ojo` va sin `col`: es para la columna que el verificador no puede ubicar')
        return
    if isinstance(valor, bool):
        eq.nota(etiqueta, bien, f'{valor} · {donde}: «{cita}»{sufijo}')
        # Lo que la ficha da como opcional no es ni sí ni no: depende de lo que se compre. Puede ser de otra cosa de
        # la misma frase («Tipo II CC / Tipo II CA (Tipo I CA opcional)»): por eso es un aviso.
        if re.search(r'\b(opcional|optional|opci[oó]n|option)\b', normalizar(cita), re.I):
            eq.nota(etiqueta, AVISO, f'la cita dice «opcional»: si lo es esta función, va con valor null y su nota')
        return
    if isinstance(valor, str):
        # Un texto (el material, la química, el conductor) vale si está en la cita, sin contar mayúsculas.
        if not valor.strip() or normalizar(valor).casefold() not in normalizar(cita).casefold():
            eq.nota(etiqueta, FALLA, f'«{valor}» no está en la cita «{cita}»')
            return
        eq.nota(etiqueta, bien, f'{valor} · {donde}: «{cita}»{sufijo}')
        return

    lista = valor if isinstance(valor, list) else [valor]
    en_cita = numeros(cita)
    formula = entrada.get('formula')
    objetivos_col: list[float] = []
    por_valor: list[list[float]] = []      # las escalas de cada cifra de la lista, para ubicar un rango entero
    for v in lista:
        antes = len(objetivos_col)
        if not isinstance(v, (int, float)):
            eq.nota(etiqueta, FALLA, f'valor no numérico: {v!r}')
            return
        if formula:
            if not re.fullmatch(r'[\d.\s+*/()-]+', formula):
                eq.nota(etiqueta, FALLA, f'fórmula no admitida: {formula}')
                return
            resultado = eval(formula, {'__builtins__': {}}, {})  # solo cifras y + - * / ( )
            if not igual(resultado, v):
                eq.nota(etiqueta, FALLA, f'{formula} = {resultado:g}, no {v}')
                return
            sueltas = [float(x) for x in re.findall(r'\d+(?:\.\d+)?', formula)]
            ausentes = [x for x in sueltas if not any(igual(x, n) for n in en_cita)]
            if ausentes:
                eq.nota(etiqueta, FALLA, f'las cifras {ausentes} de la fórmula no están en la cita')
                return
            objetivos_col += sueltas
        else:
            escalas = [v * k for k in factores(nombre)]
            if not any(igual(n, e) for n in en_cita for e in escalas):
                if not en_unidad_mayor(nombre, v, cita):
                    eq.nota(etiqueta, FALLA, f'{v} no está en la cita «{cita}»')
                    return
                escalas = [v / 1000]     # 1800 V escrito «1.8 kV»
            objetivos_col += escalas
        por_valor.append(objetivos_col[antes:])

    detalle = f'{valor} · {donde}: «{cita}»' + (f' ({formula})' if formula else '')
    col = entrada.get('col')
    if a_ojo:
        eq.nota(etiqueta, OJO, detalle + sufijo)
        return
    if col:
        # true: bajo la columna del equipo (`columna.encabezado`, la de su potencia en una serie). {con}: en la
        # celda que comparte con esa otra columna. {encabezado}: bajo esa columna, propia del campo (LARGO,
        # PESO), y con {fila}, en el renglón de ese texto (el código del ítem).
        encabezado = (col.get('encabezado') if isinstance(col, dict) else None) or (d.get('columna') or {}).get('encabezado')
        if not encabezado:
            eq.nota(etiqueta, FALLA, 'marcado `col` pero sin encabezado: ni `columna.encabezado` del equipo ni '
                                     '`col.encabezado` del campo')
            return
        if col is True:
            con, fila = None, None
        elif isinstance(col, dict) and (col.get('con') or col.get('encabezado') or col.get('fila')):
            con, fila = col.get('con'), col.get('fila')
        else:
            eq.nota(etiqueta, FALLA, '`col` es true (la columna del equipo), {con: <encabezado vecino>} (celda '
                                     'compartida) o {encabezado: <columna>, fila: <texto del renglón>}')
            return
        extremos = (por_valor[0], por_valor[-1]) if len(por_valor) >= 2 and not formula else None
        estado, explicacion = comprobar_columna(fichas.ficha(ruta), pagina, encabezado, cita, objetivos_col, con, fila,
                                                extremos)
        eq.nota(etiqueta, estado, f'{detalle} · {explicacion}')
        return
    eq.nota(etiqueta, OK, detalle)


def valores_planos(eq: Equipo) -> dict:
    return {k: (v.get('valor') if isinstance(v, dict) else None) for k, v in (eq.datos.get('campos') or {}).items()}


# ----------------------------------------------------------------- coherencia

def coherencia_modulo(eq: Equipo, v: dict) -> None:
    def hay(*claves):
        return all(isinstance(v.get(c), (int, float)) and not isinstance(v.get(c), bool) for c in claves)

    reglas = []
    if hay('voc_v', 'vmp_v'):
        reglas.append(('Voc > Vmp', v['voc_v'] > v['vmp_v']))
    if hay('isc_a', 'imp_a'):
        reglas.append(('Isc > Imp', v['isc_a'] > v['imp_a']))
    if hay('pmax_w', 'vmp_v', 'imp_a'):
        error = abs(v['vmp_v'] * v['imp_a'] - v['pmax_w']) / v['pmax_w']
        reglas.append((f'Pmax ≈ Vmp × Imp (difiere {error:.1%})', error <= 0.02))
    if hay('coef_voc_pct_c'):
        reglas.append(('coef. de Voc negativo', v['coef_voc_pct_c'] < 0))
    if hay('coef_pmax_pct_c'):
        reglas.append(('coef. de Pmax negativo', v['coef_pmax_pct_c'] < 0))
    if hay('coef_isc_pct_c'):
        reglas.append(('coef. de Isc positivo', v['coef_isc_pct_c'] > 0))
    if hay('largo_m', 'ancho_m'):
        reglas.append(('largo > ancho', v['largo_m'] > v['ancho_m']))
    if hay('isc_bnpi_a', 'isc_a'):
        reglas.append(('Isc BNPI > Isc', v['isc_bnpi_a'] > v['isc_a']))
    if hay('bifacialidad'):
        reglas.append(('bifacialidad entre 0 y 1', 0 < v['bifacialidad'] < 1))
    for texto, cumple in reglas:
        eq.nota('coherencia', OK if cumple else FALLA, texto)
    if v.get('bifacial') is True and v.get('isc_bnpi_a') is None and v.get('bifacialidad') is None:
        eq.nota('coherencia', AVISO, 'bifacial sin Isc BNPI ni bifacialidad: la skill supondrá Isc × 1,10')


def coherencia_inversor(eq: Equipo, v: dict) -> None:
    def num(c):
        x = v.get(c)
        return x if isinstance(x, (int, float)) and not isinstance(x, bool) else None

    reglas = []
    if num('mppt_min_v') is not None and num('mppt_max_v') is not None:
        reglas.append(('MPPT mínima < máxima', v['mppt_min_v'] < v['mppt_max_v']))
    if num('mppt_max_v') is not None and num('vdc_max_v') is not None:
        reglas.append(('MPPT máxima ≤ tensión DC máxima', v['mppt_max_v'] <= v['vdc_max_v']))
    if num('imax_mppt_a') is not None and num('isc_max_mppt_a') is not None:
        reglas.append(('Isc por MPPT ≥ corriente de operación', v['isc_max_mppt_a'] >= v['imax_mppt_a']))
    if num('pac_max_kw') is not None and num('pac_kw') is not None:
        reglas.append(('potencia máxima ≥ nominal', v['pac_max_kw'] >= v['pac_kw']))
    for c in ('num_mppt', 'entradas_por_mppt'):
        if v.get(c) is not None:
            reglas.append((f'{c} entero ≥ 1', isinstance(v[c], int) and v[c] >= 1))

    fases = eq.datos.get('fases')
    if fases not in (1, 3):
        eq.nota('fases', FALLA, '`fases` debe ser 1 (monofásico o fase partida) o 3')
    variantes = eq.datos.get('variantes_ac') or []
    for i, var in enumerate(variantes, start=1):
        vv = {k: (e.get('valor') if isinstance(e, dict) else None) for k, e in var.items()}
        efi = vv.get('eficiencia_pct', v.get('eficiencia_pct'))
        if isinstance(efi, (int, float)):
            reglas.append((f'variante {i}: eficiencia entre 90 y 100 %', 90 < efi <= 100))
        # La potencia a esa tensión: la de la variante, si baja ahí (Primo 15.0-1: 13,75 kW a 208 V), o la nominal.
        pac = vv.get('pac_kw') if isinstance(vv.get('pac_kw'), (int, float)) else num('pac_kw')
        if isinstance(vv.get('pac_kw'), (int, float)) and num('pac_kw') is not None:
            reglas.append((f'variante {i}: su potencia ({vv["pac_kw"]} kW) ≤ la nominal', vv['pac_kw'] <= v['pac_kw']))
        if all(isinstance(vv.get(c), (int, float)) for c in ('vac_v', 'iac_max_a')) and pac and fases in (1, 3):
            s_kva = vv['iac_max_a'] * vv['vac_v'] * (math.sqrt(3) if fases == 3 else 1) / 1000
            reglas.append((f'variante {i} ({vv["vac_v"]} V): la corriente AC alcanza para la potencia '
                           f'({s_kva:.1f} kVA ≥ {pac} kW)', s_kva >= 0.95 * pac))
    for texto, cumple in reglas:
        eq.nota('coherencia', OK if cumple else FALLA, texto)


NOMBRE_CAMPO = re.compile(r'[a-z][a-z0-9_]*')


def campo_libre(nombre: str, entrada) -> str | None:
    """Por qué no vale un campo que no está en la lista del tipo; None si vale. Un número lleva su unidad al final
    del nombre (o es un conteo); un texto o un sí/no puede llamarse como sea."""
    if not NOMBRE_CAMPO.fullmatch(nombre):
        return 'el nombre de un campo va en minúsculas, sin tildes ni espacios (como «peso_kg_m»)'
    valor = entrada.get('valor') if isinstance(entrada, dict) else None
    numerico = (isinstance(valor, (int, float)) and not isinstance(valor, bool)) or (
        isinstance(valor, list) and valor and all(isinstance(x, (int, float)) for x in valor))
    if (numerico or valor is None) and not (unidad(nombre) or nombre.startswith(('num_', 'relacion_'))):
        if valor is None and isinstance(entrada, dict) and entrada.get('nota'):
            return None   # sin dato: no hay cifra que medir
        return ('un campo libre con una cifra lleva su unidad al final del nombre (…_v, _a, _w, _kwh, _mm, _m, '
                '_kg, _kg_m, _nm, _c, _pct…), o empieza por «num_» si es un conteo o por «relacion_» si no tiene unidad')
    return None


def coherencia_libre(eq: Equipo, v: dict) -> None:
    """Las reglas que valen para cualquier equipo que el motor no diseña, si trae esos campos."""
    def num(c):
        x = v.get(c)
        return x if isinstance(x, (int, float)) and not isinstance(x, bool) else None

    reglas = []
    if num('mppt_min_v') is not None and num('mppt_max_v') is not None:
        reglas.append(('MPPT mínima < máxima', v['mppt_min_v'] < v['mppt_max_v']))
    tope = num('vdc_max_v') if num('vdc_max_v') is not None else num('voc_max_v')
    if num('mppt_max_v') is not None and tope is not None:
        reglas.append(('MPPT máxima ≤ tensión DC máxima', v['mppt_max_v'] <= tope))
    if num('imax_entrada_a') is not None and num('isc_max_entrada_a') is not None:
        reglas.append(('Isc por entrada ≥ corriente de operación', v['isc_max_entrada_a'] >= v['imax_entrada_a']))
    if num('pac_max_w') is not None and num('pac_w') is not None:
        reglas.append(('potencia máxima ≥ nominal', v['pac_max_w'] >= v['pac_w']))
    if num('energia_util_kwh') is not None and num('energia_nominal_kwh') is not None:
        reglas.append(('energía útil ≤ nominal', v['energia_util_kwh'] <= v['energia_nominal_kwh'] * 1.0001))
    if num('tension_min_v') is not None and num('tension_max_v') is not None:
        reglas.append(('tensión mínima < máxima', v['tension_min_v'] < v['tension_max_v']))
        if num('tension_nominal_v') is not None:
            reglas.append(('tensión nominal dentro del rango',
                           v['tension_min_v'] <= v['tension_nominal_v'] <= v['tension_max_v']))
    for c, x in v.items():
        if c.endswith('_pct') and num(c) is not None:
            reglas.append((f'{c} entre 0 y 100 %', 0 < x <= 100))
        if c.endswith('_c') and isinstance(x, list) and len(x) == 2 and all(isinstance(y, (int, float)) for y in x):
            reglas.append((f'{c}: mínima < máxima', x[0] < x[1]))
        if (c.startswith('num_') or c in ('entradas_por_mppt', 'unidades_max_ramal', 'modulos_min', 'modulos_max')) \
                and x is not None:
            reglas.append((f'{c} entero ≥ 1', isinstance(x, int) and not isinstance(x, bool) and x >= 1))

    fases = eq.datos.get('fases', 1)
    for i, var in enumerate(eq.datos.get('variantes_ac') or [], start=1):
        vv = {k: (e.get('valor') if isinstance(e, dict) else None) for k, e in var.items()}
        if all(isinstance(vv.get(c), (int, float)) for c in ('vac_v', 'iac_max_a')) and num('pac_w') and fases in (1, 3):
            s_va = vv['iac_max_a'] * vv['vac_v'] * (math.sqrt(3) if fases == 3 else 1)
            reglas.append((f'variante {i} ({vv["vac_v"]} V): la corriente AC alcanza para la potencia '
                           f'({s_va:.0f} VA ≥ {v["pac_w"]} W)', s_va >= 0.95 * v['pac_w']))
    for texto, cumple in reglas:
        eq.nota('coherencia', OK if cumple else FALLA, texto)


# ------------------------------------------------------------------- equipo

def verificar_equipo(eq: Equipo, fichas: Fichas, indice: list[dict] | None) -> None:
    d = eq.datos
    tipo = d.get('tipo')
    if tipo not in CAMPOS:
        eq.nota('tipo', FALLA, f'tipo desconocido: {tipo!r}')
        return
    verificar_identidad(eq, fichas, indice)
    if d.get('estado') == 'no-usar':
        if eq.identidad_ok:
            eq.nota('estado', AVISO, 'marcado no-usar, pero la ficha parece corresponder')
        return
    if not eq.identidad_ok:
        return

    campos = d.get('campos') or {}
    reglas = CAMPOS[tipo]
    conocidos = set(reglas['obligatorios']) | set(reglas['opcionales'])
    for nombre in reglas['obligatorios']:
        if nombre not in campos:
            eq.nota(nombre, FALLA, 'falta el campo (si la ficha no lo trae: valor null y su nota)')
    if reglas.get('libres') and not campos:
        eq.nota('campos', FALLA, 'el equipo no trae ninguna cifra ni ningún dato de su ficha')
    for nombre, entrada in campos.items():
        if nombre not in conocidos:
            problema = campo_libre(nombre, entrada) if reglas.get('libres') else 'campo que la skill no conoce'
            if problema:
                eq.nota(nombre, FALLA, problema)
                continue
        verificar_campo(eq, fichas, nombre, entrada, nombre)

    v = valores_planos(eq)
    if tipo == 'modulo':
        if isinstance(v.get('pmax_w'), (int, float)) and not igual(v['pmax_w'], d.get('nominal', -1)):
            eq.nota('nominal', FALLA, f'Pmax {v["pmax_w"]} no es la potencia del producto ({d.get("nominal")})')
        coherencia_modulo(eq, v)
        return
    nominal = d.get('nominal')
    if tipo == 'inversor' and isinstance(v.get('pac_kw'), (int, float)) and isinstance(nominal, (int, float)):
        def cerca(x):
            return isinstance(x, (int, float)) and abs(x - nominal) <= 0.01 * nominal
        if cerca(v['pac_kw']):
            pass
        elif cerca(v.get('pac_max_kw')):
            # El nombre da la potencia máxima (SUN2000-215KTL: 200 kW nominales, 215 kVA máximos): vale, y el
            # motor diseña con la nominal.
            eq.nota('nominal', OK, f'{nominal} es la potencia máxima de la ficha; la nominal es {v["pac_kw"]} kW')
        elif any(r.campo == 'pac_kw' and r.categoria == OK and 'columna «' in r.detalle for r in eq.resultados):
            # Pac ya está comprobada bajo la columna del modelo: el nombre la da por otra condición (un Studer
            # XTM 2600 da 2600 VA por 30 minutos y 2000 VA continuos). Se avisa, no falla.
            eq.nota('nominal', AVISO, f'la potencia del nombre ({nominal}) no es la nominal ({v["pac_kw"]} kW) ni la '
                                      f'máxima: la nota del equipo debe decir a qué corresponde')
        else:
            eq.nota('nominal', FALLA, f'Pac {v["pac_kw"]} kW no es la potencia del producto ({nominal} kW) ni su '
                                      f'máxima ({v.get("pac_max_kw")} kW)')
    if 'por_tension' in reglas:
        variantes = d.get('variantes_ac') or []
        if not variantes and not reglas.get('variantes_opcionales'):
            eq.nota('variantes_ac', FALLA, f'el {tipo} necesita al menos una variante con vac_v e iac_max_a')
        for i, var in enumerate(variantes, start=1):
            for nombre in ('vac_v', 'iac_max_a'):
                if nombre not in var:
                    eq.nota(f'variante {i}', FALLA, f'falta {nombre}')
            for nombre, entrada in var.items():
                if nombre not in reglas['por_tension']:
                    eq.nota(f'variante {i}', FALLA, f'{nombre} no va por tensión')
                    continue
                verificar_campo(eq, fichas, nombre, entrada, f'{nombre} (variante {i})')
        if tipo == 'inversor' and 'eficiencia_pct' not in campos and \
                not all('eficiencia_pct' in var for var in variantes):
            eq.nota('eficiencia_pct', FALLA, 'falta la eficiencia (en campos o en cada variante)')
    if tipo == 'inversor':
        coherencia_inversor(eq, v)
    else:
        coherencia_libre(eq, v)


RAIZ_CATALOGO = 'catalogo.yaml'   # la configuración del catálogo, no un equipo
SELLO = 'sello.json'


def cargar(carpeta: Path) -> list[Equipo]:
    equipos = []
    for ruta in sorted(carpeta.rglob('*.yaml')):
        if ruta.parent == carpeta and ruta.name == RAIZ_CATALOGO:
            continue
        with open(ruta, encoding='utf-8') as f:
            equipos.append(Equipo(ruta, yaml.safe_load(f) or {}))
    return equipos


def marcar_repetidos(equipos: list[Equipo], carpeta: Path) -> int:
    """Un código (o, en un equipo sin código, su nombre de archivo) en dos YAML: el motor no sabría cuál usar y se
    detiene. Marca FALLA en «repetido» en cada uno, aunque esté marcado «no-usar», y devuelve cuántos YAML marcó."""
    por_clave: dict[str, list[Equipo]] = {}
    for eq in equipos:
        por_clave.setdefault(str(eq.datos.get('codigo') or eq.archivo.stem), []).append(eq)
    marcados = 0
    for clave, grupo in por_clave.items():
        if len(grupo) < 2:
            continue
        for eq in grupo:
            otros = ', '.join(o.archivo.relative_to(carpeta).as_posix() for o in grupo if o is not eq)
            eq.nota('repetido', FALLA, f'«{clave}» está también en {otros}: deja un solo YAML, en la carpeta de su tipo')
            marcados += 1
    return marcados


# ------------------------------------------------------------------ informe

SIMBOLO = {OK: '✓', FALLA: '✗', AVISO: '!', OJO: 'ojo', SIN_DATO: '—'}


def estado_de(eq: Equipo) -> str:
    """El resultado que va al sello: el que la skill lee para decidir si usa el equipo."""
    if eq.datos.get('estado') == 'no-usar':
        return 'no-usar'
    if eq.cuenta(FALLA):
        return 'con fallas'
    if eq.cuenta(OJO):
        return 'usar tras revisar a ojo'
    return 'usar'


def sello(equipos: list[Equipo], carpeta: Path) -> dict:
    return {
        'verificado': datetime.date.today().isoformat(),
        'por': 'verificar_catalogo.py',
        'equipos': {
            eq.archivo.relative_to(carpeta).as_posix(): {
                'codigo': eq.datos.get('codigo'),
                'sha256': hashlib.sha256(eq.archivo.read_bytes()).hexdigest(),
                'estado': estado_de(eq),
                # Lo leído de una imagen (`metodo: imagen`) y lo demás que queda a ojo: una columna que el verificador
                # no ubica (`metodo: ojo`) o la identidad de una ficha que es imagen.
                'de_imagen': sorted({r.campo for r in eq.resultados if r.categoria == OJO and 'de una imagen' in r.detalle}),
                'a_ojo': sorted({r.campo for r in eq.resultados if r.categoria == OJO and 'de una imagen' not in r.detalle}),
            }
            for eq in equipos
        },
    }


def informe(equipos: list[Equipo], carpeta: Path) -> str:
    hoy = datetime.date.today().isoformat()
    lineas = [
        '# Verificación del catálogo de equipos',
        '',
        f'Generado por `verificar_catalogo.py` el {hoy}. No editar a mano: se rehace en cada verificación.',
        '',
        '## Resumen',
        '',
        '| Equipo | Estado | Cifras comprobadas | En su columna | De imagen | Sin dato | Fallas |',
        '|---|---|---|---|---|---|---|',
    ]
    for eq in equipos:
        d = eq.datos
        estado = estado_de(eq).replace('no-usar', 'no usar')
        if estado == 'no usar' and not eq.identidad_ok:
            estado += ' (ficha equivocada)'
        de_campos = [r for r in eq.resultados if r.campo not in ('indice', 'referencia', 'nominal', 'ficha', 'modelo_en_ficha', 'coherencia', 'estado')]
        comprobadas = sum(1 for r in de_campos if r.categoria == OK)
        columnas = sum(1 for r in de_campos if r.categoria == OK and ('columna «' in r.detalle or 'celda compartida' in r.detalle))
        fallas_inesperadas = eq.cuenta(FALLA) if d.get('estado') != 'no-usar' else \
            sum(r.campo == 'repetido' and r.categoria == FALLA for r in eq.resultados)
        lineas.append(f'| {eq.nombre} | {estado} | {comprobadas} | {columnas} | {eq.cuenta(OJO)} | '
                      f'{eq.cuenta(SIN_DATO)} | {fallas_inesperadas} |')
    lineas += ['', 'Símbolos: ✓ comprobado en el texto de la ficha · ✗ falla · ! aviso · ojo leído de una imagen, '
               'revisar a ojo · — la ficha no lo trae.', '']
    for eq in equipos:
        d = eq.datos
        lineas += [f'## {eq.nombre}', '']
        lineas.append(f'- Ficha: `{d.get("ficha")}`' + (f', columna {d["columna"].get("nombre")}' if d.get('columna') else ''))
        if d.get('nota'):
            lineas.append(f'- Nota: {d["nota"].strip()}')
        lineas.append('')
        for r in eq.resultados:
            lineas.append(f'- {SIMBOLO[r.categoria]} **{r.campo}**: {r.detalle}')
        lineas.append('')
    return '\n'.join(lineas)


def main() -> int:
    sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--catalogo', type=Path, required=True)
    ap.add_argument('--fichas', type=Path, help='por defecto, la de catalogo.yaml')
    ap.add_argument('--transcripciones', type=Path,
                    help='las de las páginas que son imagen; por defecto, «transcripciones» junto al índice de '
                         'catalogo.yaml. Con ellas se comprueba la identidad de una ficha que es solo imagen')
    ap.add_argument('--informe', type=Path, help='ruta del informe en Markdown')
    ap.add_argument('--sello', action='store_true', help='escribe sello.json en el catálogo')
    ap.add_argument('--solo', help='verifica solo los YAML de esta subcarpeta del catálogo («06-estructura»), para '
                                   'revisar mientras se arma; no va con --sello ni --informe, que cubren todo')
    args = ap.parse_args()
    if args.solo and (args.sello or args.informe):
        print('--solo no va con --sello ni con --informe: el sello y el informe cubren todo el catálogo',
              file=sys.stderr)
        return 2

    raiz = args.catalogo / RAIZ_CATALOGO
    conf = (yaml.safe_load(raiz.read_text(encoding='utf-8')) or {}) if raiz.exists() else {}
    if args.fichas is None:
        if not conf.get('fichas'):
            print(f'Falta --fichas, o «fichas:» en {raiz}', file=sys.stderr)
            return 2
        args.fichas = (args.catalogo / conf['fichas']).resolve()
    if args.transcripciones is None and conf.get('indice'):
        args.transcripciones = (args.catalogo / conf['indice']).resolve().parent / 'transcripciones'

    indice = leer_indice(args.fichas / 'INDICE.csv')
    if indice is None:
        print('Sin INDICE.csv en la carpeta de las fichas: el código de cada equipo no se compara con una lista.\n')
    transcripciones = leer_transcripciones(args.transcripciones) if args.transcripciones else {}
    fichas = Fichas(args.fichas, transcripciones)
    todos = cargar(args.catalogo)
    equipos = todos
    if args.solo:
        prefijo = args.solo.strip('/\\').replace('\\', '/') + '/'
        equipos = [eq for eq in equipos if eq.archivo.relative_to(args.catalogo).as_posix().startswith(prefijo)]
        if not equipos:
            print(f'No hay YAML en {args.solo}', file=sys.stderr)
            return 2
    for eq in equipos:
        verificar_equipo(eq, fichas, indice)
    marcar_repetidos(todos, args.catalogo)   # con --solo también: el otro YAML puede estar en otra carpeta

    inesperadas = 0
    for eq in equipos:
        fallas = [r for r in eq.resultados if r.categoria == FALLA]
        anotado = eq.datos.get('estado') == 'no-usar'
        marca = 'NO USAR' if anotado else ('FALLA' if fallas else ('A OJO' if eq.cuenta(OJO) else 'OK'))
        print(f'{marca:8} {eq.nombre}  ({eq.cuenta(OK)} ✓, {eq.cuenta(OJO)} ojo, {eq.cuenta(SIN_DATO)} sin dato)')
        for r in fallas:
            print(f'         ✗ {r.campo}: {r.detalle}')
        # Un código repetido cuenta aunque el equipo esté anotado «no-usar»: el catálogo queda ambiguo.
        inesperadas += len(fallas) if not anotado else sum(r.campo == 'repetido' for r in fallas)
        for r in eq.resultados:
            if r.categoria == AVISO:
                print(f'         ! {r.campo}: {r.detalle}')

    if args.informe:
        args.informe.write_text(informe(equipos, args.catalogo), encoding='utf-8', newline='\n')
        print(f'\nInforme: {args.informe}')
    if args.sello:
        destino = args.catalogo / SELLO
        destino.write_text(json.dumps(sello(equipos, args.catalogo), ensure_ascii=False, indent=2) + '\n',
                           encoding='utf-8', newline='\n')
        print(f'Sello: {destino}')
    print(f'\n{len(equipos)} equipos · {inesperadas} fallas sin anotar')
    return 1 if inesperadas else 0


if __name__ == '__main__':
    sys.exit(main())

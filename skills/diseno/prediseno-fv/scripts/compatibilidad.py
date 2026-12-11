"""¿Este módulo sirve con este inversor? La compatibilidad desde el catálogo verificado, con la página de cada cifra
(desde la 1.3.0).

Uso:
    python compatibilidad.py --catalogo <carpeta> --modulo <código> --inversor <código> --tmin 5
                             [--tmax-celda 70] [--vac 220] [--vivienda] [--tension-max 1000]
                             [--dc-ac 1.15 1.35] [--evidencia <carpeta>] [--json]
    python compatibilidad.py --diseno <diseno.yaml> [--evidencia <carpeta>]

Con --diseno toma del proyecto el catálogo, los dos equipos (modulo.catalogo e inversor.catalogo), las temperaturas,
la tensión máxima, el uso del edificio y la tensión AC; lo que se dé en la línea de órdenes manda.

Toma los dos equipos como el motor (aplicar_catalogo de generar.py): se detiene si alguno está «no-usar», no pasó la
verificación o no está, y avisa si no tiene sello. Calcula con las mismas fórmulas de configurar_electrico:

1. Tensión: Voc a la temperatura mínima, Voc × [1 + βVoc × (Tmín − 25 °C)]. El string no pasa de la menor entre la
   tensión máxima del inversor, la del módulo, la del sistema (--tension-max) y la de 690.7 (600 V en vivienda uni o
   bifamiliar, 1000 V en los demás edificios). Vmp en frío no pasa del máximo de la ventana MPPT.
2. Ventana MPPT: Vmp en caliente (celda a --tmax-celda) × módulos ≥ el mínimo de la ventana. Sin la caída de tensión
   del cable, que el diseño resta: deja margen.
3. Corriente: Isc de diseño × 1,25 (690.8(A)(1)) ≤ la Isc máxima por MPPT; de ahí, cuántos strings en paralelo caben
   por MPPT, sin pasar de sus entradas. La Imp por MPPT sobre la corriente máxima de operación es un aviso: el
   inversor recorta.
4. Potencia: las combinaciones de módulos por string y strings que dan una relación DC/AC entre --dc-ac (1,15 a 1,35
   por defecto, como la plantilla) sin pasar de la potencia FV recomendada.

Con --evidencia guarda la página de la ficha de cada cifra que decide, encuadrada (evidencia.py).

Es una comprobación de prediseño: no reemplaza el diseño de la Skill, que además cuenta la caída de tensión, el
espacio, las sombras y las protecciones, ni la revisión de un profesional.

Sale con 0 si sirven, 1 si no sirven, 3 si sirven con avisos y 2 si falta un dato o un archivo.
"""

from __future__ import annotations

import argparse
import io
import json
import math
import sys
from contextlib import redirect_stdout
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))

SIRVEN, NO_SIRVEN, CON_AVISOS, FALTA = 'SIRVEN', 'NO SIRVEN', 'SIRVEN, CON AVISOS', 'FALTAN DATOS'
CODIGO_SALIDA = {SIRVEN: 0, NO_SIRVEN: 1, FALTA: 2, CON_AVISOS: 3}
NECESARIOS = {'modulo': ('pmax_w', 'voc_v', 'isc_a', 'vmp_v', 'imp_a', 'coef_voc_pct_c'),
              'inversor': ('pac_kw', 'vdc_max_v', 'mppt_min_v', 'mppt_max_v', 'num_mppt', 'entradas_por_mppt',
                           'isc_max_mppt_a')}
# Las cifras que deciden, de cada equipo, para --evidencia
DECIDEN = {'modulo': ('voc_v', 'coef_voc_pct_c', 'vmp_v', 'coef_vmp_pct_c', 'coef_pmax_pct_c', 'coef_isc_pct_c',
                      'isc_a', 'isc_bnpi_a', 'bifacialidad', 'imp_a', 'pmax_w', 'tension_max_sistema_v'),
           'inversor': ('vdc_max_v', 'mppt_min_v', 'mppt_max_v', 'isc_max_mppt_a', 'imax_mppt_a', 'num_mppt',
                        'entradas_por_mppt', 'pac_kw', 'pdc_max_recomendada_kwp')}


def cargar_motor():
    """generar.py, sin que su importación escriba nada."""
    with redirect_stdout(io.StringIO()):
        import generar
    return generar


def equipos_del_catalogo(g, carpeta: Path, modulo: str, inversor: str, vac) -> tuple[dict, list[str]]:
    """El módulo y el inversor como los toma el motor: un cfg mínimo con los campos del catálogo y lo que tomó, con su
    página y su cita (g._CATALOGO). Devuelve (cfg, avisos del motor)."""
    cfg = {'proyecto': {'catalogo_equipos': str(carpeta.resolve())},
           # ficha puesta: así aplicar_catalogo no copia el PDF a ninguna carpeta de proyecto
           'modulo': {'catalogo': modulo, 'ficha': '-'},
           'inversor': {'catalogo': inversor, 'ficha': '-', **({'vac_v': vac} if vac is not None else {})}}
    salida = io.StringIO()
    with redirect_stdout(salida):
        g.aplicar_catalogo(cfg)
    for sec in ('modulo', 'inversor'):
        cfg[sec].pop('ficha', None)
    avisos = [linea.removeprefix('AVISO: ') for linea in salida.getvalue().splitlines() if linea.strip()]
    return cfg, avisos


def fuente(g, sec: str, campo: str) -> str:
    """«(pág. 2: «cita»)» de un campo tomado del catálogo."""
    c = (g._CATALOGO.get(sec) or {}).get('campos', {}).get(campo)
    if not c:
        return ''
    cita = ' '.join(str(c.get('cita') or '').split())
    return f' (pág. {c.get("pagina")}: «{cita}»)' if cita else f' (pág. {c.get("pagina")})'


def comprobar(g, cfg: dict, tmin: float, tmax: float, tension_max: float, dc_ac: tuple[float, float],
              factor_isc: float = 1.25) -> dict:
    """Las comprobaciones, con las fórmulas de configurar_electrico. Devuelve el resultado, las líneas del informe y
    las combinaciones que caben."""
    m, inv = cfg['modulo'], cfg['inversor']
    fmt = g.fmt
    faltan = [f'{sec}.{k}' for sec, ks in NECESARIOS.items() for k in ks if cfg[sec].get(k) is None]
    if m.get('coef_vmp_pct_c') is None and m.get('coef_pmax_pct_c') is None:
        faltan.append('modulo.coef_vmp_pct_c (o coef_pmax_pct_c)')
    if faltan:
        return {'resultado': FALTA, 'faltan': faltan, 'lineas': [], 'avisos': [], 'combinaciones': []}

    lineas, avisos, fallas, supuestos = [], [], [], []
    b_voc = float(m['coef_voc_pct_c']) / 100
    k_vmp, sup_vmp = g.coeficiente_vmp(m)
    if sup_vmp:
        supuestos.append(sup_vmp)
    b_vmp = k_vmp / 100
    voc, vmp = float(m['voc_v']), float(m['vmp_v'])
    voc_f = voc * (1 + b_voc * (tmin - 25))
    vmp_f = vmp * (1 + b_vmp * (tmin - 25))
    vmp_c = vmp * (1 + b_vmp * (tmax - 25))
    v_690_7, uso_690_7 = g.tension_max_690_7(cfg)
    limites = [(float(inv['vdc_max_v']), 'la del inversor' + fuente(g, 'inversor', 'vdc_max_v')),
               (float(tension_max), 'la del sistema'),
               (v_690_7, f'690.7 ({uso_690_7})')]
    if m.get('tension_max_sistema_v'):
        limites.append((float(m['tension_max_sistema_v']),
                        'la del módulo' + fuente(g, 'modulo', 'tension_max_sistema_v')))
    v_lim, por_que = min(limites, key=lambda x: x[0])
    if por_que == 'la del sistema' and float(inv['vdc_max_v']) > v_lim:
        # un límite más prudente que la ficha (por ejemplo, si dos fichas del inversor no coinciden): se dice cuál es
        por_que = (f'la del sistema, más baja que los {fmt(inv["vdc_max_v"], 0)} V del inversor'
                   f'{fuente(g, "inversor", "vdc_max_v")}')
    n_voc = math.floor(v_lim / voc_f)
    n_mppt_max = math.floor(float(inv['mppt_max_v']) / vmp_f)
    n_max = min(n_voc, n_mppt_max)
    n_min = math.ceil(float(inv['mppt_min_v']) / vmp_c)

    lineas += [
        '**1. Tensión en frío** (el string no puede pasar del límite)',
        f'- Voc del módulo: {fmt(voc, 2)} V{fuente(g, "modulo", "voc_v")}; coeficiente '
        f'{fmt(m["coef_voc_pct_c"], 3)} %/°C{fuente(g, "modulo", "coef_voc_pct_c")}.',
        f'- Voc a {fmt(tmin, 0)} °C = {fmt(voc, 2)} × [1 + ({fmt(m["coef_voc_pct_c"], 3)} / 100) × '
        f'({fmt(tmin, 0)} − 25)] = **{fmt(voc_f, 2)} V** por módulo.',
        f'- Límite: **{fmt(v_lim, 0)} V**, {por_que}. Caben **{n_voc}** módulos: {n_voc} × {fmt(voc_f, 2)} = '
        f'{fmt(n_voc * voc_f, 1)} V.',
        f'- Vmp a {fmt(tmin, 0)} °C = {fmt(vmp_f, 2)} V; el máximo de la ventana MPPT es '
        f'{fmt(inv["mppt_max_v"], 0)} V{fuente(g, "inversor", "mppt_max_v")}: hasta {n_mppt_max} módulos.',
        '',
        '**2. Ventana MPPT en caliente** (el string debe llegar al mínimo)',
        f'- Vmp del módulo: {fmt(vmp, 2)} V{fuente(g, "modulo", "vmp_v")}; coeficiente de Vmp {fmt(k_vmp, 3)} %/°C'
        + (fuente(g, 'modulo', 'coef_vmp_pct_c') if m.get('coef_vmp_pct_c') is not None else f' ({sup_vmp})') + '.',
        f'- Vmp con la celda a {fmt(tmax, 0)} °C = **{fmt(vmp_c, 2)} V**. El mínimo de la ventana es '
        f'{fmt(inv["mppt_min_v"], 0)} V{fuente(g, "inversor", "mppt_min_v")}: hacen falta al menos **{n_min}** '
        f'módulos ({n_min} × {fmt(vmp_c, 2)} = {fmt(n_min * vmp_c, 1)} V), sin contar la caída del cable.',
        '',
    ]
    if n_max < n_min:
        fallas.append(f'Ningún número de módulos por string cumple a la vez el límite de tensión (hasta {n_max}) y la '
                      f'ventana MPPT (desde {n_min}).')
        lineas.append(f'**Módulos por string: ninguno.** Hasta {n_max} por tensión y desde {n_min} por la ventana MPPT.')
    else:
        lineas.append(f'**Módulos por string: de {n_min} a {n_max}.**')
        if n_max - n_min < 2:
            avisos.append(f'El rango es estrecho (de {n_min} a {n_max} módulos): con la caída del cable, el string más '
                          f'corto puede quedar fuera de la ventana MPPT en los días calurosos.')
    lineas.append('')

    isc_d, origen_isc, sup_isc = g.isc_diseno(m)
    if sup_isc:
        supuestos.append(sup_isc)
    isc_max = float(inv['isc_max_mppt_a'])
    k_isc = math.floor(isc_max / (isc_d * factor_isc) + 1e-9)
    entradas = int(inv['entradas_por_mppt'])
    k_max = min(entradas, k_isc)
    n_mppt = int(inv['num_mppt'])
    campo_isc = 'isc_bnpi_a' if origen_isc == 'Isc BNPI de la ficha' else 'isc_a'
    # con la BNPI estimada, también la bifacialidad sale de la ficha: su página va con la de la Isc
    fuente_isc = fuente(g, 'modulo', campo_isc)
    if campo_isc == 'isc_a' and m.get('bifacialidad') is not None:
        fuente_isc += fuente(g, 'modulo', 'bifacialidad')
    lineas += [
        '**3. Corriente por MPPT**',
        f'- Isc de diseño del módulo: {fmt(isc_d, 2)} A ({origen_isc}){fuente_isc}; con el '
        f'{fmt(100 * factor_isc, 0)} % (690.8(A)(1)): {fmt(isc_d * factor_isc, 2)} A por string.',
        f'- Isc máxima por MPPT del inversor: {fmt(isc_max, 1)} A{fuente(g, "inversor", "isc_max_mppt_a")}: '
        f'cabe{"n" if k_isc != 1 else ""} {k_isc} string{"s" if k_isc != 1 else ""} en paralelo; '
        f'el MPPT tiene {entradas} '
        f'entrada{"s" if entradas != 1 else ""}{fuente(g, "inversor", "entradas_por_mppt")}.',
    ]
    if k_isc < 1:
        fallas.append(f'Un solo string pasa de la Isc máxima por MPPT: {fmt(isc_d * factor_isc, 2)} A > '
                      f'{fmt(isc_max, 1)} A.')
        lineas.append('- **Ni un string cabe en un MPPT.**')
    else:
        lineas.append(f'- **{k_max} string{"s" if k_max != 1 else ""} por MPPT**, {n_mppt} MPPT'
                      f'{fuente(g, "inversor", "num_mppt")}: hasta **{n_mppt * k_max} strings** por inversor.')
        if inv.get('imax_mppt_a') is not None:
            imp = k_max * float(m['imp_a'])
            if imp > float(inv['imax_mppt_a']) + 1e-9:
                avisos.append(f'Con {k_max} strings por MPPT, la corriente de operación ({k_max} × '
                              f'{fmt(m["imp_a"], 2)} A = {fmt(imp, 1)} A) pasa de la máxima del MPPT '
                              f'({fmt(inv["imax_mppt_a"], 1)} A{fuente(g, "inversor", "imax_mppt_a")}): el inversor '
                              f'recorta esa corriente. Con {k_max - 1 if k_max > 1 else 1} por MPPT no recorta'
                              + ('.' if k_max > 1 and (k_max - 1) * float(m['imp_a']) <= float(inv['imax_mppt_a'])
                                 else ' tampoco: este módulo tiene más corriente de la que el MPPT aprovecha.'))
        if k_max >= 3:
            fus = g.fusible_string(isc_d, m.get('fusible_max_serie_a'))
            avisos.append(f'Con {k_max} strings en paralelo por MPPT, cada string necesita fusible (690.9): '
                          + (f'{fus} A' if fus else 'ninguno normalizado cabe bajo el fusible máximo del módulo')
                          + (' (si el inversor no los trae, van en una caja aparte)'
                             if not inv.get('fusibles_string') else ' (el inversor los trae, según su ficha)') + '.')
    lineas.append('')

    combinaciones = []
    pac = float(inv['pac_kw'])
    pdc_rec = inv.get('pdc_max_recomendada_kwp')
    lineas.append('**4. Potencia: combinaciones con una relación DC/AC de '
                  f'{fmt(dc_ac[0], 2)} a {fmt(dc_ac[1], 2)}**')
    lineas.append(f'- Inversor de {fmt(pac, 1)} kW AC{fuente(g, "inversor", "pac_kw")}'
                  + (f'; potencia FV recomendada hasta {fmt(pdc_rec, 1)} kWp'
                     f'{fuente(g, "inversor", "pdc_max_recomendada_kwp")}' if pdc_rec else '')
                  + f'. Módulo de {fmt(m["pmax_w"], 0)} W{fuente(g, "modulo", "pmax_w")}.')
    if not fallas:
        cap = n_mppt * k_max
        for n_s in range(n_max, n_min - 1, -1):
            p_str = n_s * float(m['pmax_w']) / 1000
            for n_str in range(1, cap + 1):
                kwp = n_str * p_str
                r = kwp / pac
                if dc_ac[0] - 1e-9 <= r <= dc_ac[1] + 1e-9 and (not pdc_rec or kwp <= float(pdc_rec) + 1e-9):
                    combinaciones.append({'modulos_por_string': n_s, 'strings': n_str, 'modulos': n_s * n_str,
                                          'kwp': round(kwp, 3), 'dc_ac': round(r, 3)})
        if combinaciones:
            lineas += ['', '| Módulos por string | Strings | Módulos | kWp | DC/AC |', '|---|---|---|---|---|']
            # Las más cercanas al centro del rango, una por longitud de string
            centro = sum(dc_ac) / 2
            mejores = {}
            for c in combinaciones:
                k = c['modulos_por_string']
                if k not in mejores or abs(c['dc_ac'] - centro) < abs(mejores[k]['dc_ac'] - centro):
                    mejores[k] = c
            for c in sorted(mejores.values(), key=lambda c: -c['modulos_por_string'])[:6]:
                lineas.append(f'| {c["modulos_por_string"]} | {c["strings"]} | {c["modulos"]} | {fmt(c["kwp"], 2)} | '
                              f'{fmt(c["dc_ac"], 2)} |')
            lineas.append(f'\n{len(combinaciones)} combinaciones caben en total; la tabla muestra, para cada largo de '
                          f'string, la más cercana a {fmt(centro, 2)}.')
        else:
            avisos.append(f'Ninguna combinación da una relación DC/AC de {fmt(dc_ac[0], 2)} a {fmt(dc_ac[1], 2)} con '
                          f'este inversor: el módulo es muy grande o muy pequeño para él, o los strings no alcanzan.')
    lineas.append('')
    resultado = NO_SIRVEN if fallas else (CON_AVISOS if avisos else SIRVEN)
    return {'resultado': resultado, 'faltan': [], 'fallas': fallas, 'avisos': avisos, 'supuestos': supuestos,
            'lineas': lineas, 'combinaciones': combinaciones,
            'calculo': {'voc_frio_v': voc_f, 'vmp_frio_v': vmp_f, 'vmp_calor_v': vmp_c, 'v_lim_v': v_lim,
                        'modulos_por_string_min': n_min, 'modulos_por_string_max': n_max,
                        'strings_por_mppt': max(k_max, 0), 'strings_por_inversor': max(n_mppt * k_max, 0),
                        'isc_diseno_a': isc_d}}


def evidencias(g, carpeta: Path, salida: Path) -> list[str]:
    """La página de cada cifra que decide, encuadrada."""
    import evidencia as ev
    conf = yaml.safe_load((carpeta / g.RAIZ_CATALOGO).read_text(encoding='utf-8')) if \
        (carpeta / g.RAIZ_CATALOGO).exists() else {}
    if not (conf or {}).get('fichas'):
        return []
    fichas = (carpeta / str(conf['fichas'])).resolve()
    todos = ev.equipos(carpeta)
    archivos, abiertas = [], {}
    try:
        for sec, campos in DECIDEN.items():
            c = g._CATALOGO.get(sec)
            if not c:
                continue
            _, datos = todos[c['codigo']][0]
            for campo in campos:
                if campo not in c['campos']:
                    continue
                usado = c['campos'][campo]
                entrada = (datos.get('campos') or {}).get(campo)
                if not isinstance(entrada, dict):   # de la variante AC elegida
                    entrada = next((v[campo] for v in datos.get('variantes_ac') or []
                                    if isinstance(v.get(campo), dict) and v[campo].get('cita') == usado.get('cita')),
                                   None)
                if entrada:
                    r = ev.evidencia_de_campo(fichas, c['codigo'], datos, campo, campo, entrada, salida,
                                              abiertas=abiertas)
                    archivos += r['archivos']
    finally:
        for f in abiertas.values():
            f.cerrar()
    return archivos


def main() -> int:
    sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description='¿Este módulo sirve con este inversor? Desde el catálogo verificado.')
    ap.add_argument('--catalogo', type=Path)
    ap.add_argument('--modulo', help='código del módulo en el catálogo')
    ap.add_argument('--inversor', help='código del inversor en el catálogo')
    ap.add_argument('--diseno', type=Path, help='diseno.yaml de un proyecto: toma de ahí lo que no se dé')
    ap.add_argument('--tmin', type=float, help='temperatura mínima ambiente del sitio (°C)')
    ap.add_argument('--tmax-celda', type=float, help='temperatura máxima de la celda (°C; 70 por defecto)')
    ap.add_argument('--vac', type=float, help='tensión AC de la red, si el inversor trae varias')
    ap.add_argument('--vivienda', action='store_true', help='vivienda uni o bifamiliar: 600 V por 690.7')
    ap.add_argument('--tension-max', type=float, help='tensión máxima del sistema (V; 1000 por defecto)')
    ap.add_argument('--dc-ac', type=float, nargs=2, metavar=('MIN', 'MAX'), help='relación DC/AC (1.15 1.35)')
    ap.add_argument('--evidencia', type=Path, help='carpeta donde guardar la página de cada cifra, encuadrada')
    ap.add_argument('--json', action='store_true')
    args = ap.parse_args()

    criterios, edificio, catalogo, modulo, inversor, vac = {}, {}, args.catalogo, args.modulo, args.inversor, args.vac
    if args.diseno:
        d = yaml.safe_load(args.diseno.read_text(encoding='utf-8')) or {}
        criterios, edificio = d.get('criterios') or {}, d.get('edificio') or {}
        if not catalogo and (d.get('proyecto') or {}).get('catalogo_equipos'):
            catalogo = Path(str(d['proyecto']['catalogo_equipos']))
            if not catalogo.is_absolute():
                catalogo = args.diseno.parent / catalogo
        modulo = modulo or (d.get('modulo') or {}).get('catalogo')
        inversor = inversor or (d.get('inversor') or {}).get('catalogo')
        vac = vac if vac is not None else (d.get('inversor') or {}).get('vac_v')
    falta = [n for n, v in (('--catalogo', catalogo), ('--modulo', modulo), ('--inversor', inversor)) if not v]
    tmin = args.tmin if args.tmin is not None else criterios.get('temp_min_ambiente_c')
    if tmin is None:
        falta.append('--tmin (la temperatura mínima ambiente del sitio, en °C)')
    if falta:
        print('ERROR: falta ' + ', '.join(falta), file=sys.stderr)
        return 2
    tmax = args.tmax_celda if args.tmax_celda is not None else float(criterios.get('temp_max_celda_c', 70))
    tension_max = args.tension_max if args.tension_max is not None else float(criterios.get('tension_max_sistema_v', 1000))
    dc_ac = tuple(args.dc_ac) if args.dc_ac else (float(criterios.get('relacion_dc_ac_min', 1.15)),
                                                    float(criterios.get('relacion_dc_ac_max', 1.35)))
    factor_isc = float(criterios.get('factor_isc', 1.25))

    g = cargar_motor()
    try:
        cfg, avisos_motor = equipos_del_catalogo(g, Path(catalogo), str(modulo), str(inversor), vac)
    except SystemExit as e:
        print(str(e.code), file=sys.stderr)
        return 2
    cfg['edificio'] = {'uso': 'vivienda unifamiliar'} if args.vivienda else dict(edificio)
    r = comprobar(g, cfg, float(tmin), tmax, tension_max, dc_ac, factor_isc)
    r['avisos_catalogo'] = avisos_motor
    if args.evidencia and r['resultado'] != FALTA:
        r['evidencia'] = evidencias(g, Path(catalogo), args.evidencia)

    m, inv = cfg['modulo'], cfg['inversor']
    if args.json:
        print(json.dumps({'modulo': {'codigo': modulo, 'nombre': m.get('nombre')},
                          'inversor': {'codigo': inversor, 'nombre': inv.get('nombre'), 'vac_v': inv.get('vac_v')},
                          'tmin_c': tmin, 'tmax_celda_c': tmax, **{k: v for k, v in r.items() if k != 'lineas'}},
                         ensure_ascii=False, indent=2))
        return CODIGO_SALIDA[r['resultado']]

    print(f'# ¿{m.get("nombre")} sirve con {inv.get("nombre")}?\n')
    print(f'**{r["resultado"]}.** Módulo {modulo}, inversor {inversor}'
          + (f' a {g.fmt(inv["vac_v"], 0)} V AC' if inv.get('vac_v') else '')
          + f'; temperatura mínima {g.fmt(tmin, 0)} °C, celda a {g.fmt(tmax, 0)} °C.\n')
    if r['faltan']:
        print('Faltan en el catálogo: ' + ', '.join(r['faltan']) + '. Sin ellos no se puede decidir.')
    for linea in r['lineas']:
        print(linea)
    for titulo, lista in (('No sirven porque', r.get('fallas')), ('Avisos', r.get('avisos')),
                          ('Supuestos', r.get('supuestos')), ('Del catálogo', avisos_motor)):
        if lista:
            print(f'**{titulo}:**')
            for x in lista:
                print(f'- {x}')
            print()
    print('Cada cifra sale del catálogo verificado, con su página. No cuenta la caída de tensión del cable, el espacio '
          'en la cubierta ni las sombras: eso lo calcula el diseño. Es un prediseño: lo revisa un profesional.')
    for a in r.get('evidencia') or []:
        print(f'Evidencia: {a}')
    return CODIGO_SALIDA[r['resultado']]


if __name__ == '__main__':
    sys.exit(main())

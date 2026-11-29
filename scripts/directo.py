"""Descarga los avances de participación y el escrutinio provisional del Ministerio del Interior
(API pública de resultados.29neleccionesgenerales.com) y los guarda compactados para la web:
  directo.json       España, comunidades y provincias
  directo_muni.json  municipios (avances y, desde las 20:00, resultados)
"""
import json, os, sys, time, datetime, urllib.request
from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = 'https://resultados.29neleccionesgenerales.com/backend-difu/scope/data/getScopeData/'
ES = '00000000000000000000000b'
CAT = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'interior_cat.json'), encoding='utf8'))
A26 = {'1':'PSOE','3':'SALF','4':'AA','6':'VOX','7':'PP','67':'PP','12':'PODEMOS','13':'FA','30':'FA','28':'CC','42':'JUNTS','43':'ERC','109':'BNG','133':'BILDU','70':'PNV','77':'COMPROMIS'}
A23 = {'2':'PSOE','5':'PP','74':'PP','6':'VOX','10':'FA','12':'AA','31':'CC','50':'ERC','57':'JUNTS','65':'BNG','71':'BILDU','75':'PNV'}
PROV = {'15':'0000000000000000000005fa','03':'00000000000000000000014a','02':'0000000000000000000000e6','04':'0000000000000000000001ae','01':'000000000000000000000082','33':'000000000000000000000d02','05':'000000000000000000000212','06':'000000000000000000000276','08':'00000000000000000000033e','48':'0000000000000000000012de','09':'0000000000000000000003a2','10':'000000000000000000000406','11':'00000000000000000000046a','39':'000000000000000000000f5a','12':'0000000000000000000004ce','51':'00000000000000000000140a','13':'000000000000000000000532','14':'000000000000000000000596','16':'00000000000000000000065e','20':'0000000000000000000007ee','17':'0000000000000000000006c2','18':'000000000000000000000726','19':'00000000000000000000078a','21':'000000000000000000000852','22':'0000000000000000000008b6','07':'0000000000000000000002da','23':'00000000000000000000091a','26':'000000000000000000000a46','35':'000000000000000000000dca','24':'00000000000000000000097e','25':'0000000000000000000009e2','27':'000000000000000000000aaa','28':'000000000000000000000b0e','29':'000000000000000000000b72','52':'00000000000000000000146e','30':'000000000000000000000bd6','31':'000000000000000000000c3a','32':'000000000000000000000c9e','34':'000000000000000000000d66','36':'000000000000000000000e2e','37':'000000000000000000000e92','38':'000000000000000000000ef6','40':'000000000000000000000fbe','41':'000000000000000000001022','42':'000000000000000000001086','43':'0000000000000000000010ea','44':'00000000000000000000114e','45':'0000000000000000000011b2','46':'000000000000000000001216','47':'00000000000000000000127a','49':'000000000000000000001342','50':'0000000000000000000013a6'}

def get(path):
    for i in range(3):
        try:
            req = urllib.request.Request(API + path, headers={'User-Agent': 'Mozilla/5.0 (proyeccion-29n; GitHub Actions)', 'Accept': 'application/json'})
            return json.loads(urllib.request.urlopen(req, timeout=60).read())
        except Exception as e:
            err = e; time.sleep(3)
    raise err

def key(cod, conv):
    c = CAT.get(conv, {}).get(str(cod))
    return (A26 if conv == '11-26' else A23).get(c[1], 'OTROS') if c else 'OTROS'
def top(parts, conv):
    best = max(parts or [], key=lambda p: (p.get('votos') or {}).get('pro', 0), default=None)
    if not best or not (best.get('votos') or {}).get('pro'): return None
    c = CAT.get(conv, {}).get(str(best['codigo']), [str(best['codigo']), '', '#9aa1ad'])
    return {'sig': c[0], 'col': c[2], 'k': key(best['codigo'], conv)}

def unit(o):
    u = {'code': o.get('codigo'), 'name': o.get('nombre'), 'censo': o.get('censoNoche') or o.get('censoINE'), 'mesas': o.get('numMesas')}
    e = o.get('escrutinio'); ant = (o.get('escrutinioAnt') or [None])[0]
    if e and (e.get('mesasEscrutadas') or {}).get('pro'):
        v = {}; s = {}
        for p in e.get('partidos') or []:
            k = key(p['codigo'], '11-26'); v[k] = v.get(k, 0) + (p.get('votos') or {}).get('pro', 0)
            s[k] = s.get(k, 0) + (p.get('cargos') or {}).get('pro', 0)
        v['BLANCO'] = (e.get('votosBlancos') or {}).get('pro', 0)
        u.update(v26=v, val=(e.get('votosValidos') or {}).get('pro', 0), esc=(e.get('porcMesasEscrutadas') or {}).get('pro', 0),
                 part=(e.get('participacion') or {}).get('pro', 0), seats={k: n for k, n in s.items() if n}, top26=top(e.get('partidos'), '11-26'))
    if ant:
        v = {}; s = {}
        for p in ant.get('partidos') or []:
            k = key(p['codigo'], '07-23'); v[k] = v.get(k, 0) + (p.get('votos') or {}).get('pro', 0)
            s[k] = s.get(k, 0) + (p.get('cargos') or {}).get('pro', 0)
        v['BLANCO'] = (ant.get('votosBlancos') or {}).get('pro', 0)
        u.update(v23=v, val23=(ant.get('votosValidos') or {}).get('pro', 0), part23=(ant.get('participacion') or {}).get('pro'),
                 seats23={k: n for k, n in s.items() if n}, top23=top(ant.get('partidos'), '07-23'))
    av = (o.get('avances') or {}).get('avances')
    if av:
        u['av'] = [{'h': a.get('hora'), 'p': (a.get('participacion') or {}).get('pro', 0), 'p23': ((a.get('avancesAnt') or [{}])[0].get('participacion') or {}).get('pro')} for a in av]
    return {k: v for k, v in u.items() if v is not None}

def merge(a, b):
    out = dict(a)
    for k, v in b.items():
        if k == 'av' and not v: continue
        out[k] = v
    return out

RAW = 'https://raw.githubusercontent.com/danielvelasco1571/proyeccion-29n/datos/directo.json'
def historial(n, now):
    """Serie del escrutinio (voto y escaños de España) para las líneas de evolución de la web."""
    h = []
    f = os.path.join(ROOT, 'directo.json')
    try: h = json.load(open(f, encoding='utf8')).get('hist') or []
    except Exception:
        try: h = json.loads(urllib.request.urlopen(urllib.request.Request(RAW + '?t=%d' % time.time(), headers={'User-Agent': 'Mozilla/5.0'}), timeout=30).read()).get('hist') or []
        except Exception: h = []
    if n.get('esc') and n.get('val'):
        val = n['val']; pt = {'t': now, 'e': n['esc'], 'part': n.get('part'),
              's': {k: round(100 * v / val, 2) for k, v in n.get('v26', {}).items() if v},
              'seats': {k: v for k, v in (n.get('seats') or {}).items() if v}}
        if not h or abs(h[-1]['e'] - pt['e']) >= 0.1 or h[-1].get('seats') != pt['seats']: h.append(pt)
    return h[-400:]

def main():
    night = datetime.datetime.now(datetime.timezone.utc) >= datetime.datetime(2026, 11, 29, 19, 0, tzinfo=datetime.timezone.utc) or '--noche' in sys.argv
    res = {'nat': {}, 'ccaa': {}, 'prov': {}}
    for m in ([0, 1] if night else [0, 1]):
        a, b = get(f'{ES}/1/2/{m}/1/20'), get(f'{ES}/1/2/{m}/1/30')
        res['nat'] = merge(res['nat'], unit(a['scope']))
        for o in a.get('mapa') or []: u = unit(o); res['ccaa'][u['code']] = merge(res['ccaa'].get(u['code'], {}), u)
        for o in b.get('mapa') or []: u = unit(o); res['prov'][u['code']] = merge(res['prov'].get(u['code'], {}), u)
    muni = {}
    def one(p):
        out = {}
        for m in ([0, 1] if night else [0]):
            try: j = get(f'{PROV[p]}/1/2/{m}/1/90')
            except Exception as e: print('fallo', p, m, e); continue
            for o in j.get('mapa') or []:
                if len(str(o.get('codigo', ''))) != 5: continue
                u = unit(o); u.pop('name', None); u.pop('top23', None) if m == 0 else None
                out[u['code']] = merge(out.get(u['code'], {}), u)
        return out
    with ThreadPoolExecutor(6) as ex:
        for d in ex.map(one, PROV): muni.update(d)
    now = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')
    hist = historial(res['nat'], now)
    json.dump({'actualizado': now, 'muniAct': now, 'fuente': 'Ministerio del Interior', **res, 'hist': hist}, open(os.path.join(ROOT, 'directo.json'), 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
    json.dump({'actualizado': now, 'muni': muni}, open(os.path.join(ROOT, 'directo_muni.json'), 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
    n = res['nat']; print('ok', now, 'municipios', len(muni), 'avances', n.get('av'), 'escrutado', n.get('esc'))

if __name__ == '__main__':
    main()

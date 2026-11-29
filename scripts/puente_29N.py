"""PUENTE 29N — ejecútalo en tu ordenador (desde España) durante la jornada electoral.
Cada 2 minutos descarga de la web de resultados del Ministerio del Interior los avances de participación
y el escrutinio (España, comunidades, provincias y municipios), los compacta y los sube a la rama «datos»
del repositorio de GitHub, de donde los lee la web pública sin depender de la web del Ministerio.

Requisitos: Python 3 (solo biblioteca estándar) y un token de GitHub con permiso de escritura
en el repositorio, guardado en un archivo token_github.txt junto a este script (o en la variable
de entorno GITHUB_TOKEN). El token no se muestra ni se envía a ningún otro sitio.
"""
import os, sys, json, time, base64, datetime, urllib.request, urllib.error
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import directo  # misma lógica de descarga y compactación
REPO = 'danielvelasco1571/proyeccion-29n'; BRANCH = 'datos'; PERIODO = 120
AQUI = os.path.dirname(os.path.abspath(__file__))
def token():
    t = os.environ.get('GITHUB_TOKEN')
    f = os.path.join(AQUI, 'token_github.txt')
    if not t and os.path.exists(f): t = open(f, encoding='utf8').read().strip()
    if not t: sys.exit('Falta el token: crea token_github.txt junto a este script (ver instrucciones).')
    return t
TK = token()
def gh(method, path, body=None):
    req = urllib.request.Request('https://api.github.com/repos/' + REPO + path, method=method,
                                 data=json.dumps(body).encode() if body else None,
                                 headers={'Authorization': 'Bearer ' + TK, 'Accept': 'application/vnd.github+json', 'User-Agent': 'puente-29n'})
    with urllib.request.urlopen(req, timeout=60) as r: return json.loads(r.read() or b'{}')
SHA = {}
def subir(nombre):
    data = open(os.path.join(directo.ROOT, nombre), 'rb').read()
    if nombre not in SHA:
        try: SHA[nombre] = gh('GET', f'/contents/{nombre}?ref={BRANCH}')['sha']
        except urllib.error.HTTPError: SHA[nombre] = None
    body = {'message': f'{nombre} {datetime.datetime.now():%H:%M}', 'content': base64.b64encode(data).decode(), 'branch': BRANCH}
    if SHA[nombre]: body['sha'] = SHA[nombre]
    try: SHA[nombre] = gh('PUT', f'/contents/{nombre}', body)['content']['sha']
    except urllib.error.HTTPError as e:
        SHA.pop(nombre, None); raise
directo.ROOT = os.path.join(AQUI, '_puente'); os.makedirs(directo.ROOT, exist_ok=True)
print('Puente 29N en marcha. Deja esta ventana abierta. Ctrl+C para parar.')
while True:
    t0 = time.time()
    try:
        directo.main()
        for f in ['directo.json', 'directo_muni.json']: subir(f)
        print(f'{datetime.datetime.now():%H:%M:%S} subido')
    except Exception as e:
        print(f'{datetime.datetime.now():%H:%M:%S} error: {e}')
    time.sleep(max(15, PERIODO - (time.time() - t0)))

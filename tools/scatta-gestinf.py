# -*- coding: utf-8 -*-
"""Foto frontali dei modelli per i PDF dei preventivi Gestinf.

Per ogni modello di gestinf/modelli-gestinf.json scatta una foto su fondo
bianco per ogni essenza e per i laccati chiari, usando il visore 3D del
configuratore cosi' com'e'. Uscita: gestinf/modelli/<modello>_<variante>.jpg

Uso:  python tools/scatta-gestinf.py [modello ...]
      THREE_DIR=/percorso/three  usa una copia locale di three invece del CDN
Serve:  pip install playwright pillow  (e un Chrome/Chromium)
"""
import base64, functools, http.server, io, json, mimetypes, os, sys, threading
from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(REPO, 'gestinf', 'modelli')
THREE = os.environ.get('THREE_DIR')
VARIANTI = [('rovere', 'nessuno'), ('castagno', 'nessuno'), ('toulipier', 'nessuno'), ('pino', 'nessuno'),
            ('toulipier', 'bianco'), ('toulipier', 'avorio')]

# le porte da DXF non aggiornano window.__dbg: si aggancia uno sguardo sempre
# vivo sulle variabili di app.js, servendo il file con una riga in piu'
# (il sorgente non si tocca)
SPIA = "\n;window.__vivo = () => ({ THREE, scene, camera, model, renderer, doorPivot, modello: currentModelKey });\n"

SCEGLI = """([e, c]) => { document.querySelector(`#swatches [data-essenza="${e}"]`).click();
                         document.querySelector(`#laccati [data-colore="${c}"]`).click(); }"""

SCATTO = """() => {
  const { THREE, scene, camera, model, renderer, doorPivot } = window.__vivo();
  scene.updateMatrixWorld(true);
  const nascosti = [], largo = (o) => new THREE.Box3().expandByObject(o).getSize(new THREE.Vector3()).x;
  // le porte costruite portano con se' muro e pavimento: via anche quelli
  model.children.forEach((o) => { if (o.visible && largo(o) > 3 && o.children.length) { nascosti.push(o); } });
  nascosti.forEach((o) => { o.visible = false; });
  const box = new THREE.Box3();
  model.children.concat(doorPivot ? [doorPivot] : []).forEach((o) => { if (o.visible) box.expandByObject(o); });
  const s = box.getSize(new THREE.Vector3()), c = box.getCenter(new THREE.Vector3());
  const cam = camera.clone(), fov = cam.fov * Math.PI / 180;
  const dist = Math.max(s.y / 2 / Math.tan(fov / 2), s.x / 2 / (Math.tan(fov / 2) * cam.aspect)) * 1.12 + s.z / 2;
  cam.position.set(c.x, c.y, c.z + dist); cam.lookAt(c.x, c.y, c.z); cam.updateMatrixWorld(true);
  const bg = scene.background, nebbia = scene.fog;
  scene.background = null; scene.fog = null; renderer.setClearColor(0xffffff, 1);
  scene.children.forEach((o) => {            // restano solo la porta e le luci
    let serve = o === doorPivot || o === model || o.isLight;
    o.traverse((m) => { if (m === model || m === doorPivot || m.isLight) serve = true; });
    if (!serve && o.visible) { o.visible = false; nascosti.push(o); }
  });
  renderer.render(scene, cam);
  const url = renderer.domElement.toDataURL('image/png');
  nascosti.forEach((o) => { o.visible = true; }); scene.background = bg; scene.fog = nebbia;
  return url;
}"""

class Muto(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def ritaglia(png):
    im = Image.open(io.BytesIO(png)).convert('RGBA')
    f = Image.new('RGBA', im.size, 'white'); f.alpha_composite(im); im = f.convert('RGB')
    box = ImageChops.difference(im, Image.new('RGB', im.size, 'white')).convert('L').point(lambda v: 255 if v > 6 else 0).getbbox()
    im = im.crop(box) if box else im
    im.thumbnail((420, 760), Image.LANCZOS)
    return im

def main():
    modelli = sys.argv[1:] or sorted(set(json.load(open(os.path.join(REPO, 'gestinf', 'modelli-gestinf.json'), encoding='utf-8'))['modelli'].values()))
    os.makedirs(OUT, exist_ok=True)
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Muto, directory=REPO))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        pg = b.new_page(viewport={'width': 1400, 'height': 1000})
        pg.on('pageerror', lambda e: print('  errore pagina:', str(e)[:200]))
        if THREE:
            def locale(route):
                f = os.path.join(THREE, route.request.url.split('three@0.170.0/')[1].split('?')[0])
                route.fulfill(path=f, content_type=mimetypes.guess_type(f)[0] or 'text/javascript')
            pg.route('**/three@0.170.0/**', locale)
            pg.route('**/jspdf*/**', lambda r: r.fulfill(body='', content_type='text/javascript'))
            pg.route('**://fonts.*/**', lambda r: r.abort())
        app = open(os.path.join(REPO, 'js', 'app.js'), encoding='utf-8').read() + SPIA
        pg.route('**/js/app.js*', lambda r: r.fulfill(body=app, content_type='text/javascript'))
        pg.goto(f'http://127.0.0.1:{srv.server_port}/configuratore.html?shot=1', wait_until='domcontentloaded')
        pg.wait_for_function("() => window.__vivo && window.__vivo().model && document.getElementById('loader').classList.contains('is-hidden')", timeout=120000, polling=300)
        for mid in modelli:
            pg.evaluate("""(id) => { window.__prima = window.__vivo().model; const m = document.getElementById('modelloSelect');
                                     m.value = id; m.dispatchEvent(new Event('change')); }""", mid)
            pg.wait_for_function("""(id) => { const v = window.__vivo(); return v.modello === id && v.model
                && (v.model !== window.__prima || window.__ultimo === id)
                && document.getElementById('loader').classList.contains('is-hidden'); }""", arg=mid, timeout=120000, polling=300)
            pg.evaluate("(id) => { window.__ultimo = id; }", mid)
            if mid == modelli[0]:                    # la prima volta le texture si caricano al momento
                for ess, col in VARIANTI:
                    pg.evaluate(SCEGLI, [ess, col]); pg.wait_for_timeout(2500)
            for ess, col in VARIANTI:
                pg.evaluate(SCEGLI, [ess, col])
                pg.wait_for_timeout(500)
                im = ritaglia(base64.b64decode(pg.evaluate(SCATTO).split(',')[1]))
                nome = f"{mid}_{ess if col == 'nessuno' else col}.jpg"
                im.save(os.path.join(OUT, nome), quality=84, optimize=True)
            print(mid, im.size, flush=True)
        b.close()

if __name__ == '__main__':
    main()

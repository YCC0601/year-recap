#!/usr/bin/env python3
"""把 recap.json 做成直式影片。只需要 Python 3 和 Chrome 或 Edge。

  python3 render.py recap.json --out 輸出資料夾 --stills        每個場景截一張圖
  python3 render.py recap.json --out 輸出資料夾 --stills 1,5.5  指定秒數截圖
  python3 render.py recap.json --out 輸出資料夾 --video         輸出 mp4
  python3 render.py --pdf 簡報.html --out 輸出資料夾              把 HTML 簡報轉成 PDF
每次都會另外產生「影片預覽.html」，用 Chrome 打開可以播放，也可以按「存成 mp4」。
"""
import argparse, glob, http.server, json, os, pathlib, shutil, subprocess, sys, tempfile, threading, time

HERE = os.path.dirname(os.path.abspath(__file__))


def browser():
    c = [os.environ.get('CHROME', ''),
         '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
         os.path.expanduser('~/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'),
         '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge']
    for b in ('PROGRAMFILES', 'PROGRAMFILES(X86)', 'LOCALAPPDATA'):
        if os.environ.get(b):
            c += [os.path.join(os.environ[b], *p) for p in
                  (('Google', 'Chrome', 'Application', 'chrome.exe'), ('Microsoft', 'Edge', 'Application', 'msedge.exe'))]
    c += [shutil.which(n) or '' for n in ('google-chrome', 'chromium', 'microsoft-edge')]
    return next((p for p in c if p and os.path.exists(p)), None)


def main():
    a = argparse.ArgumentParser()
    a.add_argument('recap', nargs='?'); a.add_argument('--pdf'); a.add_argument('--out', default='.')
    a.add_argument('--stills', nargs='?', const='auto'); a.add_argument('--video', action='store_true')
    a.add_argument('--style', help='換一種風格試看，不改 recap.json')
    a.add_argument('--timeout', type=int, default=1800)
    o = a.parse_args()
    if o.pdf:
        return pdf(o.pdf, o.out)
    if not o.recap:
        a.error('要給 recap.json，或用 --pdf 簡報.html')
    r = json.load(open(o.recap, encoding='utf-8'))
    if isinstance(r.get('series'), str):      # 可以寫 stats.json 的檔名，數字就不用手抄
        p = os.path.join(os.path.dirname(os.path.abspath(o.recap)), r['series'])
        st = json.load(open(p, encoding='utf-8'))
        r['series'] = st['series']
        r.setdefault('chats', st.get('chats', []))
    if o.style:
        r['style'] = o.style
    os.makedirs(o.out, exist_ok=True)
    page = open(os.path.join(HERE, '..', 'assets', 'studio.html'), encoding='utf-8').read()
    page = page.replace('/*__RECAP__*/null', json.dumps(r, ensure_ascii=False).replace('</', '<\\/'), 1)
    open(os.path.join(o.out, '影片預覽.html'), 'w', encoding='utf-8').write(page)
    print('已產生 影片預覽.html')
    jobs = []
    if o.stills:
        at = o.stills
        if at == 'auto':
            D = dict(cover=4, big=5, split=5, months=6, hours=6, days=6, duo=7, roles=6.5, skill=5.2, compare=6.5, persona=5.5, team=7, bars=5.5, arc=7, end=3.6)
            if r.get('style') == 'mix':
                D.update(big=4.5, split=4.5, hours=5.5)
            t, l = 0, []
            for s in r['scenes']:
                d = s.get('seconds') or (2.1 * len(s['items']) if s['type'] == 'moments' else D.get(s['type'], 5))
                l.append(f'{t + d * .85:.1f}'); t += d
            at = ','.join(l)
        jobs.append('auto=stills&at=' + at)
    if o.video:
        jobs.append('auto=video')
    for j in jobs:
        run(page, j, o.out, r.get('file', '年度回顧'), o.timeout)


def pdf(src, out):
    exe = browser() or sys.exit('找不到 Chrome 或 Edge。請用瀏覽器打開簡報，列印成 PDF。')
    os.makedirs(out, exist_ok=True)
    dst = os.path.abspath(os.path.join(out, os.path.splitext(os.path.basename(src))[0] + '.pdf'))
    t0, prof = time.time(), tempfile.mkdtemp()
    subprocess.run([exe, '--headless=new', '--no-first-run', f'--user-data-dir={prof}', '--no-pdf-header-footer', '--virtual-time-budget=20000',
                    f'--print-to-pdf={dst}', pathlib.Path(src).resolve().as_uri()], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=180)
    shutil.rmtree(prof, ignore_errors=True)
    if not os.path.exists(dst) or os.path.getmtime(dst) < t0 - 2:
        sys.exit('PDF 沒有產生。請用瀏覽器打開簡報，列印成 PDF。')
    print('已產生', dst)


def run(page, query, out, name, timeout):
    exe = browser()
    if not exe:
        sys.exit('找不到 Chrome 或 Edge。請用瀏覽器打開「影片預覽.html」，按「存成 mp4」。')
    done, res = threading.Event(), {}

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a): pass

        def do_GET(self):
            ok = self.path.split('?')[0] == '/'
            b = page.encode() if ok else b''
            self.send_response(200 if ok else 404)
            self.send_header('Content-Type', 'text/html; charset=utf-8'); self.send_header('Content-Length', str(len(b)))
            self.end_headers(); self.wfile.write(b)

        def do_POST(self):
            b = self.rfile.read(int(self.headers.get('Content-Length', 0)))
            n = os.path.basename(self.path)
            self.send_response(204); self.end_headers()
            if n == 'progress':
                p = int(float(b) * 100)
                if p // 10 != res.get('p', -1):
                    res['p'] = p // 10; print(f'  {p}%', flush=True)
            elif n in ('done', 'error'):
                res[n] = b.decode(); done.set()
            elif n == 'video.mp4':
                open(os.path.join(out, name + '.mp4'), 'wb').write(b)
            elif n.startswith('still_'):
                open(os.path.join(out, n), 'wb').write(b)

    s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    prof = tempfile.mkdtemp()
    p = subprocess.Popen([exe, '--headless=new', '--no-first-run', '--no-default-browser-check', '--mute-audio',
                          '--disable-background-timer-throttling', f'--user-data-dir={prof}',
                          f'http://127.0.0.1:{s.server_address[1]}/?{query}'],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    t0 = time.time()
    while not done.wait(1):
        if p.poll() is not None or time.time() - t0 > timeout:
            break
    p.terminate()
    try:
        p.wait(10)
    except subprocess.TimeoutExpired:
        p.kill()
    s.shutdown(); shutil.rmtree(prof, ignore_errors=True)
    if 'done' in res:
        print('完成', round(time.time() - t0), '秒', res['done'])
    else:
        sys.exit('沒有完成：' + res.get('error', '瀏覽器提早關閉或逾時') + '\n改用 Chrome 打開「影片預覽.html」，按「存成 mp4」。')


if __name__ == '__main__':
    main()

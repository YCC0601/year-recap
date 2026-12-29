#!/usr/bin/env python3
"""把各種紀錄整理成同一種格式，並算出數字。只用 Python 內建功能，不連網路。

  python3 collect.py 資料夾 --year 2026 --out 工作資料夾 [選項]

會自動認得：
  ChatGPT、Claude 匯出的 conversations*.json，Gemini 的 MyActivity.json（JSON 格式）
  LINE 匯出的聊天 .txt（要加 --me 你在 LINE 的名字）
  日記和筆記：.md .txt（Notion 匯出的 Markdown 也算），日期從檔名、開頭的 Date 或建立時間、內文的日期標題找
  Notion 資料庫匯出的 .csv（有日期欄位的）
選項：
  --claude-code     加上這台電腦的 Claude Code 紀錄（~/.claude/）
  --me 名字         LINE 裡代表你的名字
  --by folder       日記和筆記改用第一層資料夾分組（預設全部算一組「日記」）
  --label 名稱      日記和筆記這一組的名稱
  --merge 舊名=新名  兩組合併，例如 --merge "Claude Code=Claude"
產出：messages.jsonl（逐則，含原文，留在自己電腦）和 stats.json（只有數字，影片直接讀它）
"""
import argparse, collections, csv, glob, json, os, re, sys
from datetime import datetime, timezone, timedelta

TZ = timezone(timedelta(hours=8))  # 台灣時間
GEMINI = re.compile(r'^(Prompted|Said)\s+')
SYSTEM = re.compile(r'<(task-notif|local-command|command-|side-|ci-|scheduled|cross|teammate|agent)|\[Request interr'
                    r'|\[SYSTEM|Base directory|This session is being continued|Tool loaded')
DATE = re.compile(r'(?<!\d)(20\d\d)\s*[-/._年]\s*(1[0-2]|0?[1-9])\s*[-/._月]\s*(3[01]|[12]\d|0?[1-9])(?!\d)')
DATE8 = re.compile(r'(?<!\d)(20\d\d)(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])(?!\d)')
PROP = re.compile(r'^\s*(?:Date|Created|Created time|日期|建立時間|建立日期|date|created)\s*[:：]\s*(.+)$', re.M)
MON = {m: i + 1 for i, m in enumerate('Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split())}
rows, seen, warn = [], set(), []


def add(src, when, text, key, who='me', day=False):
    if key in seen:
        return
    seen.add(key)
    rows.append(dict(t=when, src=src, text=(text or '').strip(), who=who, day=day))


def iso(s):
    return datetime.fromisoformat(re.sub(r'\.\d+', '', s).replace('Z', '+00:00')).astimezone(TZ)


def find_date(s):
    m = DATE.search(s) or DATE8.search(s)
    if m:
        a = [int(x) for x in m.groups()]
    else:
        m = re.search(r'\b([A-Z][a-z]{2})[a-z]*\.? (\d{1,2}), (20\d\d)', s)
        if not m or m[1] not in MON:
            return None
        a = [int(m[3]), MON[m[1]], int(m[2])]
    try:
        return datetime(*a, tzinfo=TZ)
    except ValueError:
        return None


# ---- AI 對話 ----
def chatgpt(c):
    for k, n in c['mapping'].items():
        m = n.get('message') or {}
        if (m.get('author') or {}).get('role') != 'user' or not m.get('create_time'):
            continue
        if (m.get('metadata') or {}).get('is_visually_hidden_from_conversation'):
            continue
        parts = (m.get('content') or {}).get('parts') or []
        add('ChatGPT', datetime.fromtimestamp(m['create_time'], TZ), ' '.join(p for p in parts if isinstance(p, str)), ('g', m.get('id') or k))


def claude(c):
    for m in c['chat_messages']:
        if m.get('sender') == 'human' and m.get('created_at'):
            add('Claude', iso(m['created_at']), m.get('text'), ('c', m.get('uuid') or m['created_at']))


def gemini(items):
    items = [x for x in items if 'Gemini' in str(x.get('header', '')) + str(x.get('products', ''))]
    hit = [x for x in items if GEMINI.match(x.get('title', ''))]
    if items and len(hit) < len(items) * 0.5:
        h = collections.Counter(x.get('title', '')[:6] for x in items).most_common(5)
        warn.append(f'Gemini 有 {len(items)} 筆，只認出 {len(hit)} 筆提問。常見開頭：{h}。請確認後修改 GEMINI')
    for x in hit:
        add('Gemini', iso(x['time']), GEMINI.sub('', x['title']), ('m', x['time'], x['title']))


def claude_code():
    n0 = len(rows)
    for f in glob.glob(os.path.expanduser('~/.claude/projects/*/*.jsonl')):
        for line in open(f, encoding='utf-8', errors='ignore'):
            if '"user"' not in line:
                continue
            try:
                d = json.loads(line)
            except ValueError:
                continue
            if d.get('type') != 'user' or not d.get('timestamp') or any(d.get(k) for k in ('isMeta', 'isSidechain', 'isCompactSummary')):
                continue
            c = (d.get('message') or {}).get('content')
            if isinstance(c, list):
                c = ' '.join(x.get('text', '') for x in c if isinstance(x, dict) and x.get('type') == 'text')
            c = re.sub(r'<system-reminder>.*?</system-reminder>', '', c or '', flags=re.S).strip()
            if c and not SYSTEM.match(c):
                add('Claude Code', iso(d['timestamp']), c, ('cc', d.get('uuid')))
    first = min((r['t'] for r in rows[n0:]), default=datetime.now(TZ))
    h = os.path.expanduser('~/.claude/history.jsonl')  # 較早的紀錄可能只剩這份
    for line in open(h, encoding='utf-8', errors='ignore') if os.path.exists(h) else []:
        try:
            d = json.loads(line)
            t, x = datetime.fromtimestamp(d['timestamp'] / 1000, TZ), d.get('display') or ''
        except (ValueError, KeyError, TypeError):
            continue
        if t < first and x.strip() and not re.match(r'/\S+\s*$', x):
            add('Claude Code', t, x, ('h', d['timestamp'], x))


# ---- LINE ----
LTIME = re.compile(r'^(上午|下午|凌晨|早上|中午|晚上|AM|PM)?\s*(\d{1,2}):(\d\d)\s*(AM|PM)?\t([^\t]*)\t?(.*)$')


def line_chat(path, txt, me):
    day, cur, n, names = None, None, 0, collections.Counter()
    for i, l in enumerate(txt.splitlines()):
        m = LTIME.match(l)
        if not m:
            d = find_date(l) if DATE.match(l.strip()) and len(l.strip()) < 24 else None
            if d:
                day, cur = d, None
            elif cur is not None and l.strip() and cur['who'] == 'me':
                cur['text'] += '\n' + l
            continue
        if not day or not m[5].strip() or not m[6].strip():
            cur = None      # 收回訊息、加入群組這類系統訊息
            continue
        h, ap = int(m[2]), m[1] or m[4] or ''
        if ap in ('下午', '晚上', 'PM') and h < 12 or ap == '中午' and h < 11:
            h += 12
        if ap in ('上午', '凌晨', 'AM') and h == 12:
            h = 0
        names[m[5]] += 1
        mine = m[5].strip() == (me or '').strip()
        # 對方的話只計數，不留文字
        add('我說的' if mine else '對方說的', day.replace(hour=h % 24, minute=int(m[3])), m[6].lstrip('"') if mine else '', ('l', path, i), 'me' if mine else 'other')
        cur = rows[-1]; n += 1
    if not me or me not in names:
        warn.append(f'{os.path.basename(path)}：找不到「{me or "（沒有給 --me）"}」。這個檔案裡的名字：{[x for x, _ in names.most_common(6)]}')


# ---- 日記、筆記 ----
def note(path, root, txt, a):
    rel = os.path.relpath(path, root)
    src = rel.split(os.sep)[0] if a.by == 'folder' and os.sep in rel else a.label
    # 一個檔案有很多天：日期自己一行（可以有 # 或星期）
    head = [(m.start(), m.end(), find_date(m[0])) for m in re.finditer(r'^[#*\s>]*20\d\d\s*[-/.年]\s*\d{1,2}\s*[-/.月]\s*\d{1,2}[^\n]{0,12}$', txt, re.M)]
    head = [h for h in head if h[2]]
    if len(head) >= 2:
        for (s, e, d), nx in zip(head, head[1:] + [(len(txt), 0, None)]):
            if txt[e:nx[0]].strip():
                add(src, d, txt[e:nx[0]], ('n', path, s), day=True)
        return True
    p = PROP.search(txt[:1500])
    d = find_date(os.path.basename(path)) or (p and find_date(p[1])) or (head[0][2] if head else None) or find_date(txt[:200])
    if d:
        add(src, d, txt, ('n', path), day=True)
    return bool(d)


def table(path, root, a):
    with open(path, encoding='utf-8-sig', errors='ignore', newline='') as f:
        rs = list(csv.DictReader(f))
    if not rs:
        return False
    best = max(rs[0], key=lambda k: sum(bool(find_date(str(r.get(k) or ''))) for r in rs[:50]))
    n = 0
    for i, r in enumerate(rs):
        d = find_date(str(r.get(best) or ''))
        if d:
            add(re.sub(r'\s+[0-9a-f]{32}.*', '', os.path.basename(path)[:-4]), d, ' '.join(str(v) for k, v in r.items() if k != best and v), ('t', path, i), day=True); n += 1
    return n > 0


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('root', nargs='?'); p.add_argument('--year', type=int, required=True); p.add_argument('--out', default='.')
    p.add_argument('--claude-code', action='store_true'); p.add_argument('--me')
    p.add_argument('--merge', action='append', default=[], metavar='舊名=新名')
    p.add_argument('--by', choices=['all', 'folder'], default='all'); p.add_argument('--label', default='日記')
    a = p.parse_args()
    nodate = []
    out = os.path.realpath(a.out)
    for f in sorted(glob.glob(os.path.join(glob.escape(a.root), '**', '*'), recursive=True)) if a.root else []:
        ext = os.path.splitext(f)[1].lower()
        if not os.path.isfile(f) or os.path.basename(f) in ('stats.json', 'recap.json', 'messages.jsonl'):
            continue
        try:
            if ext == '.json':
                d = json.load(open(f, encoding='utf-8'))
                if not isinstance(d, list) or not d or not isinstance(d[0], dict):
                    continue
                if 'title' in d[0] and 'time' in d[0]:
                    gemini(d)
                else:
                    for c in d:
                        if 'mapping' in c: chatgpt(c)
                        elif 'chat_messages' in c: claude(c)
            elif ext in ('.md', '.txt'):
                x = open(f, encoding='utf-8-sig', errors='ignore').read()
                if ext == '.txt' and re.search(r'^\s*(\[LINE\]|.*\bLINE\b.*聊天)', x[:200]):
                    line_chat(f, x, a.me)
                elif x.strip() and not note(f, a.root, x, a):
                    nodate.append(os.path.relpath(f, a.root))
            elif ext == '.csv' and not table(f, a.root, a):
                nodate.append(os.path.relpath(f, a.root))
        except (ValueError, OSError, KeyError) as e:
            warn.append(f'讀不到 {f}：{type(e).__name__}')
    if a.claude_code:
        claude_code()
    if nodate:
        warn.append(f'{len(nodate)} 個檔案找不到日期，沒有算進去，例如：{nodate[:5]}')
    for x in a.merge:
        old, new = x.split('=', 1)
        for r in rows:
            if r['src'] == old: r['src'] = new
    for r in rows:
        if r['src'] == '我說的': r['text'] = r['text'].rstrip('"')
    R = sorted((r for r in rows if r['t'].year == a.year), key=lambda r: r['t'])
    if not R:
        print('\n'.join('注意：' + w for w in warn)); sys.exit(f'{a.year} 年沒有找到任何紀錄')
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, 'messages.jsonl'), 'w', encoding='utf-8') as o:
        for r in R:
            if r['who'] == 'me':
                o.write(json.dumps({'time': r['t'].strftime('%Y-%m-%d' if r['day'] else '%Y-%m-%d %H:%M'), 'source': r['src'], 'text': r['text']}, ensure_ascii=False) + '\n')
    S = []
    for src, _ in collections.Counter(r['src'] for r in R).most_common():
        x = [r for r in R if r['src'] == src]
        mo, hr = collections.Counter(r['t'].month for r in x), collections.Counter(r['t'].hour for r in x if not r['day'])
        q = dict(name=src, total=len(x), monthly=[mo[i] for i in range(1, 13)], hourly=[hr[i] for i in range(24)], date_only=any(r['day'] for r in x),
                 tag=f'{max(mo, key=mo.get)} 月最多', first=x[0]['t'].strftime('%m/%d'), last=x[-1]['t'].strftime('%m/%d'), chars=sum(len(r['text']) for r in x))
        S.append(q)
        print(f"\n{src} {q['total']} 筆，{q['first']} 到 {q['last']}\n每月   {q['monthly']}\n0-23 點 {'只有日期，沒有時間' if q['date_only'] else q['hourly']}")
    days = collections.Counter(r['t'].date() for r in R)
    ds, best, run = sorted(days), 1, 1
    for u, v in zip(ds, ds[1:]):
        run = run + 1 if (v - u).days == 1 else 1; best = max(best, run)
    wd = collections.Counter(r['t'].weekday() for r in R)
    top = days.most_common(1)[0]
    T = dict(year=a.year, total=len(R), active_days=len(days), longest_streak=best, top_day=[top[0].strftime('%m/%d'), top[1]], weekday_mon_to_sun=[wd[i] for i in range(7)], series=S, warnings=warn)
    json.dump(T, open(os.path.join(out, 'stats.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'\n全年 {len(R)} 筆，{len(days)} 天有紀錄，最長連續 {best} 天，最多的一天是 {top[0]:%m/%d}（{top[1]} 筆）')
    for w in warn:
        print('注意：', w)


if __name__ == '__main__':
    main()

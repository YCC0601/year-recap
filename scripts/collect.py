#!/usr/bin/env python3
"""把各種紀錄整理成同一種格式，並算出數字。只用 Python 內建功能，不連網路。

  python3 collect.py 資料夾 --year 2026 --out 工作資料夾 [選項]

會自動認得：
  ChatGPT、Claude 匯出的 conversations*.json，Gemini 的 MyActivity.json（JSON 格式）
  聊天紀錄（要加 --me 你在裡面的名字）：LINE 和 WhatsApp 的 .txt，Instagram、Messenger 匯出的 message_*.json
  日記和筆記：.md .txt（Notion 匯出的 Markdown 也算），日期從檔名、開頭的 Date 或建立時間、內文的日期標題找
  Notion 資料庫匯出的 .csv（有日期欄位的）
選項：
  --claude-code     加上這台電腦的 Claude Code 紀錄（~/.claude/）
  --me 名字         聊天紀錄裡代表你的名字；各軟體名字不同就重複寫幾次
  --by folder       日記和筆記改用第一層資料夾分組（預設全部算一組「日記」）
  --label 名稱      日記和筆記這一組的名稱
  --merge 舊名=新名  兩組合併，例如 --merge "Claude Code=Claude"
產出：
  stats.json       數字，影片直接讀它。聊天紀錄另外有每段對話的往來狀況
  monthly/*.md     逐月的完整文字，給 Claude 從頭讀到尾
  messages.jsonl   逐則原文，用來核對引用的句子
後兩種是原文，聊天紀錄還包含對方說的話。只放在自己的電腦，不要上傳或轉寄。
"""
import argparse, collections, csv, glob, json, os, re, statistics, sys
from datetime import datetime, timezone, timedelta

TZ = timezone(timedelta(hours=8))  # 台灣時間
GEMINI = re.compile(r'^(Prompted|Said)\s+')
SYSTEM = re.compile(r'<(task-notif|local-command|command-|side-|ci-|scheduled|cross|teammate|agent)|\[Request interr'
                    r'|\[SYSTEM|Base directory|This session is being continued|Tool loaded')
DATE = re.compile(r'(?<!\d)(20\d\d)\s*[-/._年]\s*(1[0-2]|0?[1-9])\s*[-/._月]\s*(3[01]|[12]\d|0?[1-9])(?!\d)')
DATE8 = re.compile(r'(?<!\d)(20\d\d)(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])(?!\d)')
PROP = re.compile(r'^\s*(?:Date|Created|Created time|日期|建立時間|建立日期|date|created)\s*[:：]\s*(.+)$', re.M)
MON = {m: i + 1 for i, m in enumerate('Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split())}
rows, seen, warn, titles = [], set(), [], set()


def add(src, when, text, key, day=False, who='我', me=True, chat=None):
    if key in seen:
        return
    seen.add(key)
    rows.append(dict(t=when, src=src, text=(text or '').strip(), day=day, who=who, me=me, chat=chat))


def clean(name):  # 去掉 Notion 檔名後面的編號
    return re.sub(r'\s+[0-9a-f]{32}(_all)?$', '', name)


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
        add('ChatGPT', datetime.fromtimestamp(m['create_time'], TZ), ' '.join(p if isinstance(p, str) else p.get('text') or '' for p in parts if isinstance(p, (str, dict))), ('g', m.get('id') or k))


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


# ---- 聊天紀錄 ----
AP = r'(上午|下午|凌晨|早上|中午|晚上|AM|PM)?'
LTIME = re.compile(rf'^{AP}\s*(\d{{1,2}}):(\d\d)\s*(AM|PM)?[\t ](.*)$')
WTIME = re.compile(rf'^\u200e?\[?(\d{{1,4}}[/.-]\d{{1,2}}[/.-]\d{{1,4}}),?\s+{AP}\s*(\d{{1,2}}):(\d\d)(?::\d\d)?\s*(AM|PM)?\]?(?:\s+-)?\s+([^:]{{1,60}}): (.*)$', re.I)


def clock(h, m, ap):
    h, ap = int(h), (ap or '').upper()
    if ap in ('下午', '晚上', 'PM') and h < 12 or ap == '中午' and h < 11:
        h += 12
    if ap in ('上午', '凌晨', 'AM') and h == 12:
        h = 0
    return dict(hour=h % 24, minute=int(m))


def say(chat, t, name, text, key, me):
    mine = name in me
    add('我說的' if mine else '對方說的', t, text, key, who='我' if mine else name, me=mine, chat=chat)


def check_me(path, names, me):
    if not set(me) & set(names):
        warn.append(f'{os.path.basename(path)}：找不到「{"、".join(me) or "（沒有給 --me）"}」，全部被當成對方說的。這個檔案裡的名字：{[x for x, _ in names.most_common(6)]}')


def is_line(txt, me):
    if re.search(r'\[LINE\]|\bLINE\b.*聊天', txt[:200]):
        return True
    hit = [m[5] for m in map(LTIME.match, txt.splitlines()[:300]) if m]
    return len(hit) >= 3 and any(x.startswith((n + ' ', n + '\t')) for x in hit for n in me)


def line_chat(path, txt, me):
    stem = os.path.splitext(os.path.basename(path))[0]
    m = re.search(r'\[LINE\]\s*與?(.+?)的聊天', txt[:200])
    chat = m[1].strip() if m else re.sub(r'^\[LINE\]\s*(與)?|的聊天.*$', '', stem).strip() or stem
    known = sorted({*me, chat}, key=len, reverse=True)
    day, cur, names = None, None, collections.Counter()
    for i, l in enumerate(txt.splitlines()):
        m = LTIME.match(l)
        if not m:
            d = find_date(l) if DATE.match(l.strip()) and len(l.strip()) < 24 else None
            if d:
                day, cur = d, None
            elif cur is not None and l.strip():
                cur['text'] += '\n' + l
            continue
        if re.search(r'(已)?收回訊息。?$|unsent a message\.?$', m[5]) and '\t' not in m[5].strip():
            cur = None
            continue
        if '\t' in m[5]:                       # 手機版匯出：時間、名字、內容用 tab 隔開
            name, _, text = m[5].partition('\t')
        else:                                  # 電腦版匯出：用空格隔開，名字可能有空格
            name = next((k for k in known if m[5].startswith(k + ' ')), m[5].split(' ')[0])
            text = m[5][len(name) + 1:]
        name = name.strip()
        if not day or not name or not text.strip():
            cur = None                         # 收回訊息、加入群組這類系統訊息
            continue
        names[name] += 1
        n = len(rows)
        say(chat, day.replace(**clock(m[2], m[3], m[1] or m[4])), name, text.lstrip('"'), ('l', path, i), me)
        cur = rows[-1] if len(rows) > n else None
    check_me(path, names, me)


def whatsapp(path, txt, me):
    chat = re.sub(r'^WhatsApp (Chat with|Chat -)\s*', '', os.path.splitext(os.path.basename(path))[0])
    hit = [(i, l, WTIME.match(l)) for i, l in enumerate(txt.splitlines())]
    if sum(bool(m) for _, _, m in hit) < 3:
        return False
    ds = [[int(x) for x in re.split(r'[/.-]', m[1])] for _, _, m in hit if m]
    # 年份在前就是年月日；不然看哪一欄超過 12。都沒超過就當成日月年並提醒
    ymd, mdy = ds[0][0] > 31, any(d[1] > 12 for d in ds)
    if not ymd and not mdy and not any(d[0] > 12 for d in ds):
        warn.append(f'{os.path.basename(path)}：日期分不出是「日/月」還是「月/日」，先當成日/月，請核對')
    cur, names = None, collections.Counter()
    for i, l, m in hit:
        if not m:
            if cur is not None and l.strip() and not re.match(r'\[?\d{1,4}[/.-]\d', l):
                cur['text'] += '\n' + l
            continue
        x = [int(v) for v in re.split(r'[/.-]', m[1])]
        y, mo, d = x if ymd else (x[2], x[0], x[1]) if mdy else (x[2], x[1], x[0])
        names[m[6]] += 1
        say(chat, datetime(y + 2000 if y < 100 else y, mo, d, tzinfo=TZ).replace(**clock(m[3], m[4], m[2] or m[5])), m[6], m[7], ('w', path, i), me)
        cur = rows[-1]
    check_me(path, names, me)
    return True


def meta(path, d, me):
    def fix(x):  # 這個格式的中文會變亂碼，轉回來
        try:
            return x.encode('latin-1').decode('utf-8')
        except (UnicodeEncodeError, UnicodeDecodeError):
            return x
    chat, names = fix(d.get('title') or os.path.basename(os.path.dirname(path))), collections.Counter()
    for m in d['messages']:
        n = fix(m.get('sender_name') or '')
        names[n] += 1
        say(chat, datetime.fromtimestamp(m['timestamp_ms'] / 1000, TZ), n, fix(m.get('content') or '（圖片、貼圖或檔案）'), ('f', chat, m['timestamp_ms'], n, m.get('content')), me)
    check_me(path, names, me)


def chat_stats(R):
    """每段聊天的往來。超過 6 小時沒人說話，下一則算重新開始。"""
    out = []
    for c in dict.fromkeys(r['chat'] for r in R if r['chat']):
        x = [r for r in R if r['chat'] == c]
        start, wait, gap = collections.Counter(), collections.defaultdict(list), (timedelta(0), None)
        start[x[0]['who']] += 1
        for u, v in zip(x, x[1:]):
            g = v['t'] - u['t']
            gap = max(gap, (g, u['t'].strftime('%m/%d')), key=lambda z: z[0])
            if g > timedelta(hours=6):
                start[v['who']] += 1
            elif u['who'] != v['who']:
                wait[v['who']].append(g.total_seconds() / 60)
        mo = collections.Counter((r['t'].month, r['me']) for r in x)
        out.append(dict(chat=c, total=len(x), by=dict(collections.Counter(r['who'] for r in x)), starts=dict(start),
                        reply_median_min={k: round(statistics.median(v), 1) for k, v in wait.items()},
                        longest_silence=dict(days=round(gap[0].total_seconds() / 86400, 1), after=gap[1]),
                        monthly_me=[mo[i, True] for i in range(1, 13)], monthly_others=[mo[i, False] for i in range(1, 13)]))
    return out


# ---- 日記、筆記 ----
def note(path, root, txt, a):
    rel = os.path.relpath(path, root)
    src = clean(rel.split(os.sep)[0]) if a.by == 'folder' and os.sep in rel else a.label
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
        titles.add((clean(os.path.splitext(os.path.basename(path))[0]), d.date()))
    return bool(d)


def table(path, root, a):
    with open(path, encoding='utf-8-sig', errors='ignore', newline='') as f:
        rs = list(csv.DictReader(f))
    if not rs:
        return False
    best = max(rs[0], key=lambda k: sum(bool(find_date(str(r.get(k) or ''))) for r in rs[:50]))
    n = dup = 0
    src = clean(os.path.basename(path)[:-4])
    for i, r in enumerate(rs):
        d = find_date(str(r.get(best) or ''))
        if not d:
            continue
        n += 1
        if any((str(v).strip(), d.date()) in titles for v in r.values()):
            dup += 1                           # 同一筆已經從頁面檔案讀到了
            continue
        add(src, d, '\n'.join(f'{k}：{v}' for k, v in r.items() if k != best and v), ('t', path, i), day=True)
    if dup:
        warn.append(f'{src}.csv 有 {dup} 筆和頁面檔案重複，只算一次')
    return n > 0


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('root', nargs='?'); p.add_argument('--year', type=int, required=True); p.add_argument('--out', default='.')
    p.add_argument('--claude-code', action='store_true'); p.add_argument('--me', action='append', default=[])
    p.add_argument('--merge', action='append', default=[], metavar='舊名=新名')
    p.add_argument('--by', choices=['all', 'folder'], default='all'); p.add_argument('--label', default='日記')
    a = p.parse_args()
    nodate = []
    out = os.path.realpath(a.out)
    files = sorted(glob.glob(os.path.join(glob.escape(a.root), '**', '*'), recursive=True), key=lambda f: (f.lower().endswith('.csv'), f)) if a.root else []
    files = [f for f in files if not (os.path.realpath(f) + os.sep).startswith(os.path.join(out, 'monthly') + os.sep)
             and not (f.endswith('.csv') and f[:-4] + '_all.csv' in files)]   # Notion 會同時給一份 _all，只讀那份
    acts = {os.path.dirname(f) for f in files if os.path.basename(f) == 'MyActivity.json'}
    files = [f for f in files if os.path.dirname(f) not in acts or os.path.basename(f) == 'MyActivity.json']  # 同一夾的其他檔是你傳給 Gemini 的附件
    for f in files:
        ext = os.path.splitext(f)[1].lower()
        if not os.path.isfile(f) or os.path.basename(f) in ('stats.json', 'recap.json', 'messages.jsonl'):
            continue
        try:
            if ext == '.json':
                d = json.load(open(f, encoding='utf-8'))
                if isinstance(d, dict) and 'participants' in d and 'messages' in d:
                    meta(f, d, a.me); continue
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
                if ext == '.txt' and is_line(x, a.me):
                    line_chat(f, x, a.me)
                elif ext == '.txt' and whatsapp(f, x, a.me):
                    pass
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
        if r['chat'] and r['text'].endswith('"') and r['text'].count('"') % 2: r['text'] = r['text'][:-1]
    R = sorted((r for r in rows if r['t'].year == a.year), key=lambda r: r['t'])
    if not R:
        print('\n'.join('注意：' + w for w in warn)); sys.exit(f'{a.year} 年沒有找到任何紀錄')
    os.makedirs(out, exist_ok=True)
    os.umask(0o077)                            # 原文只有自己的帳號讀得到
    mdir = os.path.join(out, 'monthly')
    os.makedirs(mdir, exist_ok=True)
    open(os.path.join(out, '.gitignore'), 'w').write('messages.jsonl\nmonthly/\nstats.json\n')
    when = lambda r: r['t'].strftime('%Y-%m-%d' if r['day'] else '%Y-%m-%d %H:%M')
    with open(os.path.join(out, 'messages.jsonl'), 'w', encoding='utf-8') as o:
        for r in R:
            q = dict(time=when(r), source=r['src'], text=r['text'])
            if r['chat']:
                q.update(chat=r['chat'], who=r['who'])
            o.write(json.dumps(q, ensure_ascii=False) + '\n')
    size = []
    for m in range(1, 13):
        x, f = [r for r in R if r['t'].month == m], os.path.join(mdir, f'{a.year}-{m:02d}.md')
        body = ''
        for g in dict.fromkeys(r['chat'] or r['src'] for r in x):
            body += f'\n# {g}\n'
            for r in x:
                if (r['chat'] or r['src']) == g:
                    body += f"\n## {when(r)}\n{r['text']}\n" if r['day'] else f"{r['t']:%m-%d %H:%M} {r['who']}：{r['text']}\n"
        open(f, 'w', encoding='utf-8').write(body)   # 沒有紀錄的月份寫成空檔，避免留下上一次的內容
        size.append(len(body))
    S = []
    for src, _ in collections.Counter(r['src'] for r in R).most_common():
        x = [r for r in R if r['src'] == src]
        mo, hr = collections.Counter(r['t'].month for r in x), collections.Counter(r['t'].hour for r in x if not r['day'])
        wk, wh = collections.Counter(r['t'].weekday() for r in x), collections.Counter((r['t'].weekday(), r['t'].hour) for r in x)
        dy = collections.Counter(r['t'].strftime('%m-%d') for r in x)
        q = dict(name=src, total=len(x), monthly=[mo[i] for i in range(1, 13)], hourly=[hr[i] for i in range(24)], date_only=any(r['day'] for r in x),
                 weekday=[wk[i] for i in range(7)], daily=dict(sorted(dy.items())),
                 week_hour=None if any(r['day'] for r in x) else [[wh[d, h] for h in range(24)] for d in range(7)],
                 tag=f'{max(mo, key=mo.get)} 月最多', first=x[0]['t'].strftime('%m/%d'), last=x[-1]['t'].strftime('%m/%d'), chars=sum(len(r['text']) for r in x))
        S.append(q)
        print(f"\n{src} {q['total']} 筆，{q['first']} 到 {q['last']}\n每月   {q['monthly']}\n0-23 點 {'只有日期，沒有時間' if q['date_only'] else q['hourly']}")
    days = collections.Counter(r['t'].date() for r in R)
    ds, best, run = sorted(days), 1, 1
    for u, v in zip(ds, ds[1:]):
        run = run + 1 if (v - u).days == 1 else 1; best = max(best, run)
    wd = collections.Counter(r['t'].weekday() for r in R)
    top = days.most_common(1)[0]
    T = dict(year=a.year, total=len(R), active_days=len(days), longest_streak=best, top_day=[top[0].strftime('%m/%d'), top[1]], weekday_mon_to_sun=[wd[i] for i in range(7)], series=S, chats=chat_stats(R), warnings=warn)
    json.dump(T, open(os.path.join(out, 'stats.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'\n全年 {len(R)} 筆，{len(days)} 天有紀錄，最長連續 {best} 天，最多的一天是 {top[0]:%m/%d}（{top[1]} 筆）')
    for c in T['chats']:
        print(f"聊天「{c['chat']}」 每人則數 {c['by']}，開頭次數 {c['starts']}，回覆時間中位數（分鐘） {c['reply_median_min']}，最長沒聊 {c['longest_silence']['days']} 天")
    print(f"要讀的文字：每月字數 {size}，共 {sum(size)} 字，在 {mdir}")
    for w in warn:
        print('注意：', w)


if __name__ == '__main__':
    main()

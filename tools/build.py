"""Build index.html from src/index.template.html.

Runs the example scripts against the sample export so the page shows their real output,
highlights the code, encodes the sample year for the hero calendar and zips the sample files.
Needs: python3 with pandas, Rscript with readr/dplyr/lubridate/tidyr.
Run: python3 tools/make_sample_data.py && python3 tools/build.py
"""
import csv
import html
import re
import shutil
import subprocess
import tempfile
import zipfile
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = ROOT / 'sample'
PLAY_URL = 'https://play.google.com/store/apps/details?id=services.msnit.migralytics'
# Ko-fi page (plain link, no Ko-fi widget scripts). Empty = the Ko-fi blocks are left out of the page.
KOFI_URL = 'https://ko-fi.com/marcsn'
# Impressum (impressum.html). ADDRESS: list of lines; empty = no address row yet.
IMPRESSUM_NAME = 'Marc Schulz-Narres'
IMPRESSUM_ADDRESS = []
IMPRESSUM_EMAIL = 'support@migralytics.app'
FILES = ['migralytics-export-sample.csv', 'migralytics-daylogs-sample.csv', 'migralytics-intakes-sample.csv']


def run(cmd, script):
    with tempfile.TemporaryDirectory() as tmp:
        for f in FILES:
            shutil.copy(SAMPLE / f, tmp)
        shutil.copy(script, tmp)
        out = subprocess.run(cmd + [script.name], cwd=tmp, capture_output=True, text=True, check=True)
        return out.stdout.rstrip()


PY_KW = r'\b(import|from|as|for|in|if|else|def|return|print|True|False|None|lambda|and|or|not)\b'
R_KW = r'\b(library|suppressPackageStartupMessages|function|if|else|TRUE|FALSE|NULL|NA)\b'


def highlight(code, kw):
    token = re.compile(r'(?P<c>#[^\n]*)|(?P<s>"[^"\n]*")|(?P<k>' + kw + r')|(?P<n>\b\d+(?:\.\d+)?\b)')
    out, pos = [], 0
    for m in token.finditer(code):
        out.append(html.escape(code[pos:m.start()]))
        out.append(f'<span class="tk-{m.lastgroup}">{html.escape(m.group())}</span>')
        pos = m.end()
    out.append(html.escape(code[pos:]))
    return ''.join(out)


def calendar():
    eps = list(csv.DictReader(open(SAMPLE / FILES[0])))
    logged = {r['date'] for r in csv.DictReader(open(SAMPLE / FILES[1]))}
    marks = {}
    for e in eps:
        d = date.fromisoformat(e['startTimeLocal'][:10])
        end = date.fromisoformat(e['endTimeLocal'][:10])
        while d <= end:
            prev = marks.get(d)
            if e['kind'] == 'headache':
                marks.setdefault(d, 'h')
            else:
                marks[d] = e['intensity'] if prev in (None, 'h') else max(prev, e['intensity'])
            d += timedelta(days=1)
    d, s = date(2025, 12, 1), ''
    while d <= date(2026, 11, 29):
        s += marks.get(d) or ('n' if d.isoformat() in logged else '.')
        d += timedelta(days=1)
    return s, len(eps)


def short_nights(py_out):
    m = re.search(r'False\s+([\d.]+)\s+(\d+)\s+True\s+([\d.]+)\s+(\d+)', py_out)
    long_rate, _, short_rate, short_n = float(m[1]), m[2], float(m[3]), m[4]
    return round(short_rate * 100), round(long_rate * 100), short_n


def rows(name):
    return sum(1 for _ in open(SAMPLE / name)) - 1


def main():
    py, r = ROOT / 'examples' / 'analysis.py', ROOT / 'examples' / 'analysis.R'
    out_py, out_r = run(['python3'], py), run(['Rscript'], r)
    cal, n_eps = calendar()
    sp, lp, sn = short_nights(out_py)
    with zipfile.ZipFile(SAMPLE / 'migralytics-sample.zip', 'w', zipfile.ZIP_DEFLATED) as z:
        for f in FILES:
            z.write(SAMPLE / f, f)
        z.write(py, 'analysis.py')
        z.write(r, 'analysis.R')
    episode_cols = len(open(SAMPLE / FILES[0]).readline().split(','))
    values = {
        'PLAY_URL': PLAY_URL, 'KOFI_URL': KOFI_URL,
        'CODE_PY': highlight(py.read_text().rstrip(), PY_KW),
        'CODE_R': highlight(r.read_text().rstrip(), R_KW),
        'OUT_PY': html.escape(out_py), 'OUT_R': html.escape(out_r),
        'CAL_DATA': cal, 'EPISODE_COLS': str(episode_cols),
        'N_EPISODES': str(n_eps), 'N_DAYS': str(rows(FILES[1])), 'N_INTAKES': str(rows(FILES[2])),
        'SHORT_PCT': str(sp), 'LONG_PCT': str(lp), 'SHORT_N': sn,
        'SHORT_W': str(round(sp / 25 * 100)), 'LONG_W': str(round(lp / 25 * 100)),
    }
    # One page per language, same values. Keep src/index.de.template.html in step with the English one.
    for template, target in [('index.template.html', 'index.html'), ('index.de.template.html', 'de.html')]:
        page = (ROOT / 'src' / template).read_text()
        if KOFI_URL:
            page = page.replace('<!--kofi-->', '').replace('<!--/kofi-->', '')
        else:
            page = re.sub(r'<!--kofi-->.*?<!--/kofi-->', '', page, flags=re.S)
        for k, v in values.items():
            page = page.replace('{{' + k + '}}', v)
        left = re.findall(r'\{\{[A-Z_]+\}\}', page)
        assert not left, (template, left)
        (ROOT / target).write_text(page)
    imp = (ROOT / 'src' / 'impressum.template.html').read_text()
    address_row = ''
    if IMPRESSUM_ADDRESS:
        lines = '<br>'.join(html.escape(line) for line in IMPRESSUM_ADDRESS)
        address_row = f'<div><dt>Anschrift</dt><dd>{lines}</dd></div>'
    for k, v in {'NAME': html.escape(IMPRESSUM_NAME), 'EMAIL': IMPRESSUM_EMAIL, 'ADDRESS_ROW': address_row}.items():
        imp = imp.replace('{{' + k + '}}', v)
    assert not re.findall(r'\{\{[A-Z_]+\}\}', imp)
    (ROOT / 'impressum.html').write_text(imp)
    print('index.html, de.html, impressum.html written;', values['SHORT_PCT'], values['LONG_PCT'], values['SHORT_N'])


main()

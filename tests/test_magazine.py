import json
from pathlib import Path

import pytest
from scripts.build import load_reports

ROOT = Path(__file__).resolve().parents[1]


def issue():
    return json.loads((ROOT / 'content/2026-12-27-fieldnotes.json').read_text())


def test_comparison_requires_a_value_for_each_option(tmp_path):
    r = issue()
    r['stories'][0]['comparison'] = {'caption': 'Competing offers', 'headers': ['Plan', 'A', 'B'], 'rows': [['Who', 'Shops']]}
    (tmp_path/'2026-12-27-fieldnotes.json').write_text(json.dumps(r))
    with pytest.raises(ValueError, match='comparison'):
        load_reports(tmp_path)


def test_comparison_renders_row_headers_and_escapes_text():
    from jinja2 import Environment, FileSystemLoader
    r = issue()
    r['stories'][0]['comparison'] = {'caption': 'Competing offers', 'headers': ['Plan', 'A', 'B'], 'rows': [['Who', 'Shops', '<users>']]}
    env = Environment(loader=FileSystemLoader(ROOT / 'templates'), autoescape=True)
    html = env.get_template('magazine.html').render(report=r, base='')
    assert '<th scope="row">Who</th>' in html and '&lt;users&gt;' in html


@pytest.mark.parametrize('bad', ['source', 'missing', 'link', 'book', 'slug', 'empty'])
def test_reject_bad_magazine(tmp_path, bad):
    r = issue()
    if bad == 'source':
        r['stories'][0]['paragraphs'].append('Wrong reference.[98]')
    if bad == 'missing':
        r['stories'][0]['paragraphs'] = ['No attribution.']
    if bad == 'link':
        r['sources'][0]['url'] = 'javascript:alert(1)'
    if bad == 'book':
        del next(s for s in r['stories'] if s['kind'] == 'Bookshelf')['access']
    if bad == 'slug':
        r['slug'] = '../bad'
    if bad == 'empty':
        r['stories'] = []
    (tmp_path/'2026-12-27-fieldnotes.json').write_text(json.dumps(r))
    with pytest.raises(ValueError):
        load_reports(tmp_path)


def test_magazine_publication():
    from bs4 import BeautifulSoup
    page = BeautifulSoup((ROOT/'reports/2026-12-27-fieldnotes.html').read_text(), 'html.parser')
    assert page.h1.get_text(strip=True) == issue()['title']
    assert 'Field case' not in page.get_text()
    assert [s['label'] for s in issue()['stories']] == [a.find(string=True, recursive=False).strip() for a in page.select('nav a')]
    assert len(page.select('article')) == len(issue()['stories'])
    assert page.select_one('input[type=range]') and page.output
    for a in page.select('a[href^="#"]'):
        assert page.find(id=a['href'][1:])
    for el in page.select('link[rel=stylesheet],script[src]'):
        assert (ROOT/'reports'/(el.get('href') or el['src'])).is_file()

"""Read the visible report's design cues without executing HTML or importing text."""
from html.parser import HTMLParser
from pathlib import Path
import re


class Reference(HTMLParser):
    def __init__(self):
        super().__init__()
        self.css, self.in_style, self.report = [], False, False
        self.tags = set()

    def handle_starttag(self, tag, attrs):
        if tag == 'style':
            self.in_style = True
        d = dict(attrs)
        if d.get('id') == 'v3-report':
            self.report = True
        if self.report and tag in ('table', 'svg', 'figure', 'math'):
            self.tags.add(tag)

    def handle_data(self, text):
        if self.in_style:
            self.css.append(text)

    def handle_endtag(self, tag):
        if tag == 'style':
            self.in_style = False


def colors(path):
    ref = Reference()
    ref.feed(Path(path).read_text(encoding='utf-8-sig'))
    css = re.sub(r'/\*.*?\*/', '', '\n'.join(ref.css), flags=re.S)
    rules = re.findall(r'(?:^|})\s*#v3-report\s*\{([^{}]+)\}', css)
    if not ref.report or not rules:
        print('范本未识别到现行 #v3-report，使用内置样式。请在交付前目视对照范本。')
        return ''
    palette = {}
    for rule in rules:
        for k, val in re.findall(r'--(green|dark|secondary|rule|orange)\s*:\s*(#[\da-fA-F]{6})(?=\s*(?:;|$))', rule):
            palette[dict(green='accent', dark='ink', secondary='muted', rule='line', orange='mark')[k]] = val
    bg = re.search(r'body:not\(\.reading-archive\)\s*\{[^}]*?background(?:-color)?\s*:\s*(#[\da-fA-F]{6})(?=\s*[;}])',css)
    if bg:
        palette['paper'] = bg[1]
    print('现行范本组件', ', '.join(sorted(ref.tags)), '· 主色映射', ' '.join(sorted(palette)))
    return ':root[data-theme=pine]{'+''.join('--'+k+':'+v+';' for k,v in palette.items())+'}'


def summary_colors(path):
    """Read only the bundled slide's background and outlined evidence area."""
    from xml.etree import ElementTree as ET
    from zipfile import ZipFile, BadZipFile
    try:
        with ZipFile(path) as deck:
            part = deck.getinfo('ppt/slides/slide1.xml')
            if part.file_size > 4_000_000:
                raise ValueError('范本页数据量异常')
            root = ET.fromstring(deck.read(part))
        scope = root.find('.//{*}bg/{*}bgPr')
        frame = next((sp for sp in root.findall('.//{*}spPr')
                      if sp.find('./{*}ln/{*}solidFill/{*}srgbClr') is not None
                      and sp.find('./{*}solidFill/{*}srgbClr') is not None), None)
        values = {}
        for key, parent in [('paper', scope), ('panel', frame),
                            ('line', frame.find('{*}ln') if frame is not None else None)]:
            node = parent.find('./{*}solidFill/{*}srgbClr') if parent is not None else None
            if node is not None and re.fullmatch('[0-9a-fA-F]{6}', node.get('val','')):
                values[key] = '#' + node.get('val').lower()
        if len(values) != 3:
            raise ValueError('范本缺少结构色')
    except (OSError, KeyError, ValueError, BadZipFile, ET.ParseError):
        print('PPTX 范本无法读取，沿用内置蓝色。')
        return ''
    print('一页汇报范本 · 背景、证据区与细线配色已读取')
    return ':root[data-theme=ocean]{' + ''.join('--'+k+':'+v+';' for k,v in values.items()) + '}'

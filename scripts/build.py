#!/usr/bin/env python3
"""Compile a UTF-8 lesson into one network-independent HTML file. Python 3.9+."""
import argparse
import base64
import html
import json
import re
from pathlib import Path
from datetime import date

from figures import chart
from interface import interface, slide_date
from typeset import placeholder, typeset
from reference import colors, summary_colors
from layouts import choose, check_arrangement, ACADEMIC

ASSETS = Path(__file__).resolve().parents[1] / "assets"
DEFAULT_REFERENCE = ASSETS / "reference" / "项目成果展示.html"
SUMMARY_REFERENCE = ASSETS / "reference" / "一页汇报EI-ENSO.pptx"
THEMES = ("ocean", "pine", "clay", "night")


def fields(obj, allowed):
    if not isinstance(obj, dict):
        raise ValueError("章节、页和内容块都应为对象")
    extra = set(obj) - set(allowed.split())
    if extra:
        raise ValueError("无法识别字段 " + ", ".join(sorted(extra)))


def seq(value, lo, hi, name):
    if not isinstance(value, list) or not lo <= len(value) <= hi:
        raise ValueError(f"{name} 需要 {lo}–{hi} 项，内容多时请拆页或分组")
    return value


def esc(value, limit=180):
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        raise ValueError(f"预期文字或数字，收到 {str(value)[:36]}")
    raw = str(value).strip()
    if not raw or len(raw) > limit:
        raise ValueError(f"请把「{raw[:22]}」控制在 1–{limit} 字符内")
    return html.escape(raw)


def simple(value, limit=180):
    # Only these inline annotations have meaning. Input HTML stays literal.
    s = esc(value, limit)
    s = re.sub(r'\*\*([^*\n]+)\*\*', r'<strong>\1</strong>', s)
    s = re.sub(r'\^\{([^{}]+)\}', r'<sup>\1</sup>', s)
    return re.sub(r'_\{([^{}]+)\}', r'<sub>\1</sub>', s)


INLINE = re.compile(r'\\\((.+?)\\\)')


def rich(value, limit=180):
    esc(value,limit)
    parts = INLINE.split(str(value))
    result = []
    for i, part in enumerate(parts):
        if i%2:
            result.append(placeholder(part))
        elif part:
            if r'\(' in part or r'\)' in part:
                raise ValueError('行内公式括号不配对')
            result.append(simple(part,limit) if part.strip() else ' ')
    return ''.join(result)


def edit(tag, value, limit=180, cls=""):
    text = rich(value,limit)
    attr = 'data-fixed' if '<tex-slot' in text else 'data-edit'
    return f'<{tag} class="{cls}" {attr}>{text}</{tag}>'


def regression(b):
    cols=seq(b['columns'],1,7,'模型列')
    n=len(cols)
    caption = '<caption>'+rich(b['notes'],175)+'</caption>' if b.get('notes') else ''
    out='<table class="estimates">'+caption+'<thead><tr><th scope="col">'+rich(b['outcome'],56)+'</th>'
    out+=''.join(f'<th scope="col">{rich(c,56)}</th>' for c in cols)+'</tr></thead><tbody>'
    for row in seq(b['rows'],1,8,'系数行'):
        seq(row,n+1,n+1,'系数行')
        out+=f'<tr><th scope="row">{rich(row[0],72)}</th>'
        for cell in row[1:]:
            if isinstance(cell,list):
                coeff,se=seq(cell,2,2,'估计值和不确定性')
                out+=f'<td>{esc(coeff,25)}<span>{esc(se,32)}</span></td>'
            elif cell in ('—','未报告','未纳入','不适用'):
                out+=f'<td>{esc(cell)}</td>'
            else:
                raise ValueError('系数格需给出 [估计值, 括号内标准误或区间]，或明确写出未报告状态')
        out+='</tr>'
    out+='</tbody>'
    if b.get('stats'):
        out+='<tfoot>'
        for row in seq(b['stats'],1,8,'统计及设定行'):
            seq(row,n+1,n+1,'统计行')
            out+='<tr><th scope="row">'+rich(row[0],60)+'</th>'
            out+=''.join('<td>'+rich(v,36)+'</td>' for v in row[1:])+'</tr>'
        out+='</tfoot>'
    return out+'</table>'


def visual(spec,root,en=False):
    fields(spec,'type label src alt surface')
    path=(root/spec['src']).resolve()
    if root not in path.parents or not path.is_file():
        raise ValueError("图片应在课件源稿目录或其子目录内")
    mime={".png":"png",".jpg":"jpeg",".jpeg":"jpeg",".webp":"webp",".svg":"svg+xml"}.get(path.suffix.lower())
    if not mime or path.stat().st_size>16*1024**2:
        raise ValueError("请使用不超过 16 MiB 的 PNG、JPEG、WebP 或静态 SVG")
    surface=spec.get('surface','paper')
    if surface not in ('paper','white','dark'):
        raise ValueError('surface 可选 paper、white、dark')
    data=base64.b64encode(path.read_bytes()).decode('ascii')
    alt=esc(spec['alt'],380)
    zoom='Enlarge image' if en else '放大图像'
    return (f'<button type="button" class="visual {surface}" aria-label="{zoom} · {alt}" aria-haspopup="dialog">'
            f'<img src="data:image/{mime};base64,{data}" alt="{alt}"></button>')


def gallery(b,root,en=False):
    items=seq(b['items'],1,4,'图片组')
    grid=b.get('grid',{1:'solo',2:'pair',3:'trio',4:'quad'}[len(items)])
    counts={'solo':1,'pair':2,'stack':2,'trio':3,'feature':3,'quad':4}
    if counts.get(grid)!=len(items):
        raise ValueError('图片数与 grid 不一致，solo 一张、pair 或 stack 两张、trio 或 feature 三张、quad 四张')
    out=f'<div class="plates {grid}">'
    for item in items:
        fields(item,'label src alt surface')
        name=edit('figcaption',item['label'],62 if en else 36) if item.get('label') else ''
        out+='<figure>'+name+visual(item,root,en)+'</figure>'
    return out+'</div>'


def block(b, root, compact=False, en=False):
    kind = b["type"]
    spec = {"flow": "items", "compare": "items", "metrics": "items",
            "formula": "expr text", "text": "text", "table": "headers rows",
            "bars": "items unit", "image": "src alt surface", "gallery": "grid items", "prose": "paragraphs",
            "tex": "latex number text", "defs": "items",
            "regression": "outcome columns rows stats notes",
            "event": "x y points base interval", "line": "x y series"}
    if kind not in spec:
        raise ValueError(f"不支持的内容块 {kind}")
    fields(b, "type label " + spec[kind])
    out = edit("h2", b["label"], 90 if en else 48, "caption") if b.get("label") else ""
    if kind in ("flow", "compare", "metrics"):
        items = seq(b["items"], 2, {"flow": 4, "compare": 3, "metrics": 5}[kind], kind)
        out += '<div class="columns">'
        for x in items:
            a, c = seq(x, 2, 2, "每项")
            title = edit("h3", a, 40)
            body = edit("p", c, 28 if kind == "metrics" else 125)
            out += f'<div class="cell">{title}{body}</div>'
        out += '</div>'
    elif kind == "tex":
        num = f'<span class="eqno">({esc(b["number"],12)})</span>' if b.get("number") is not None else ''
        out += '<div class="equation">'+placeholder(b['latex'],True)+num+'</div>'
        if b.get("text"):
            out+=edit("p",b["text"],210)
    elif kind == "defs":
        out+='<dl>'
        for item in seq(b['items'],1,6,'符号解释'):
            a,c=seq(item,2,2,'符号与说明')
            out+=edit('dt',a,100)+edit('dd',c,165)
        out+='</dl>'
    elif kind == "regression":
        out+=regression(b)
    elif kind in ("event","line"):
        out+=chart(b,compact,en)
    elif kind == "formula":
        out += edit("div", b["expr"], 112, "math")
        if b.get("text"):
            out += edit("p", b["text"], 160)
    elif kind == "text":
        out += edit("p", b["text"], 250)
    elif kind == "table":
        head = seq(b["headers"], 2, 8, "表格列数")
        out += '<table><thead><tr>' + ''.join(edit("th", h, 36) for h in head) + '</tr></thead><tbody>'
        for row in seq(b["rows"], 1, 10, "表格数据行数"):
            seq(row, len(head), len(head), "行内单元格")
            out += '<tr>' + ''.join(edit("th" if i == 0 else "td", v, 60)
                                     for i, v in enumerate(row)) + '</tr>'
        out += '</tbody></table>'
    elif kind == "bars":
        pairs = [seq(x, 2, 2, "每根柱") for x in seq(b["items"], 2, 6, "条形图")]
        if any(type(n) not in (int, float) or not 0 <= n <= 1e16 for _, n in pairs):
            raise ValueError("条形图需要有限非负数，负数请用带零轴的自绘图")
        top = max(n for _, n in pairs) or 1
        unit = esc(b["unit"], 12) if b.get("unit") else ""
        out += '<div class="series">'
        for a, n in pairs:
            out += (f'<div class="row">{edit("span",a,24)}'
                    f'<div class="track"><i style="width:{n/top*100:.6f}%"></i></div>'
                    f'<b>{esc(n)}{unit}</b></div>')
        out += '</div>'
    elif kind == "prose":
        out+=''.join(edit('p',line,260) for line in seq(b['paragraphs'],1,8,'段落'))
    elif kind == "image":
        out+=visual(b,root,en)
    elif kind == "gallery":
        out+=gallery(b,root,en)
    return f'<section class="block {kind}">{out}</section>'


def section_name(name,en=False):
    return '<span class="section-name">' + esc(name,12 if en else 4) + '</span>'


def date_line(value,en=False):
    """A date fixed at build time. An explicit null omits the line."""
    if value is None:
        return ''
    try:
        when = date.fromisoformat(value)
        if value != when.isoformat():
            raise ValueError
    except (TypeError,ValueError):
        raise ValueError('report_date 请用 YYYY-MM-DD 或 null') from None
    label, shown = slide_date(when, en)
    return (f'<div class="report-date"><span>{label}</span>'
            f'<span data-edit>{shown}</span></div>')


def overview(page,root,number,stamp,offset,en=False):
    """One landscape research summary. Each column contains one or more findings."""
    fields(page,'layout title lead label method blocks outlook')
    intro=edit('h1',page['title'],105)
    if page.get('lead'):
        intro+=edit('p',page['lead'],235,'lead')
    method = seq(page['method'],1,3,'方法') if 'method' in page else []
    methods = ''
    if method:
        items = ''.join(edit('div', v, 170, 'method-item') for v in method)
        methods = '<div class="method">' + section_name('Method' if en else '方法',en) + items + '</div>'
    cols=seq(page['blocks'],2,3,'一页汇报的分栏')
    body=''
    n=0
    for col in cols:
        fields(col,'sections')
        body+='<div class="finding-column">'
        for item in seq(col['sections'],1,3,'每栏的发现'):
            fields(item,'title target blocks')
            n+=1
            heading=edit('span',item['title'],80 if en else 48)
            if 'target' in item:
                target=item['target']
                if type(target) is not int or target<1 or target+offset==number:
                    raise ValueError('target 应指向其他页的页码')
                heading=f'<button type="button" class="jump" data-jump="{target+offset}">{heading}</button>'
            body+=(f'<section class="finding"><h2><span class="ordinal" aria-hidden="true">{chr(0x245f+n)}</span>'
                   +heading+'</h2>')
            for part in seq(item['blocks'],1,4,'每项发现的内容'):
                if part['type'] not in ('prose','image','defs','metrics','table','tex','text'):
                    raise ValueError('概览栏内使用 prose、image、defs、metrics、table、tex 或 text。长表和组图可跳转到专题页')
                body+=block(part,root,True,en)
            body+='</section>'
        body+='</div>'
    outlook=('<div class="implication">'+section_name('Discussion' if en else '讨论',en)+edit('p',page['outlook'],180)+'</div>'
             if page.get('outlook') else '')
    return (f'<article data-page="{number}" class="brief" tabindex="-1"><div class="story">'
            '<div class="intro">'+section_name('Context' if en else '背景',en)+'<div>'+intro+'</div>'+stamp+'</div>'
            + methods + '<div class="findings">'+section_name('Findings' if en else '结论',en)+body+'</div>'+outlook+'</div></article>')


def leaf(page, root, number, stamp="", offset=0, en=False):
    layout = choose(page)
    arrangement = check_arrangement(page, layout)
    if layout == 'cover':
        fields(page, 'layout title lead label blocks')
        if page.get('blocks', []) != []:
            raise ValueError('cover 只显示标题与可选导语，含图表或正文请选其他版式')
        heading = edit('h1', page['title'], 105)
        lead = edit('p', page['lead'], 235, 'lead') if page.get('lead') else ''
        return (f'<article data-page="{number}" class="cover" tabindex="-1"><div class="story">'
                f'<div class="intro">{heading}{lead}{stamp}</div></div></article>')
    if layout=='brief':
        return overview(page,root,number,stamp,offset,en)
    fields(page, "label title lead layout blocks aside note bands arrangement")
    has_gallery=any(isinstance(b,dict) and b.get('type')=='gallery' for b in page['blocks'])
    if has_gallery and (len(page['blocks'])!=1 or 'aside' in page or page['blocks'][0].get('label')):
        raise ValueError('gallery 单独占主区。标题放在页面 title，分图短名放在 items')
    if page.get("note"):
        print(f"第 {number} 页的旧 note 不再显示。请将必要的事实、出处并入正文、图例或表头。")
    advanced=any(isinstance(b,dict) and b.get("type") in ACADEMIC for b in page["blocks"])
    if has_gallery and layout == "split":
        raise ValueError("图文左右分栏请用 image，平行多图请用 gallery")
    if layout == 'plate':
        if not has_gallery or page.get('lead'):
            raise ValueError("plate 只显示 gallery，不重复放标题或导语")
    elif layout not in ("wide", "split", "study"):
        raise ValueError("layout 可用 auto、cover、wide、split、study、brief 或 plate")
    if "aside" in page and layout!="study":
        raise ValueError("旁注需要 study 布局")
    if layout=="split" and advanced:
        raise ValueError("学术图表或公式请用 study 配合 aside，保留主图宽度")
    intro = (f'<h1 class="sr">{esc(page["title"],180)}</h1>' if layout=='plate' else edit("h1", page["title"], 105))
    if page.get("lead"):
        intro += edit("p", page["lead"], 235, "lead")
    if stamp:
        intro = intro + stamp if layout == "split" else stamp + intro
    compact="aside" in page
    center=''.join(block(b,root,compact,en) for b in seq(page["blocks"],1,4,"内容块"))
    primary=f'<div class="blocks">{center}</div>'
    if compact:
        others=seq(page["aside"],1,3,"旁注块")
        if any(b["type"] not in ("text","prose","defs","formula","tex","table") for b in others):
            raise ValueError('旁注支持 text、prose、defs、formula、tex、table')
        if any(b['type']=='table' and (len(b['headers'])>4 or len(b['rows'])>6) for b in others):
            raise ValueError('旁栏只放至多 4 列、6 行的小表，长表移到主区')
        sidebar=''.join(block(b,root,True,en) for b in others)
        primary=f'<div class="study-grid">{primary}<aside>{sidebar}</aside></div>'
    if 'bands' in page:
        if layout not in ('wide','study'):
            raise ValueError('分区名 bands 适用于 study 或 wide')
        top,bottom=seq(page['bands'],2,2,'分区名')
        intro=section_name(top,en)+intro
        primary=section_name(bottom,en)+primary
        layout+=' banded'
    if layout.startswith(('wide','study')):
        primary='<div class="evidence">'+primary+'</div>'
    if has_gallery:
        layout += " illustrated"
    if arrangement:
        layout += ' arranged ' + arrangement
    return (f'<article data-page="{number}" class="{layout}" tabindex="-1">'
            f'<div class="story"><div class="intro">{intro}</div>{primary}</div></article>')


def prepare_cover(data,en=False):
    """Keep authored covers. Adding a cover must not retarget source links."""
    chapters = seq(data['chapters'], 1, 7, '章节')
    first = chapters[0]
    entries = seq(first['pages'], 1, 9, '本章页面')
    start = entries[0]
    if 'steps' in start:
        start = seq(start['steps'], 1, 8, '讲解步骤')[0]
    if not isinstance(data.get('cover', True), bool):
        raise ValueError('cover 只可设为 true 或 false')
    if not data.get('cover', True) or choose(start) == 'cover':
        return chapters, False
    labels = {str(p['label']).strip() for p in entries}
    options = ['Cover', 'Title', 'Opening'] if en else ['首页','封面','题目']
    name = next(s for s in options + [f'{options[0]} {i}' for i in range(1,10)] if s not in labels)
    cover = dict(label=name, title=data['title'], layout='cover')
    if data.get('meta'):
        cover['lead'] = data['meta']
    return [dict(first, pages=[cover] + entries)] + chapters[1:], True


def compile_lesson(data, root, reference=None):
    fields(data, "title meta chapters theme report_date density cover lang")
    lang = data.get('lang','zh-CN')
    if lang not in ('en', 'zh', 'zh-CN'):
        raise ValueError('Use lang="en" or lang="zh-CN"')
    en = lang == 'en'
    stamp = date_line(data.get('report_date',date.today().isoformat()),en)
    density = data.get('density')
    if density in ('standard', 'dense'):  # prior explicit presets
        density = 'low' if density == 'standard' else 'medium'
    if density not in ('low','medium'):
        raise ValueError('请先询问用户并等待选择低密度或中密度，再指定 density 为 low 或 medium')
    chapters, inserted = prepare_cover(data,en)
    title = esc(data["title"], 44)
    meta = f'<span class="meta">{esc(data["meta"], 105)}</span>' if data.get("meta") else ""
    theme = data.get("theme", "ocean")
    if theme not in THEMES:
        raise ValueError(f"theme 请选择 {THEMES}")
    number = 0

    def level(nodes, depth=0, prefix="g"):
        nonlocal number
        captions = ["Chapters", "Slides", "Steps"] if en else ["章节", "本章页面", "讲解步骤"]
        tabs, panels, labels = [], [], set()
        for idx, node in enumerate(seq(nodes, 1, [7, 9 + int(inserted and prefix=="g-1"), 8][depth], captions[depth]), 1):
            key = f"{prefix}-{idx}"
            label = esc(node["label"], 34 if en else 26)
            if label in labels:
                raise ValueError(f"同级标签重复 {label}")
            labels.add(label)
            tabs.append(f'<button type="button" id="t{key}" role="tab" aria-controls="{key}" '
                        f'aria-selected="false" tabindex="-1">{label}</button>')
            if depth == 0 or depth == 1 and "steps" in node:
                child = "pages" if depth == 0 else "steps"
                fields(node, "label " + child)
                content = level(node[child], depth + 1, key)
            else:
                number += 1
                try:
                    content = leaf(node, root, number, stamp if number == 1 else "", int(inserted), en)
                except (KeyError, ValueError, TypeError) as error:
                    raise ValueError(f"第 {number} 页「{label}」 {error}") from error
            panels.append(f'<div id="{key}" role="tabpanel" aria-labelledby="t{key}" hidden>{content}</div>')
        mark = f'<div class="brand"><b>{title}</b>{meta}</div>' if not depth else ""
        nav = (f'<div class="rail row{depth}">{mark}'
               f'<nav role="tablist" aria-label="{captions[depth]}">{"".join(tabs)}</nav></div>')
        return nav + '\n'.join(panels)

    body, fonts = typeset(level(chapters))
    for target in re.findall(r'data-jump="([0-9]+)"',body):
        if int(target)>number:
            raise ValueError(f'一页汇报的跳转目标 {target} 超出总页数 {number}')
    design = colors(reference or DEFAULT_REFERENCE) + summary_colors(SUMMARY_REFERENCE)
    tokens = {"TITLE": title, "THEME": theme, "DENSITY": density, "COVER": "on" if data.get("cover",True) else "off", "BODY": body,
              "STYLE": fonts + (ASSETS / "style.css").read_text(encoding="utf-8") + design,
              "SCRIPT": interface((ASSETS / "deck.js").read_text(encoding="utf-8"),en)}
    shell = interface((ASSETS / "shell.html").read_text(encoding="utf-8"),en)
    return re.sub(r"@@([A-Z]+)@@", lambda m: tokens[m[1]], shell), number


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lesson", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--density", choices=("low","medium"), help="按用户已确认的选择补充或覆盖源稿密度")
    parser.add_argument("--reference",type=Path,default=DEFAULT_REFERENCE,help="可替换 HTML 范本，默认同时读取包内 HTML 与 PPTX 设计范本")
    args = parser.parse_args()
    try:
        if args.output.suffix.lower() != ".html" or args.output.resolve() == args.lesson.resolve():
            raise ValueError("请指定独立的 .html 输出文件")
        if args.reference and (args.output.resolve()==args.reference.resolve() or
                               (args.output.exists() and args.output.samefile(args.reference))):
            raise ValueError("输出与范本必须是不同文件")
        data = json.loads(args.lesson.read_text(encoding="utf-8-sig"))
        if args.density:
            data["density"] = args.density
        result, count = compile_lesson(data, args.lesson.resolve().parent,args.reference)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(result, encoding="utf-8")
        print(f"{count} 页 → {args.output}。请运行 check.cjs 核验各页。")
    except (KeyError, TypeError, ValueError, OSError) as e:
        parser.error(str(e))


if __name__ == "__main__":
    main()

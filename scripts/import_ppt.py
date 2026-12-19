#!/usr/bin/env python3
"""Prepare a local, editable lesson draft from PowerPoint. No server, account or macros."""
import argparse
import json
import os
import posixpath
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from urllib.parse import unquote
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape
from layouts import choose, image_placement

# Standard XML parts and relationships. Never treat supplied filenames as output paths.
def kind(e):
    return e.tag.rsplit('}',1)[-1]


def attr(obj,name,default=''):
    return next((v for k,v in obj.attrib.items() if k.endswith('}'+name)),obj.get(name,default))


def links(z,part):
    parent,base=posixpath.split(part)
    rels=posixpath.join(parent,'_rels',base+'.rels')
    if rels not in z.namelist():
        return {}
    out={}
    for rel in ET.fromstring(z.read(rels)):
        target=unquote(rel.get('Target',''))
        if rel.get('TargetMode')=='External' or re.match(r'^[a-zA-Z]+:',target):
            continue
        dst=posixpath.normpath(posixpath.join(parent,target)).lstrip('/')
        if dst in z.namelist():
            out[rel.get('Id')]=dst
    return out


def run(command,env=None):
    r=subprocess.run(command,text=True,capture_output=True,timeout=240,env=env)
    if r.returncode:
        raise ValueError(f'{Path(command[0]).name} 未能转换，请检查文件格式或改用配套 PDF')
    return r.stdout


def tool(name):
    current=shutil.which(name)
    if current:
        return current
    managed=Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/bin/override'/name
    if managed.is_file():
        return str(managed)
    if name=='soffice':
        for exe in ['/Applications/LibreOffice.app/Contents/MacOS/soffice','/Applications/LibreOfficeDev.app/Contents/MacOS/soffice']:
            if Path(exe).is_file():
                return exe
    raise ValueError(f'需要 {name} 处理旧版文件或原页图。可用现有本地演示文稿工具先转换为 PPTX 或 PDF。')


def convert(source,ext,tmp):
    tmp.mkdir(exist_ok=True,parents=True)
    env=os.environ.copy()
    if sys.platform=='darwin':
        fonts=tmp/'fonts.conf'
        dirs=[Path('/System/Library/Fonts'),Path('/Library/Fonts'),Path.home()/'Library/Fonts']
        fonts.write_text('<fontconfig>'+''.join('<dir>'+escape(str(d))+'</dir>' for d in dirs if d.is_dir())+
                         '<cachedir>'+escape(str(tmp/'cache'))+'</cachedir></fontconfig>')
        env['FONTCONFIG_FILE']=str(fonts)
    out=tmp/(source.stem+'.'+ext)
    profile=tmp/'profile'
    (profile/'user').mkdir(parents=True,exist_ok=True)
    (profile/'user/registrymodifications.xcu').write_text(
        '<oor:items xmlns:oor="http://openoffice.org/2001/registry"><item oor:path="/org.openoffice.Office.Common/Security/Scripting">'
        '<prop oor:name="MacroSecurityLevel" oor:op="fuse"><value>3</value></prop></item></oor:items>')
    run([tool('soffice'),'-env:UserInstallation='+profile.as_uri(),'--headless','--norestore','--convert-to',ext,
         '--outdir',str(tmp),str(source)],env)
    if not out.is_file():
        raise ValueError(f'未得到 {ext} 文件，请检查加密、损坏或格式兼容性')
    return out


def paragraphs(e):
    parts=[]
    for p in e.findall('.//{*}p'):
        text=''.join(child.text or '' if kind(child)=='t' else ' ' for child in p.iter()
                     if kind(child) in ('t','br')).strip()
        if text:
            parts.append(text)
    return parts


def position(e):
    geom=e.find('.//{*}xfrm')
    if geom is None:
        return [0]*4
    off,ext=geom.find('{*}off'),geom.find('{*}ext')
    if off is None or ext is None:
        return [0]*4
    return [int(off.get('x','0')),int(off.get('y','0')),int(ext.get('cx','0')),int(ext.get('cy','0'))]


def read_slide(z,part,number,dest):
    slide=ET.fromstring(z.read(part))
    report=dict(number=number,hidden=slide.get('show','1').lower() in ('0','false','off'),
                title='',texts=[],images=[],tables=[],charts=[],review=[])
    if report['hidden']:
        return report
    rel=links(z,part)
    tree=slide.find('.//{*}spTree')
    warn=report['review']
    if tree is None:
        raise ValueError(f'第 {number} 张原页没有可读取的形状树')
    special={'grpSp':'组合图形','cxnSp':'连接线','AlternateContent':'兼容对象','oMath':'公式',
             'oMathPara':'公式','oleObj':'嵌入对象','relIds':'SmartArt','videoFile':'视频',
             'audioFile':'音频','timing':'动画','custGeom':'自定义路径'}
    for el in slide.iter():
        tag=kind(el)
        if tag=='bg' and el.find('./{*}bgPr/{*}solidFill') is None and el.find('./{*}bgPr/{*}noFill') is None:
            warn.append('背景图形')
        if tag in special:
            warn.append(special[tag])
        if tag=='xfrm' and any(el.get(k,'0') not in ('0','false') for k in ('rot','flipH','flipV')):
            warn.append('旋转或翻转')
        if tag=='rPr' and (el.get('baseline','0')!='0' or el.get('strike','noStrike')!='noStrike'):
            warn.append('上下标或删除线')
    for el in tree.iter():
        tag=kind(el)
        if tag=='sp':
            ph=el.find('.//{*}ph')
            role=ph.get('type','body') if ph is not None else 'body'
            if role in ('sldNum','dt','ftr','hdr'):
                continue
            body=el.find('{*}txBody')
            text=paragraphs(body) if body is not None else []
            if text:
                report['texts'].append(dict(role=role,box=position(el),lines=text))
            elif ph is None:
                warn.append('非文字形状')
            geo=el.find('.//{*}prstGeom')
            if geo is not None and geo.get('prst') not in ('rect','roundRect'):
                warn.append('几何形状')
            if el.find('.//{*}blipFill') is not None:
                warn.append('图片填充')
        elif tag=='pic':
            blip=el.find('.//{*}blip')
            file=rel.get(attr(blip,'embed')) if blip is not None else None
            if not file:
                warn.append('外链或缺失图像')
                continue
            suffix=posixpath.splitext(file)[-1].lower()
            src=Path('media')/f'p{number:04d}-{len(report["images"])+1:02d}{suffix if re.fullmatch(r"[.][a-z0-9]{1,6}",suffix) else ".bin"}'
            if suffix not in ('.png','.jpeg','.jpg','.webp') or z.getinfo(file).file_size>16*1024**2:
                warn.append('特殊图片格式或大图')
            else:
                (dest/src).write_bytes(z.read(file))
            prop=el.find('.//{*}cNvPr')
            crop=el.find('.//{*}srcRect')
            if crop is not None and any(v!='0' for v in crop.attrib.values()):
                warn.append('图片裁切')
            report['images'].append(dict(src=src.as_posix() if (dest/src).exists() else None,box=position(el),
                                         alt=prop.get('descr','') if prop is not None else ''))
        elif tag=='graphicFrame':
            table=el.find('.//{*}tbl')
            chart=el.find('.//{*}chart')
            if table is not None:
                cells=[[ ' '.join(paragraphs(td)) for td in tr.findall('{*}tc')] for tr in table.findall('{*}tr')]
                report['tables'].append(cells)
                if any(any(k in td.attrib for k in ('rowSpan','gridSpan','hMerge','vMerge')) for td in table.findall('.//{*}tc')):
                    warn.append('合并表格')
            elif chart is not None:
                report['charts'].append({'box':position(el)})
                if not rel.get(attr(chart,'id')):
                    warn.append('缺失原图表')
                warn.append('内嵌图表')
            else:
                warn.append('复杂图形框')
    texts=report['texts']
    title=next((t for t in texts if t['role'] in ('title','ctrTitle')),None)
    if title is None and texts:
        candidate=min(texts,key=lambda x:(x['box'][1],x['box'][0]))
        if len(candidate['lines'])==1 and len(candidate['lines'][0])<=68:
            title=candidate
    if title:
        title['role']='title'
        report['title']=' '.join(title['lines'])
    report['review']=list(dict.fromkeys(warn))
    return report


def read_deck(source,dest):
    with zipfile.ZipFile(source) as z:
        if sum(e.file_size for e in z.infolist())>2_000_000_000:
            raise ValueError('原稿解压后超过 2 GB，请分章处理')
        rel=links(z,'ppt/presentation.xml')
        root=ET.fromstring(z.read('ppt/presentation.xml'))
        sz=root.find('./{*}sldSz')
        size=[int(sz.get(k,'0')) for k in ('cx','cy')] if sz is not None else [0,0]
        order=root.findall('./{*}sldIdLst/{*}sldId')
        if not order:
            raise ValueError('未识别到原稿的幻灯片顺序')
        sections={sid.get('id'):sec.get('name','') for sec in root.findall('.//{*}section')
                  for sid in sec.findall('./{*}sldIdLst/{*}sldId')}
        slides=[]
        for n,sid in enumerate(order,1):
            slide=read_slide(z,rel[attr(sid,'id')],n,dest)
            if slide['charts']:
                slide['size']=size
            slide['section']=sections.get(sid.get('id'),'')
            slides.append(slide)
        return slides


def native(slide):
    if slide['review']:
        return None
    title=slide['title']
    lines=[line for shape in slide['texts'] if shape['role']!='title' for line in shape['lines']]
    tables=slide['tables']
    images=sorted(slide['images'],key=lambda im:(im['box'][1],im['box'][0]))
    if (not title or len(title)>90 or len(tables)>1 or len(images)>4 or
        (tables and images) or sum(map(len,lines))>430 or len(lines)>8 or
        any(len(line)>260 for line in lines) or
        any(any(token in line for token in (r'\(',r'\)', '**','_{','^{')) for line in [title]+lines)):
        return None
    page={'title':title,'blocks':[]}
    if images:
        if sum(map(len,lines))>150:
            return None
        if lines:
            page['lead']=' '.join(lines)
        items=[dict(src=img['src'],alt=(img['alt'] or f'{title} {i+1}')[:360]) for i,img in enumerate(images)]
        placement=image_placement(images, bool(lines))
        if placement=='split':
            page['blocks'].append(dict(type='image',**items[0]))
        else:
            page['blocks'].append(dict(type='gallery',grid=placement,items=items))
    elif tables:
        rows=tables[0]
        if not 2<=len(rows)<=11 or not 2<=len(rows[0])<=8 or any(len(r)!=len(rows[0]) for r in rows):
            return None
        if any(not val or len(val)>(36 if i==0 else 60) or any(mark in val for mark in (r'\(',r'\)', '**','_{','^{')) for i,row in enumerate(rows) for val in row):
            return None
        if lines:
            if sum(map(len,lines))>150:
                return None
            page['lead']=' '.join(lines)
        page['blocks'].append(dict(type='table',headers=rows[0],rows=rows[1:]))
    elif lines:
        if all(t['role'] in ('title','subTitle') for t in slide['texts']) and len(' '.join(lines)) <= 160:
            page['lead']=' '.join(lines)
        else:
            page['blocks'].append(dict(type='prose',paragraphs=lines))
    page['layout']=choose(page)
    return page


def chart_images(slide,pdf,page,dest):
    """Rasterize existing native charts in place. Never recreate series from a data cache."""
    if slide['review']!=['内嵌图表'] or slide['images'] or slide['tables'] or not 1<=len(slide['charts'])<=4:
        return None
    w,h=slide['size']
    if min(w,h)<=0 or not slide['title']:
        return None
    rects=[]
    for chart in slide['charts']:
        x,y,cx,cy=chart['box']
        if cx<=0 or cy<=0 or x<0 or y<0 or x+cx>w or y+cy>h:
            return None
        # With overlaid annotations the entire slide is safer than an isolated chart.
        for a,b,c,d in rects+[t['box'] for t in slide['texts']]:
            if min(a+c,x+cx)>max(a,x) and min(b+d,y+cy)>max(b,y):
                return None
        rects.append((x,y,cx,cy))
    scale=3200/max(w,h)
    imgs=[]
    for idx,chart in enumerate(slide['charts'],1):
        x,y,cx,cy=chart['box']
        left,top=max(0,int(x*scale)-2),max(0,int(y*scale)-2)
        out=dest/'media'/f'chart-{slide["number"]:04d}-{idx:02d}'
        run([tool('pdftoppm'),'-f',page,'-l',page,'-singlefile','-png','-scale-to','3200',
             '-x',str(left),'-y',str(top),'-W',str(round(cx*scale)+5),'-H',str(round(cy*scale)+5),str(pdf),str(out)])
        src=out.with_suffix('.png')
        if not src.is_file() or src.stat().st_size>16*1024**2:
            return None
        chart['src']=src.relative_to(dest).as_posix()
        imgs.append(dict(src=chart['src'],box=chart['box'],alt=slide['title']+' '+str(idx)))
    draft=native(dict(slide,review=[],images=imgs))
    if draft:
        group = draft["blocks"][0]
        for item in group.get("items", [group]):
            item["surface"]="white"
    return draft


def render(pdf,slides,dest,proof,mode):
    info=run([tool('pdfinfo'),str(pdf)],dict(os.environ,LC_ALL='C'))
    m=re.search(r'^Pages:\s+(\d+)',info,re.M)
    visible=[s for s in slides if not s['hidden']]
    if not m or int(m[1]) not in (len(slides),len(visible)):
        raise ValueError('渲染页数与原稿不匹配，已停止自动配对。请检查隐藏页、讲义版或 PDF 页序')
    for index,slide in enumerate(visible,1):
        if 'page' in slide and not proof:
            continue
        page=str(slide['number'] if int(m[1])==len(slides) else index)
        if mode=='reflow' and slide['charts']:
            if draft:=chart_images(slide,pdf,page,dest):
                slide['page']=draft
                slide['chart_images']=len(slide['charts'])
        out=dest/'media'/f'original-{slide["number"]:04d}'
        run([tool('pdftoppm'),'-f',page,'-l',page,'-singlefile','-png','-scale-to','2200',str(pdf),str(out)])
        src=out.with_suffix('.png')
        if not src.is_file():
            raise ValueError(f'无法渲染原稿第 {page} 页')
        slide['proof']=src.relative_to(dest).as_posix()
        if 'page' not in slide:
            title=(slide['title'] or f'第 {slide["number"]} 页')[:140]
            slide['page']=dict(title=title,layout='plate',blocks=[dict(type='gallery',
                 items=[dict(src=slide['proof'],alt=title,surface='white')])])


def organize(slides,title):
    visible=[s for s in slides if not s['hidden']]
    groups=[]
    cap=max(8,(len(visible)+6)//7)
    if cap>72:
        raise ValueError('超过 504 页，请按讲次分册处理')
    for slide in visible:
        name=slide['section']
        if not groups or groups[-1][0]!=name or len(groups[-1][1])==cap:
            groups.append((name,[]))
        groups[-1][1].append(slide)
    if len(groups)>7:
        groups=[('',visible[i:i+cap]) for i in range(0,len(visible),cap)]
    def unique(raw,seen,n):
        label=' '.join(raw.split())[:8] or str(n)
        if label in seen:
            label=label[:5]+' '+str(n)
        while label in seen:
            label+='·'
        seen.add(label)
        return label
    chapters=[]
    used=set()
    for n,(section,group) in enumerate(groups,1):
        name=unique(section or ('课程' if len(groups)==1 else f'第 {n} 章'),used,n)
        pages=[]
        seen=set()
        for j,slide in enumerate(group):
            page=slide['page']
            slide['layout']=page['layout']
            page['label']=unique(slide['title'],seen,slide['number'])
            slide['leaf']=visible.index(slide)+1
            if len(group)<=9:
                pages.append(page)
            else:
                if j%8==0:
                    pages.append(dict(label=f'{j+1}–{min(j+8,len(group))}',steps=[]))
                pages[-1]['steps'].append(page)
        chapters.append(dict(label=name,pages=pages))
    return dict(title=title,chapters=chapters)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('destination',type=Path,help='新的空工作目录')
    parser.add_argument('--mode',choices=['reflow','preserve'],default='reflow')
    parser.add_argument('--pdf',type=Path,help='已有的同序逐页 PDF，代替自动渲染')
    parser.add_argument('--proof',action='store_true',help='为所有可见页保留对照图')
    parser.add_argument('--density',choices=['low','medium'],help='本次用户确认的密度')
    parser.add_argument('--title',help='简短课程名')
    a=parser.parse_args()
    src,dest=a.source.resolve(),a.destination.resolve()
    if not src.is_file() or src.suffix.lower() not in ('.pptx','.ppt'):
        parser.error('请提供 .pptx 或 .ppt 文件')
    if dest.exists() and (not dest.is_dir() or any(dest.iterdir())):
        parser.error('请使用新目录，避免覆盖已有源稿或图片')
    def save(name,value):
        (dest/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    try:
        (dest/'media').mkdir(parents=True)
        with tempfile.TemporaryDirectory(prefix='lecture-') as tmp:
            tmp=Path(tmp)
            deck=convert(src,'pptx',tmp/'office') if src.suffix.lower()=='.ppt' else src
            slides=read_deck(deck,dest)
            visible=[s for s in slides if not s['hidden']]
            if not visible:
                raise ValueError('没有可见幻灯片')
            for slide in visible:
                page=native(slide) if a.mode=='reflow' else None
                if page is not None:
                    slide['page']=page
                elif not slide['review']:
                    slide['review'].append('原版保留' if a.mode=='preserve' else '原版布局待复核')
            need=sum('page' not in s for s in visible)
            save('inventory.json',[{k:v for k,v in s.items() if k!='page'} for s in slides])
            if need or a.proof:
                pdf=a.pdf.resolve() if a.pdf else convert(deck,'pdf',tmp/'pdf')
                render(pdf,slides,dest,a.proof,a.mode)
            lesson=organize(slides,a.title or src.stem[:15])
            if a.density:
                lesson['density']=a.density
            save('lesson.json',lesson)
            save('inventory.json',[{k:v for k,v in s.items() if k!='page'} for s in slides])
            fixed=sum(s['page']['layout']=='plate' for s in visible)
            charts=sum(s.get('chart_images',0) for s in visible)
            print(f'原稿 {len(slides)} 页，隐藏 {len(slides)-len(visible)}，重排 {len(visible)-fixed}，整页保留 {fixed}，内嵌图表转图片 {charts} 张。请核对 inventory.json 与 lesson.json。')
    except (ET.ParseError, ValueError, KeyError, OSError, zipfile.BadZipFile,subprocess.TimeoutExpired) as e:
        parser.error(str(e))

if __name__=='__main__':
    main()

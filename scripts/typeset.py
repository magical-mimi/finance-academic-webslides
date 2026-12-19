"""Batch typeset display and inline math. All non-formula strings are escaped upstream."""
import base64
import json
import re
import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
VENDOR = HERE.parent / "vendor" / "katex"


def placeholder(tex, display=False):
    if not isinstance(tex,str) or not tex.strip() or len(tex)>3000:
        raise ValueError('每段 LaTeX 需要 1–3000 个字符')
    # Catch accidentally unescaped TeX in JSON, e.g. a form feed for a fraction.
    if any(ord(c)<32 for c in tex):
        raise ValueError('公式含控制字符。请转义 JSON 中的反斜杠，换行使用 aligned 的双反斜杠')
    src = base64.b64encode(tex.strip().encode()).decode()
    return f'<tex-slot data-display="{int(display)}">{src}</tex-slot>'


def typeset(body):
    pattern = re.compile(r'<tex-slot data-display="([01])">([\w+/=]+)</tex-slot>')
    matches = list(pattern.finditer(body))
    if not matches:
        return body,''
    tasks = [(base64.b64decode(m[2]).decode(),m[1]=='1') for m in matches]
    node = shutil.which('node')
    if not node:
        raise ValueError('含 LaTeX 的课件构建需要 Node.js，无需另外安装公式库')
    try:
        result = subprocess.run([node,str(HERE/'math.cjs')],input=json.dumps(tasks),
                                text=True, capture_output=True, timeout=45)
    except subprocess.TimeoutExpired:
        raise ValueError('公式排版超时，请检查宏或拆分公式')
    if result.returncode:
        raise ValueError(result.stderr.strip()[:480])
    rendered = iter(json.loads(result.stdout))
    body = pattern.sub(lambda _:next(rendered), body)
    css = (VENDOR/'katex.min.css').read_text(encoding='utf-8')
    def embed(m):
        data = base64.b64encode((VENDOR/'fonts'/m[1]).read_bytes()).decode()
        return 'src:url(data:font/woff2;base64,'+data+') format("woff2")'
    css = re.sub(r'src:url\(fonts/([\w-]+\.woff2)\)[^}]+',embed,css)
    if 'url(fonts/' in css:
        raise ValueError('KaTeX 字体未正确嵌入')
    notice = (VENDOR/'LICENSE').read_text(encoding='utf-8')
    return body,'/* KaTeX 0.19.1\n'+notice+'*/\n'+css+'\n'

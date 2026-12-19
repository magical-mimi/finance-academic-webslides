"""Theme-aware SVG charts for quantitative teaching. Point and interval values are supplied."""
from math import floor,ceil,isfinite,log10
from html import escape


def label(s, limit):
    if not isinstance(s,str) or not s.strip() or len(s)>limit:
        raise ValueError(f'图例与轴标题需要 1–{limit} 字符，请将长解释放在图注')
    return escape(s.strip())


def num(x):
    if type(x) not in (float,int) or abs(x)>1e15 or not isfinite(x):
        raise ValueError('坐标必须为有限数值，缺失值按格式明确标识')
    return x


def fmt(n):
    return f'{n:.8g}'.replace('-','−') if n else '0'


def scale(values, zero=False, n=5):
    a,b=min(values),max(values)
    if zero:
        a,b=min(a,0),max(b,0)
    if a==b:
        a,b=a-1,b+1
    target=(b-a)/n
    if target<1e-12 or target<1e-9*max(abs(a),abs(b)):
        raise ValueError('轴的数值跨度过小，请改用合适单位或以基准值为原点')
    magnitude=10**floor(log10(target))
    step=next(v*magnitude for v in (1,2,2.5,5,10) if v*magnitude>=target)
    ticks=[i*step for i in range(floor(a/step+1e-9),ceil(b/step-1e-9)+1)]
    return ticks


def chart(b, compact=False, en=False):
    event = b['type']=='event'
    xlab,ylab=label(b['x'],25),label(b['y'],28)
    width=994 if compact else 1448
    height=398
    if event:
        base=num(b['base'])
        if type(base)!=int:
            raise ValueError('事件期为整数')
        data=b['points']
        if not isinstance(data,list) or not 1<=len(data)<=22:
            raise ValueError('单页展示 1–22 个事件期估计，长窗口请分段')
        seen={base}
        ys=[]
        for point in data:
            if not isinstance(point,list) or len(point)!=4 or type(point[0])!=int:
                raise ValueError('事件点应为 [期数, 系数, 下限, 上限]')
            k,c,lo,hi=point
            if k in seen:
                raise ValueError('事件期重复或基期误填了估计值')
            seen.add(num(k))
            if c is None and lo is None and hi is None:
                continue
            if num(lo)>num(hi):
                raise ValueError('区间下限不能超过上限')
            ys.extend([num(c),lo,hi])
        if not ys:
            raise ValueError('事件图缺少实际估计值')
        if max(seen)-min(seen)>(15 if compact else 24):
            raise ValueError('相对期跨度过大，请分段或使用宽版')
        xticks=list(range(min(seen),max(seen)+1))
        yticks=scale(ys,True)
        legend=label(b['interval'],28)
    else:
        series=b['series']
        if not isinstance(series,list) or not 1<=len(series)<=3:
            raise ValueError('同图用 1–3 条曲线')
        xs,ys=[],[]
        for s in series:
            if not isinstance(s,dict) or set(s)!={'name','points'}:
                raise ValueError('每条线需要 name、points')
            label(s['name'],18)
            pts=s['points']
            if not isinstance(pts,list) or not 2<=len(pts)<=500:
                raise ValueError('每条线需要 2–500 个坐标')
            for i,pair in enumerate(pts):
                if not isinstance(pair,list) or len(pair)!=2:
                    raise ValueError('曲线点应为 [横坐标, 纵坐标]')
                x,y=pair
                if i and num(x)<=pts[i-1][0]:
                    raise ValueError('横坐标须严格递增')
                xs.append(num(x))
                if y is not None:
                    ys.append(num(y))
            if not any(a[1] is not None and z[1] is not None for a,z in zip(pts,pts[1:])):
                raise ValueError('每条线至少需要一对可连接的相邻观测')
        xticks=scale(xs,n=6)
        if all(type(x) is int for x in xs) and 1<=max(xs)-min(xs)<=10:
            xticks=list(range(min(xs),max(xs)+1))
        yticks=scale(ys)
    left=max(95,18+15*max(len(fmt(v)) for v in yticks))
    right=width-max(36,9*max(len(fmt(v)) for v in xticks))
    top,bottom=23,318
    a,z=xticks[0]-(.38 if event else 0),xticks[-1]+(.38 if event else 0)
    def X(n):
        return left+(n-a)/(z-a)*(right-left)
    def Y(n):
        return bottom-(n-yticks[0])/(yticks[-1]-yticks[0])*(bottom-top)
    def line(x1,y1,x2,y2,style):
        return f'<line x1="{x1:.3f}" x2="{x2:.3f}" y1="{y1:.3f}" y2="{y2:.3f}" class="{style}"/>'
    def text(x,y,s,at="middle"):
        return f'<text x="{x:.3f}" y="{y:.3f}" text-anchor="{at}">{s}</text>'
    axis = ', horizontal axis: ' if en else '，横轴为'
    pieces=[f'<svg class="plot" viewBox="0 0 {width} {height}" role="img" aria-label="{ylab}{axis}{xlab}">']
    for y in yticks:
        pieces.extend([line(left,Y(y),right,Y(y),'zero' if y==0 else 'gridline'),text(left-16,Y(y)+7,fmt(y),'end')])
    for x in xticks:
        pieces += [line(X(x),bottom,X(x),bottom+7,'tick'),text(X(x),bottom+33,fmt(x))]
    pieces.append(text((left+right)/2,height-6,xlab))
    if event:
        baseline = "Reference period" if en else "基期"
        normalized = "Normalized reference period" if en else "归一化基期"
        if a<0<=z:
            pieces.append(line(X(0),top,X(0),bottom,'origin'))
        pieces.append(f'<circle class="base" cx="{X(base):.3f}" cy="{Y(0):.3f}" r="7"><title>{normalized} {base}</title></circle>')
        for k,c,lo,hi in data:
            if c is None:
                continue
            x,y=X(k),Y(c)
            estimate = f'Period {k}, {c}, interval' if en else f'{k} 期，{c}，区间'
            pieces.extend([f'<g class="estimate"><title>{estimate} [{lo}, {hi}]</title>',
                line(x,Y(lo),x,Y(hi),'ci'),line(x-9,Y(lo),x+9,Y(lo),'ci'),
                line(x-9,Y(hi),x+9,Y(hi),'ci'),
                f'<circle class="dot" cx="{x:.3f}" cy="{y:.3f}" r="7"/></g>'])
        keys=f'<span>{legend}</span><span>○ {baseline} {fmt(base)}</span>'
    else:
        keys=''
        for i,s in enumerate(series):
            keys+=f'<span class="key key{i}">{label(s["name"],18)}</span>'
            commands=[]
            start=True
            for x,y in s['points']:
                if y is None:
                    start=True
                    continue
                commands.append(f'{"M" if start else "L"}{X(x):.3f},{Y(y):.3f}')
                start=False
            pieces.append(f'<path class="curve curve{i}" d="{" ".join(commands)}"/>')
    pieces.append('</svg>')
    return f'<div class="plot-head"><b>{ylab}</b>{keys}</div>'+''.join(pieces)

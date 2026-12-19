"""Pick a layout for a single teaching unit. Never add content or a summary slide."""

ACADEMIC = {'tex', 'event', 'line', 'regression', 'defs'}


def choose(page):
    """Preserve explicit layouts. A summary requires authored columns of findings."""
    requested = page.get('layout', 'auto')
    if requested != 'auto':
        return requested
    if 'arrangement' in page:
        return 'study'
    blocks = page.get('blocks', [])
    if not isinstance(blocks, list) or any(not isinstance(b, dict) for b in blocks):
        raise ValueError('blocks 应是内容块数组')
    if not blocks:
        return 'cover'
    if all('sections' in b for b in blocks):
        return 'brief'
    kinds = [b.get('type') for b in blocks]
    if 'aside' in page or ACADEMIC.intersection(kinds) or 'gallery' in kinds:
        return 'study'
    if kinds == ['image']:
        if 'bands' not in page and page.get('lead') and len(page['lead']) <= 150:
            return 'split'
        return 'study'
    if any(b.get('type') == 'table' and (len(b.get('headers', [])) >= 5 or
           len(b.get('rows', [])) >= 6 or len(blocks) > 2) for b in blocks):
        return 'study'
    return 'wide'


def image_placement(images, has_text):
    """Use the original geometry of intact slide objects, never values in a chart."""
    def ratio(item):
        w, h = item['box'][2:]
        return w / h if w > 0 and h > 0 else None

    n = len(images)
    shape = [ratio(img) for img in images]
    if n == 1:
        return 'split' if has_text and shape[0] and shape[0] <= 1.6 else 'solo'
    if n == 2:
        return 'stack' if all(r and r >= 2.45 for r in shape) else 'pair'
    if n == 3:
        areas = [item['box'][2] * item['box'][3] for item in images]
        if min(areas) > 0 and areas[0] >= 1.8 * max(areas[1:]):
            return 'feature'
        return 'trio'
    return 'quad'


def check_arrangement(page, layout):
    """Validate opt-in arrangements before emitting a class or constructing HTML."""
    if 'arrangement' not in page:
        return ''
    name = page['arrangement']
    if layout != 'study' or 'aside' in page or 'bands' in page:
        raise ValueError('arrangement 仅用于 study，省略 aside 和 bands')
    blocks = page.get('blocks')
    if not isinstance(blocks, list) or any(not isinstance(b, dict) for b in blocks):
        raise ValueError('arrangement 需要 blocks 内容块数组')
    kinds = [b.get('type') for b in blocks]
    content = ('prose', 'tex', 'defs', 'metrics', 'table')
    if name == 'rows':
        if not (2 <= len(blocks) <= 4 and all(
                kind in content and isinstance(b.get('label'), str) and 1 <= len(b['label'].strip()) <= 8
                for kind, b in zip(kinds, blocks))):
            raise ValueError('rows 需要 2–4 个带 1–8 字短标题的文字、公式或短表块')
    elif name == 'figure-right':
        if len(kinds) != 3 or kinds[-1] != 'image' or any(k not in content for k in kinds[:2]):
            raise ValueError('figure-right 依次放两块解读和一幅原图')
    elif name == 'alternating':
        if len(kinds) != 4 or kinds[1:3] != ['image', 'image'] or any(k not in content for k in (kinds[0], kinds[3])):
            raise ValueError('alternating 依次放解读、原图、原图、解读')
    elif name == 'pair-below':
        if len(kinds) != 3 or kinds[0] not in content or kinds[1:] != ['image', 'image']:
            raise ValueError('pair-below 依次放一块解读和两幅原图')
    else:
        raise ValueError('arrangement 可选 rows、figure-right、alternating 或 pair-below')
    return name

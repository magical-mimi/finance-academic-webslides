"""Pick a layout for a single teaching unit. Never add content or a summary slide."""

ACADEMIC = {'tex', 'event', 'line', 'regression', 'defs'}


def choose(page):
    """Preserve explicit layouts. A summary requires authored columns of findings."""
    requested = page.get('layout', 'auto')
    if requested != 'auto':
        return requested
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

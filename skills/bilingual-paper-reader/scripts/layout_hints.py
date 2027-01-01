"""Optional layout hints or page previews. Run in a job directory and verify against source.pdf."""
import argparse
import json
import math
import os
from pathlib import Path
import re
from statistics import median
import tempfile

import pypdfium2 as pdf

CAPTION = re.compile(r'^(Fig(?:ure)?\.?|Table)\s+([A-Z]?\d+[a-z]?|[IVX]+)(?:[.:]|\s+[—–-])', re.I)
REF = re.compile(r'^(?:\d+\.?\s+)?(?:References|Bibliography|Works cited|参考文献)\s*:?$', re.I)
END = re.compile(r'^(?:Appendix|Appendices|Supplementary material|Acknowledg(?:e)?ments|附录)\b', re.I)
MATH = re.compile(r'[=∑∏∫≈≤≥≡∝√]|\([A-Za-z]?\d+(?:\.\d+)*\)\s*$')


def select(spec, count):
    if spec is None:
        return range(1, count + 1)
    chosen = set()
    for part in spec.split(','):
        if not re.fullmatch(r'\d+(?:-\d+)?', part):
            raise ValueError('expected --pages 2,5-8')
        bounds = list(map(int, part.split('-')))
        if not 1 <= bounds[0] <= bounds[-1] <= count:
            raise ValueError(f'bad range {part}, source has {count} pages')
        chosen.update(range(bounds[0], bounds[-1] + 1))
    return sorted(chosen)


def union(boxes):
    x, y, r, b = zip(*boxes)
    return [min(x), min(y), max(r), max(b)]


def extract(page, width, height, flags):
    # Use PDFium indices directly. Unicode string offsets can drift after ligatures.
    x0, _, _, y1 = page.get_bbox()
    tp = page.get_textpage()
    lines, chars, boxes = [], [], []

    def flush():
        value = ''.join(chars).strip()
        if value:
            lines.append(dict(n=len(lines)+1, text=value, box=union(boxes)))
        chars.clear()
        boxes.clear()

    for pos in range(tp.count_chars()):
        code = pdf.raw.FPDFText_GetUnicode(tp, pos)
        if code in (10, 13):
            flush()
            continue
        if not code or code < 32 or 0xd800 <= code <= 0xdfff or code > 0x10ffff:
            flags.add('check_unicode')
            code = 0xfffd
        char = chr(code)
        if char.isspace():
            chars.append(char)
            continue
        l, b, r, t = tp.get_charbox(pos)
        box = [round(v, 2) for v in (l-x0, y1-t, r-x0, y1-b)]
        if not (0 <= box[0] <= box[2] <= width and 0 <= box[1] <= box[3] <= height):
            flags.add('check_clipped_text')
        # PDFium occasionally joins two columns into a single line.
        if boxes and boxes[-1][2] < width/2 < box[0] and box[0]-boxes[-1][2] > 13:
            flush()
            flags.add('split_at_center_gap')
        chars.append(char)
        boxes.append(box)
    flush()
    tp.close()
    return lines


def reading_order(lines, width, flags):
    if any(b['box'][1] < a['box'][1]-6 for a, b in zip(lines, lines[1:])):
        flags.add('vertical_reversal')
    rows = sorted(lines, key=lambda row: row['box'][1])
    mid = width/2
    left = [r for r in rows if r['box'][2] < mid-2]
    right = [r for r in rows if r['box'][0] > mid+2]
    # Count distinct matching baselines, without a quadratic pair search.
    j = pairs = 0
    for row in left:
        y = row['box'][1]
        while j < len(right) and right[j]['box'][1] < y-4:
            j += 1
        if j < len(right) and right[j]['box'][1] <= y+4:
            pairs += 1
            j += 1
    if pairs < 2 or len(left)+len(right) < len(rows)*0.55:
        if pairs:
            flags.add('check_columns_or_table')
        return rows
    flags.add('possible_two_columns_or_table')
    ordered, pending = [], []
    for row in rows:
        x, _, r, _ = row['box']
        if r < mid-2:
            row['col'] = 'left'
            ordered.append(row)
        elif x > mid+2:
            row['col'] = 'right'
            pending.append(row)
        else:
            ordered.extend(pending)
            pending.clear()
            ordered.append(row)
    return ordered + pending


def groups(rows, width):
    typical = median(max(1, r['box'][3]-r['box'][1]) for r in rows)
    group = []
    for row in rows:
        s = row['text']
        x, y, r, b = row['box']
        span = width / (2 if 'col' in row else 1)
        kind = 'p'
        if REF.fullmatch(s):
            kind = 'references'
        elif END.match(s) and len(s) < 90:
            kind = 'check_end'
        elif match := CAPTION.match(s):
            kind = 'table' if match[1].lower() == 'table' else 'figure'
        elif (('→' in s or '∧' in s or re.search(r'[<>]\s*[+-]?\d',s))
              and r-x < span*.82 and len(s.split()) < 15 and x > width*.12):
            kind = 'equation'
        elif (MATH.search(s) and r-x < span*.78 and len(s.split()) < 18
              and len(re.findall(r'[a-zA-Z]{4,}', s)) <= 2 and 'http' not in s.lower()):
            kind = 'equation'
        if group:
            prev = group[-1]
            px, py, pr, pb = prev['box']
            # PDF text can split one displayed rule into operands and operator glyphs.
            if (current=='equation' and row.get('col')==prev.get('col') and
                    0<=y-py<=max(20,typical*2.2) and
                    (kind=='equation' or (len(s)<=3 and not s.isalnum()))):
                group.append(row)
                continue
            if (kind != 'p' or current not in ('p', 'figure', 'table')
                    or row.get('col') != prev.get('col')
                    or y-py < typical*.45 or y-pb > typical*.78
                    or x-px > typical*1.8 or px-x > typical*.95):
                yield current, group
                group = []
        if not group:
            current = kind
        group.append(row)
    if group:
        yield current, group


def nearby(ink, box, column, above):
    """Nearest ink band separated by white space. May include nearby prose."""
    w, h = ink.size
    l = w//2 if column == 'right' else 0
    r = w//2 if column == 'left' else w
    y = math.floor(box[1])-1 if above else math.ceil(box[3])+1
    step = -1 if above else 1
    first = last = None
    while 0 <= y < h:
        if ink.crop((l, y, r, y+1)).getbbox():
            first = y if first is None else first
            last = y
        elif first is not None and abs(last-y) >= 12:
            break
        elif first is None and min(abs(y-box[1]), abs(y-box[3])) > 48:
            break
        y += step
    if first is None or abs(first-last) < 22:
        return None
    top = min(first, last)
    a, b, c, d = ink.crop((l, top, r, max(first, last)+1)).getbbox()
    return [max(l, l+a-2), max(0, top+b-2), min(r, l+c+2), min(h, top+d+2)]


def inspect(page, pg, in_refs):
    w, h = page.get_size()
    result = dict(pg=pg, size=[w, h], flags=[], lines=[], blocks=[], boundaries=[], refs=[])
    flags = set()
    if page.get_rotation():
        result['flags'] = ['rotated_check_original']
        return result, False
    lines = result['lines'] = extract(page, w, h, flags)
    if not lines:
        result['flags'] = ['no_text_check_original']
        return result, False
    ordered = reading_order(lines, w, flags)
    if ordered != lines:
        flags.add('proposed_reorder')
    ink = None
    for kind, rows in groups(ordered, w):
        box = union([r['box'] for r in rows])
        ids = [r['n'] for r in rows]
        text = ' '.join(r['text'] for r in rows)
        if kind in ('references', 'check_end'):
            if kind == 'references' or in_refs:
                result['boundaries'].append(dict(pg=pg, line=ids[0], hint=kind))
            in_refs = kind == 'references'
            kind = 'p'
        elif in_refs and not text.isdigit() and box[3] > h*.065:
            result['refs'].append(dict(pg=pg, text=text, lines=ids, box=box))
            continue
        block = dict(kind=kind, pg=pg, lines=ids, box=box, en=text)
        if kind in ('table', 'figure'):
            if w*h <= 4000000 and ink is None:
                bitmap = page.render(scale=1)
                ink = bitmap.to_pil().convert('L').point(lambda v: 255 if v < 225 else 0)
                bitmap.close()
            crops = {}
            if ink is not None:
                for side in ('above', 'below'):
                    crop = nearby(ink, box, rows[0].get('col'), side == 'above')
                    if crop:
                        crops[side] = [min(v, limit) for v, limit in zip(crop, [w,h,w,h])]
            if crops:
                block['crop'] = next(iter(crops.values()))
                block['crop_options'] = crops
            flags.add('verify_caption_side_and_extent')
        if kind == 'equation':
            x, y, r, b = box
            if 0 <= x < r <= w and 0 <= y < b <= h:
                block.update(en='', crop=[max(0,x-3), max(0,y-4), min(w,r+3), min(h,b+4)])
            flags.add('verify_math_and_number')
        result['blocks'].append(block)
    # A rule inside a chart or table need not be cropped a second time.
    objects=[b['crop'] for b in result['blocks'] if b['kind'] in ('table','figure') and b.get('crop')]
    for b in result['blocks']:
        if b['kind']!='equation':continue
        x,y,r,t=b['box']
        if any(l<=x and a<=y and r<=right and t<=bottom for l,a,right,bottom in objects):
            b['kind']='inside_object'
            b.pop('crop',None)
    if not any(b['kind']=='equation' for b in result['blocks']):
        flags.discard('verify_math_and_number')
    result['flags'] = sorted(flags)
    return result, in_refs


def preview(page, pg, blocks):
    from PIL import ImageDraw
    from render import crop_box

    size = page.get_size()
    scale = min(2, 2400 / max(size))
    bitmap = page.render(scale=scale)
    try:
        image = bitmap.to_pil().convert('RGB')
    finally:
        bitmap.close()
    draw = ImageDraw.Draw(image)
    for i, block in enumerate(blocks, 1):
        if block.get('pg') != pg or 'crop' not in block:
            continue
        label = str(block.get('id') or f'b{i:03d}')
        try:
            x, y, right, bottom = crop_box(block['crop'], size, scale)
        except ValueError as exc:
            raise ValueError(f'page {pg}, {label}: {exc}') from exc
        draw.rectangle((x, y, max(x, right-1), max(y, bottom-1)), outline='red', width=3)
        draw.text((x+2, max(0, y-15)), label, fill='red', stroke_width=2, stroke_fill='white')
    out = Path('previews') / f'page-{pg:04d}.png'
    out.parent.mkdir(exist_ok=True)
    image.save(out)
    return out.as_posix()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pages', help='PDF page numbers, e.g. 2,5-8 (default all)')
    parser.add_argument('--preview', action='store_true',
                        help='Export PNG pages with any layout.json crop boxes instead of extracting hints')
    args = parser.parse_args()
    doc = pdf.PdfDocument('source.pdf')
    try:
        selected = select(args.pages, len(doc))
        if args.preview:
            from reader import read
            layout = read('layout.json') if Path('layout.json').is_file() else {'blocks': []}
            if not isinstance(layout, dict):
                raise ValueError('expected layout.json to be an object')
            blocks = layout.get('blocks')
            if not isinstance(blocks, list) or not all(isinstance(b, dict) for b in blocks):
                raise ValueError('expected layout.json blocks to be a list of objects')
            previews = []
            for pg in selected:
                page = doc[pg-1]
                try:
                    previews.append(preview(page, pg, blocks))
                finally:
                    page.close()
            print(json.dumps(dict(previews=previews)))
            return
        pages = []
        previous, in_refs = 0, False
        for pg in selected:
            page = doc[pg-1]
            result, in_refs = inspect(page, pg, in_refs and previous+1 == pg)
            page.close()
            previous = pg
            pages.append(result)
    except (ValueError, KeyError) as error:
        parser.error(str(error))
    finally:
        doc.close()
    out = Path('layout-hints.json')
    hints = dict(note='Draft only. Verify source.pdf. PDF points from top left. '
                 'Line numbers are 1-based extraction fragments within each page. '
                 'Check columns, overlapping crops, line breaks and reference boundaries.', pages=pages)
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir='.', delete=False) as tmp:
        try:
            json.dump(hints, tmp, ensure_ascii=False, separators=(',', ':'), allow_nan=False)
            tmp.close()
            os.replace(tmp.name, out)
        finally:
            Path(tmp.name).unlink(missing_ok=True)
    print(f'{out}: {len(pages)} pages, {sum(len(p["blocks"]) for p in pages)} block hints, '
          f'{sum(len(p["refs"]) for p in pages)} reference hints. Verify source.pdf.')


if __name__ == '__main__':
    main()

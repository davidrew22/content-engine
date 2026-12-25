"""Read public YouTube scrub previews only. Preview timestamps are approximate."""
import base64
import io
import json
import re
from urllib.parse import urlsplit
from urllib.request import Request

from PIL import Image, ImageDraw

if __package__:
    from .discover import fetch
else:
    from discover import fetch


def _spec(row):
    match = re.fullmatch(r'https://www\.youtube\.com/shorts/([\w-]{11})', row['url'], re.ASCII)
    if not match:
        raise ValueError('Expected a canonical YouTube Shorts link.')
    vid = match[1]
    req = Request('https://www.youtube.com/watch?v=' + vid,
                  headers={'User-Agent': 'Mozilla/5.0', 'Accept-Language': 'en-US'})
    with fetch(req, timeout=12) as res:
        page = res.read(8_000_000).decode('utf-8', 'replace')
    marker = 'var ytInitialPlayerResponse = '
    if marker not in page:
        raise ValueError('Public video details unavailable.')
    data = json.JSONDecoder().raw_decode(page.partition(marker)[2])[0]
    details = data.get('videoDetails', {})
    if (data.get('playabilityStatus', {}).get('status') != 'OK'
            or details.get('videoId') != vid or not row.get('account')
            or details.get('channelId') != row['account']):
        raise ValueError('Unable to verify a public Short for this channel.')
    duration = int(details['lengthSeconds'])
    if not 0 < duration <= 181:
        raise ValueError('Expected a Short of at most three minutes.')
    specs = data.get('storyboards', {}).get('playerStoryboardSpecRenderer', {}).get('spec', '').split('|')
    levels = []
    for level, raw in enumerate(specs[1:]):
        fields = raw.split('#')
        if len(fields) < 8:
            continue
        try:
            w, h, n, cols, lines, ms = map(int, fields[:6])
        except ValueError:
            continue
        if (min(w, h, n, cols, lines) <= 0 or ms < 0 or n > 10_000
                or w*h*cols*lines > 24_000_000 or n > cols*lines*24):
            continue
        # A zero interval indicates uniformly spaced previews over the whole clip.
        seconds = ms/1000 or duration/n
        template = specs[0].replace('$L', str(level)).replace('$N', fields[6]) + '&sigh=' + fields[7]
        levels.append((w, h, n, cols, lines, seconds, template))
    if not levels:
        raise ValueError('No public storyboard available.')
    return vid, duration, levels


def _read(vid, duration, level):
    w, h, n, cols, lines, seconds, template = level
    # Player estimates and grid padding sometimes include an extra end cell.
    indices = [i for i in range(n) if i*seconds < duration]
    if len(indices) > 150:
        indices = [round(i*(len(indices)-1)/149) for i in range(150)]
    samples = []
    tile_id = None
    for index in indices:
        sheet, cell = divmod(index, cols*lines)
        if tile_id != sheet:
            url = template.replace('$M', str(sheet))
            parts = urlsplit(url)
            if (parts.scheme != 'https' or not re.fullmatch(r'[a-z0-9.-]+\.ytimg\.com', parts.netloc)
                    or not parts.path.startswith('/sb/'+vid+'/') or not parts.path.endswith('.jpg')):
                raise ValueError('Invalid YouTube preview address.')
            with fetch(url, timeout=10) as res:
                tile = Image.open(io.BytesIO(res.read(4_000_000)), formats=['JPEG'])
            if tile.width != w*cols or tile.height > h*lines:
                raise ValueError('Unexpected dimensions for YouTube preview sheet.')
            tile_id = sheet
        x, y = cell % cols * w, cell // cols * h
        if y+h > tile.height:
            raise ValueError('Incomplete YouTube preview sheet.')
        frame = tile.crop((x, y, x+w, y+h)).convert('RGB')
        frame.thumbnail((180, 320), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        frame.save(buf, 'JPEG', quality=92, subsampling=0)
        thumb = 'data:image/jpeg;base64,' + base64.b64encode(buf.getvalue()).decode('ascii')
        samples.append(dict(t=round(index*seconds, 4), thumb=thumb))
    return dict(duration=duration, frames=len(samples), interval=seconds, samples=samples,
                method='storyboard')


def analyze(row):
    """Use the densest storyboard and add a sharper track when available."""
    vid, duration, levels = _spec(row)
    dense = min(levels, key=lambda x: (x[5], -x[0]*x[1]))
    result = _read(vid, duration, dense)
    sharp = max(levels, key=lambda x: (x[0]*x[1], -x[5]))
    if sharp[0]*sharp[1] > dense[0]*dense[1]:
        try:
            result['detail'] = _read(vid, duration, sharp)['samples']
        except (OSError, RuntimeError, ValueError):
            # The secondary preview track can expire independently.
            pass
    return result


def contact_sheet(result, path):
    """Write an indexed sheet of the existing public samples for human inspection."""
    frames = result['samples']
    columns = 10 if len(frames) > 70 else 7
    width, height = 120, 208 if columns == 7 else 96
    board = Image.new('RGB', (width*columns, height*((len(frames)+columns-1)//columns)), '#10141C')
    labels = ImageDraw.Draw(board)
    for i, sample in enumerate(frames):
        image = Image.open(io.BytesIO(base64.b64decode(sample['thumb'].split(',')[1])))
        scale = min((width-4)/image.width, (height-22)/image.height)
        image = image.resize((round(image.width*scale), round(image.height*scale)))
        x, y = (i % columns)*width, (i//columns)*height
        labels.text((x+4, y+2), f"{i+1}   ~{sample['t']:.2f}s", fill='#E0E7EB')
        board.paste(image, (x + (width-image.width)//2, y+20))
    board.save(path)

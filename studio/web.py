"""Finds wallpapers on wallhaven.cc. Nothing is asked before the user opens that part of the page."""
import json
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from .colours import to_rgb
from .library import Item

SEARCH = 'https://wallhaven.cc/api/v1/search'
TOPICS = {'': 'الأشهر هالشهر', 'linux': 'لينكس', 'cyberpunk': 'سايبربانك', 'minimalism': 'بسيطة', 'space': 'فضاء', 'mountains': 'جبال', 'forest': 'غابة',
          'cityscape': 'مدن', 'night': 'ليل', 'pixel art': 'بكسل', 'abstract': 'تجريد', 'anime': 'أنمي', 'cars': 'سيارات', 'code': 'كود'}
# The site can only search for these colours.
COLOURS = ('660000 990000 cc0000 cc3333 ea4c88 993399 663399 333399 0066cc 0099cc 66cccc 77cc33 669900 336600 666600 999900 cccc33 ffff00 '
           'ffcc33 ff9900 ff6600 cc6633 996633 663300').split()


class WebProblem(Exception):
    """The message is shown to the user."""


def fetch(link, limit):
    if urllib.parse.urlparse(link).scheme != 'https':
        raise WebProblem('الرابط مو آمن، فما فتحته.')
    try:
        with urllib.request.urlopen(urllib.request.Request(link, headers={'User-Agent': 'msb-studio'}), timeout=20) as answer:
            data = answer.read(limit + 1)
    except urllib.error.HTTPError as error:
        raise WebProblem('الموقع عم يقول استنى شوي. جرّب بعد دقيقة.' if error.code == 429 else f'الموقع رد بخطأ {error.code}.') from error
    except (urllib.error.URLError, TimeoutError) as error:
        raise WebProblem('ما قدرت أوصل للموقع. تأكد من النت.') from error
    if len(data) > limit:
        raise WebProblem('الملف أكبر من المتوقع، فوقفت.')
    return data


def nearest(colour):
    wanted = to_rgb(colour)
    return min(COLOURS, key=lambda known: sum((a - b) ** 2 for a, b in zip(wanted, to_rgb('#' + known))))


def search_link(words='', page=1, colour=''):
    """Only pictures that are safe for everybody, wide enough for a laptop."""
    query = {'q': words.strip()[:80], 'page': page, 'purity': '100', 'categories': '110', 'atleast': '1920x1080', 'ratios': 'landscape'}
    query |= {'sorting': 'favorites'} if query['q'] or colour else {'sorting': 'toplist', 'topRange': '1M'}
    if colour:
        query['colors'] = nearest(colour)
    return f'{SEARCH}?{urllib.parse.urlencode(query)}'


def search(words='', page=1, colour=''):
    """Returns (items, whether there are more)."""
    try:
        answer = json.loads(fetch(search_link(words, page, colour), 2_000_000))
        found = []
        for picture in answer['data']:
            name = Path(urllib.parse.urlparse(picture['path']).path).name
            size = picture['file_size'] / 1e6
            if picture.get('purity') == 'sfw' and name:
                found.append(Item('wallpapers', name, f'{picture["resolution"]} · {size:.1f} ميغا', Path(name), True,
                                  {'web': picture['path'], 'small': picture['thumbs']['large'], 'page': picture['url']}))
        return found, page < int(answer['meta']['last_page'])
    except (ValueError, KeyError, TypeError) as error:
        raise WebProblem('الموقع غيّر طريقة جوابه، وما فهمته.') from error

"""The wallpaper search, with a made-up answer in the format that wallhaven documents."""
import io
import json
import unittest
from unittest import mock
from urllib.parse import parse_qs, urlparse

from PIL import Image

from studio import apply, previews, web

PICTURE = {'id': 'abc123', 'url': 'https://wallhaven.cc/w/abc123', 'purity': 'sfw', 'resolution': '3840x2160', 'file_size': 2_100_000,
           'path': 'https://w.wallhaven.cc/full/ab/wallhaven-abc123.png', 'thumbs': {'large': 'https://th.wallhaven.cc/lg/ab/abc123.jpg'}}


class Answer(io.BytesIO):
    def __init__(self, data, url):
        super().__init__(data)
        self.url, self.headers = url, {}


def site(*pictures):
    image = io.BytesIO()
    Image.new('RGB', (640, 360), '#335577').save(image, 'PNG')

    def urlopen(request, timeout):
        answer = json.dumps({'data': pictures, 'meta': {'last_page': 3}}).encode() if '/api/' in request.full_url else image.getvalue()
        return Answer(answer, request.full_url)
    return mock.patch('urllib.request.urlopen', urlopen)


class Search(unittest.TestCase):
    def test_only_safe_pictures_are_asked_for(self):
        query = parse_qs(urlparse(web.search_link('linux & x', 2, '#7aa2f7')).query)
        self.assertEqual((query['q'], query['page'], query['purity']), (['linux & x'], ['2'], ['100']))
        self.assertIn(query['colors'][0], web.COLOURS)

    def test_search_preview_and_use(self):
        with site(PICTURE, {**PICTURE, 'purity': 'nsfw'}):
            found, more = web.search('linux')
            self.assertEqual([item.name for item in found], ['wallhaven-abc123.png'])
            self.assertTrue(more)
            with Image.open(previews.picture_for(found[0])) as small:
                self.assertEqual(small.size, (previews.W, previews.H))
            apply.wallpaper(found[0])
        self.assertEqual(apply.in_use('wallpapers'), 'wallhaven-abc123.png')

    def test_strange_answers_become_messages(self):
        with site({'nothing': 1}), self.assertRaises(web.WebProblem):
            web.search('x')
        with self.assertRaises(web.WebProblem):
            web.fetch('file:///etc/passwd', 100)

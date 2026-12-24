from django.test import SimpleTestCase

from courses.models import Video
from courses.video import parse_video


class VideoTests(SimpleTestCase):
    def test_addresses(self):
        youtube = 'https://www.youtube-nocookie.com/embed/aqz-KE-bpKQ'
        cases = {
            'https://www.youtube.com/watch?v=aqz-KE-bpKQ&t=3': ('embed', youtube),
            'https://youtu.be/aqz-KE-bpKQ': ('embed', youtube),
            'https://m.youtube.com/shorts/aqz-KE-bpKQ': ('embed', youtube),
            'https://vimeo.com/76979871': ('embed', 'https://player.vimeo.com/video/76979871'),
            'https://cdn.example.com/a.MP4?x=1': ('file', 'https://cdn.example.com/a.MP4?x=1'),
            'https://example.com/talk': ('link', 'https://example.com/talk'),
            'https://www.youtube.com/watch?v="><script>': (
                'link',
                'https://www.youtube.com/watch?v="><script>',
            ),
            'javascript:alert(1)': ('link', ''),
        }
        for url, expected in cases.items():
            with self.subTest(url=url):
                video = parse_video(url)
                self.assertEqual((video.kind, video.url), expected)

    def test_unknown_address_is_escaped_when_rendered(self):
        html = Video(title='x', url='https://a.example/"><script>alert(1)</script>').render()
        self.assertNotIn('<script>', html)

"""Turn a video address into something a lesson can play."""

import re
from dataclasses import dataclass
from urllib.parse import parse_qs, urlsplit

YOUTUBE_ID = re.compile(r'^[\w-]{11}$')


@dataclass(frozen=True)
class Video:
    kind: str  # 'embed', 'file' or 'link'
    url: str


def parse_video(url):
    parts = urlsplit(url)
    host = (parts.hostname or '').removeprefix('www.').removeprefix('m.')
    path = [piece for piece in parts.path.split('/') if piece]

    video_id = None
    if host == 'youtu.be' and path:
        video_id = path[0]
    elif host in ('youtube.com', 'youtube-nocookie.com', 'music.youtube.com'):
        if path == ['watch']:
            video_id = parse_qs(parts.query).get('v', [''])[0]
        elif len(path) > 1 and path[0] in ('embed', 'shorts', 'live', 'v'):
            video_id = path[1]
    if video_id and YOUTUBE_ID.match(video_id):
        return Video('embed', f'https://www.youtube-nocookie.com/embed/{video_id}')

    if host in ('vimeo.com', 'player.vimeo.com'):
        for piece in path:
            if piece.isdigit():
                return Video('embed', f'https://player.vimeo.com/video/{piece}')

    if parts.scheme in ('http', 'https'):
        if parts.path.lower().endswith(('.mp4', '.webm', '.ogv')):
            return Video('file', url)
        return Video('link', url)
    return Video('link', '')

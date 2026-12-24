"""Draw a notebook cover for a course.

Covers are drawn from the course address, so each one is different, always the
same for the same course, and needs no uploaded picture.
"""

import hashlib
import random

# Cloth colours: background, light tone, dark tone, accent.
CLOTHS = [
    ('#b93d2c', '#d9604a', '#8f2a1c', '#f4c9a8'),
    ('#1f6650', '#35866c', '#134838', '#e9d58f'),
    ('#2b4cb3', '#4c6dd3', '#1b3380', '#f0c8c2'),
    ('#74375f', '#955080', '#522342', '#f1d18a'),
    ('#1c6b78', '#33899a', '#104c56', '#f3d9b8'),
    ('#b8741a', '#d4943c', '#8c540c', '#fbeac4'),
]
COLUMNS, ROWS, CELL = 4, 5, 60


def _quarter(x, y, turn, fill):
    corner = [(x, y), (x + CELL, y), (x + CELL, y + CELL), (x, y + CELL)]
    centre, start, end = corner[turn], corner[(turn + 1) % 4], corner[(turn - 1) % 4]
    return (
        f'<path d="M{centre[0]} {centre[1]}L{start[0]} {start[1]}'
        f'A{CELL} {CELL} 0 0 1 {end[0]} {end[1]}Z" fill="{fill}"/>'
    )


def _half(x, y, turn, fill):
    middle = CELL / 2
    return (
        f'<path d="M{x} {y}h{CELL}a{middle} {middle} 0 0 1 -{CELL} 0Z" fill="{fill}" '
        f'transform="rotate({90 * turn} {x + middle} {y + middle})"/>'
    )


def _triangle(x, y, turn, fill):
    middle = CELL / 2
    return (
        f'<path d="M{x} {y}h{CELL}v{CELL}Z" fill="{fill}" '
        f'transform="rotate({90 * turn} {x + middle} {y + middle})"/>'
    )


def _dot(x, y, turn, fill):
    return f'<circle cx="{x + CELL / 2}" cy="{y + CELL / 2}" r="{CELL / 4}" fill="{fill}"/>'


def _rules(x, y, turn, fill):
    lines = ''.join(f'M{x} {y + offset}h{CELL}' for offset in (7.5, 22.5, 37.5, 52.5))
    middle = CELL / 2
    return (
        f'<path d="{lines}" stroke="{fill}" stroke-width="7.5" '
        f'transform="rotate({90 * turn} {x + middle} {y + middle})"/>'
    )


SHAPES = [_quarter, _half, _triangle, _dot, _rules]


def cloth_for(subject_id):
    return CLOTHS[(subject_id or 0) % len(CLOTHS)]


def draw_cover(seed, subject_id):
    """Return the cover as SVG markup built only from numbers and fixed colours."""
    digest = hashlib.sha256(seed.encode()).digest()
    pick = random.Random(digest)  # noqa: S311 - decoration, not security
    base, light, dark, accent = cloth_for(subject_id)
    shapes = pick.sample(SHAPES, 2)
    parts = [f'<rect width="{COLUMNS * CELL}" height="{ROWS * CELL}" fill="{base}"/>']
    for row in range(ROWS):
        for column in range(COLUMNS):
            x, y = column * CELL, row * CELL
            if pick.random() < 0.35:
                parts.append(f'<path d="M{x} {y}h{CELL}v{CELL}h-{CELL}Z" fill="{dark}"/>')
            shape = pick.choice(shapes)
            fill = pick.choices((light, dark, accent), (5, 3, 2))[0]
            parts.append(shape(x, y, pick.randrange(4), fill))
    return (
        f'<svg class="cover-art" viewBox="0 0 {COLUMNS * CELL} {ROWS * CELL}" '
        f'preserveAspectRatio="xMidYMid slice" aria-hidden="true" focusable="false">'
        f'{"".join(parts)}</svg>'
    )

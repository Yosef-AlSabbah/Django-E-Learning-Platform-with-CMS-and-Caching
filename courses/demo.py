"""The courses created by ``manage.py seed_demo``. All text is original."""

SUBJECTS = [
    ('Astronomy', 'astronomy'),
    ('Drawing', 'drawing'),
    ('Mathematics', 'mathematics'),
    ('Music', 'music'),
    ('Physics', 'physics'),
    ('Programming', 'programming'),
]

INSTRUCTORS = [
    ('demo-instructor', 'Amal', 'Haddad'),
    ('demo-tomas', 'Tomás', 'Rivera'),
    ('demo-ines', 'Inès', 'Laurent'),
]

STUDENTS = [
    ('demo-student', 'Noor', 'Saleh'),
    ('demo-kofi', 'Kofi', 'Mensah'),
    ('demo-mei', 'Mei', 'Tanaka'),
    ('demo-lucas', 'Lucas', 'Pereira'),
    ('demo-freya', 'Freya', 'Olsen'),
]

COURSES = [
    {
        'subject': 'drawing',
        'owner': 'demo-ines',
        'title': 'Draw what you see',
        'slug': 'draw-what-you-see',
        'overview': (
            'Drawing is mostly looking. This course trains your eye first and your hand second, '
            'with short exercises you can do at a kitchen table.\n\nYou need a pencil, plain '
            'paper and ten minutes a day.'
        ),
        'modules': [
            ('Lines and edges', 'Slow down and follow the shape.', [
                ('text', 'Contour drawing', (
                    'Pick a simple object: a mug, a shoe, your other hand. Put the pencil on the '
                    'paper and let your eye travel along the edge **as slowly as an ant would '
                    'walk it**. Move the pencil at the same speed.\n\n- Look at the object, not '
                    'at the paper.\n- Do not lift the pencil.\n- Do not erase.\n\nThe result '
                    'will look odd. That is fine: you are training attention, not making a '
                    'picture.'
                )),
            ]),
            ('Light and shadow', 'Give flat shapes weight.', [
                ('image', 'Five values from paper to pencil', 'values'),
                ('text', 'Squint first', (
                    'Half close your eyes until detail disappears. What remains is a few large '
                    'patches of light and dark. Draw those patches before anything else.\n\n'
                    '1. Leave the lightest areas as bare paper.\n2. Shade every other area '
                    'lightly.\n3. Go over the darkest areas again.'
                )),
            ]),
        ],
    },
    {
        'subject': 'mathematics',
        'owner': 'demo-instructor',
        'title': 'Fractions without fear',
        'slug': 'fractions-without-fear',
        'overview': (
            'If fractions stopped making sense at some point, start again here. We draw every '
            'idea before we write it, so the rules explain themselves.'
        ),
        'modules': [
            ('What a fraction says', 'Parts of the same whole.', [
                ('image', 'Three quarters, drawn as bars', 'fractions'),
                ('text', 'Two numbers, two jobs', (
                    'In **3/4** the bottom number says how many equal parts make the whole. The '
                    'top number says how many of them you have.\n\nThe parts must be *equal*. A '
                    'cake cut into one large and three tiny pieces is not cut into quarters.'
                )),
            ]),
            ('Same size, different name', 'Why 1/2 and 2/4 are equal.', [
                ('text', 'Cut every part again', (
                    'Cut each half of a cake in two. You now have four pieces, and your half has '
                    'become two of them. Nothing was added, so **1/2 = 2/4**.\n\n'
                    '| Start | Cut each part in | Result |\n|---|---|---|\n'
                    '| 1/2 | 2 | 2/4 |\n| 1/2 | 3 | 3/6 |\n| 2/3 | 4 | 8/12 |'
                )),
            ]),
            ('Adding fractions', 'First agree on the size of the parts.', [
                ('text', 'A shared denominator', (
                    'You cannot count halves and thirds together, just as you cannot add metres '
                    'to feet. Cut both into sixths first:\n\n'
                    '> 1/2 + 1/3 = 3/6 + 2/6 = 5/6'
                )),
                ('file', 'Practice sheet', 'fractions-practice.txt'),
            ]),
        ],
    },
    {
        'subject': 'physics',
        'owner': 'demo-tomas',
        'title': 'Physics in the kitchen',
        'slug': 'physics-in-the-kitchen',
        'overview': (
            'Boiling, freezing, floating and spinning: a kitchen is a laboratory that also makes '
            'soup. Each module starts with something you can try today.'
        ),
        'modules': [
            ('Why ice floats', 'Density, with a glass of water.', [
                ('text', 'Try this', (
                    'Fill a glass to the brim and add one ice cube. Wait until it melts. Does the '
                    'glass overflow?\n\nIt does not. Floating ice pushes aside exactly its own '
                    'weight of water, and when it melts it becomes that same weight of water.'
                )),
            ]),
            ('Heat on the move', 'Three ways a pan gets hot.', [
                ('text', 'Conduction, convection, radiation', (
                    '- **Conduction**: heat passes through things that touch, like a spoon left '
                    'in soup.\n- **Convection**: hot liquid or air rises and carries heat with '
                    'it.\n- **Radiation**: heat crosses empty space, like the warmth from a '
                    'grill.'
                )),
            ]),
        ],
    },
    {
        'subject': 'music',
        'owner': 'demo-ines',
        'title': 'How a song is built',
        'slug': 'how-a-song-is-built',
        'overview': (
            'Take songs apart and hear how rhythm, chords and melody hold each other up. No '
            'instrument and no notation needed, only a pair of ears.'
        ),
        'modules': [
            ('Find the beat', 'Tap first, count later.', [
                ('text', 'Strong and weak beats', (
                    'Play any song you know and tap your foot. Some taps feel heavier. Count '
                    '**one** on each heavy tap and keep counting until the next one.\n\nMost '
                    'pop songs reach four. A waltz reaches three.'
                )),
            ]),
            ('Tension and rest', 'What chords do to a listener.', [
                ('image', 'Notes three and four steps apart make a chord', 'keyboard'),
                ('text', 'Home and away', (
                    'One chord in a song feels like *home*. The others lead away from it and '
                    'make you want to return. Stop a song just before the last chord and you '
                    'will hear how strong that pull is.'
                )),
            ]),
        ],
    },
    {
        'subject': 'programming',
        'owner': 'demo-instructor',
        'title': 'Python from the first line',
        'slug': 'python-from-the-first-line',
        'overview': (
            'Write your first program, understand every line of it, and finish with a small tool '
            'that does something useful.\n\nFor complete beginners. You need a computer with '
            'Python installed.'
        ),
        'modules': [
            ('Say something', 'Run a program and change it.', [
                ('text', 'Your first program', (
                    'Save this as `hello.py` and run it with `python hello.py`:\n\n'
                    '```python\nname = input("What is your name? ")\nprint(f"Hello, {name}!")\n'
                    '```\n\nThe first line asks a question and remembers the answer under the '
                    'name `name`. The second line puts that answer into a greeting.\n\n'
                    '# Now change it\n\nMake the program ask for a favourite colour as well, and '
                    'mention it in the greeting.'
                )),
                ('file', 'The finished program', 'hello.py'),
            ]),
            ('Make decisions', 'Let the program choose.', [
                ('text', 'If, elif, else', (
                    'Python reads these from top to bottom and runs the first block that is '
                    'true:\n\n```python\nminutes = int(input("Minutes until the bus? "))\n\n'
                    'if minutes < 3:\n    print("Run!")\nelif minutes < 10:\n'
                    '    print("Walk now.")\nelse:\n    print("Finish your tea.")\n```\n\n'
                    'The spaces at the start of a line matter. They show which lines belong '
                    'together.'
                )),
            ]),
            ('Repeat yourself', 'Loops do the boring part.', [
                ('text', 'For every item in a list', (
                    '```python\nshopping = ["bread", "olives", "tea"]\n\n'
                    'for item in shopping:\n    print("Buy", item)\n```\n\n'
                    'Add a fourth item to the list and run it again. You did not have to touch '
                    'the loop.'
                )),
                ('video', 'Watch a video lesson', 'https://www.youtube.com/watch?v=aqz-KE-bpKQ'),
            ]),
        ],
    },
    {
        'subject': 'astronomy',
        'owner': 'demo-tomas',
        'title': 'Reading the night sky',
        'slug': 'reading-the-night-sky',
        'overview': (
            'Go outside, look up, and know what you are looking at. This course needs no '
            'telescope and works from a city balcony.'
        ),
        'modules': [
            ('The Moon, night by night', 'Phases and why they happen.', [
                ('image', 'The Moon across one month', 'moon'),
                ('text', 'Half of the Moon is always lit', (
                    'The Sun lights one half of the Moon at all times. What changes is **how much '
                    'of that half faces us** as the Moon travels around the Earth.\n\nWatch it '
                    'for a week at the same hour. It will stand further east every evening, and '
                    'a little fuller or thinner.'
                )),
            ]),
            ('Stars or planets?', 'Two quick tests.', [
                ('text', 'Twinkle and movement', (
                    '1. **Does it twinkle?** Stars do. Planets usually shine steadily.\n'
                    '2. **Does it wander?** Note its place among its neighbours, then look again '
                    'in a week. Stars keep their pattern, and planets move through it.'
                )),
            ]),
        ],
    },
]  # fmt: skip

FILES = {
    'hello.py': (
        'name = input("What is your name? ")\n'
        'colour = input("What is your favourite colour? ")\n'
        'print(f"Hello, {name}! {colour} suits you.")\n'
    ),
    'fractions-practice.txt': (
        'Fractions without fear: practice\n\n1. 1/4 + 1/2\n2. 2/3 + 1/6\n3. 3/5 + 1/4\n\n'
        'Answers: 3/4, 5/6, 17/20\n'
    ),
}

QUIZZES = {
    'python-from-the-first-line': [
        (
            'Say something',
            'Check your first steps',
            [
                (
                    'What does input() give back to your program?',
                    'input() waits for the person and returns what they typed as text.',
                    [
                        ('What the person typed', True),
                        ('The name of the file', False),
                        ('Always a number', False),
                    ],
                ),
                (
                    'Which lines print Hello?',
                    'Python accepts single and double quotes, as long as both ends match.',
                    [
                        ('print("Hello")', True),
                        ("print('Hello')", True),
                        ('print(Hello)', False),
                        ('Print "Hello"', False),
                    ],
                ),
                (
                    'What runs a program saved as hello.py?',
                    '',
                    [('python hello.py', True), ('open hello', False), ('hello.exe', False)],
                ),
            ],
        ),
    ],
    'fractions-without-fear': [
        (
            'Adding fractions',
            'Add them up',
            [
                (
                    'What is 1/2 + 1/4?',
                    'Cut the half into quarters first: 2/4 + 1/4 = 3/4.',
                    [('2/6', False), ('3/4', True), ('1/6', False)],
                ),
                (
                    'Which fractions equal 1/2?',
                    'Top and bottom were multiplied by the same number.',
                    [('2/4', True), ('3/6', True), ('2/3', False)],
                ),
            ],
        ),
    ],
    'reading-the-night-sky': [
        (
            'Stars or planets?',
            'Star or planet?',
            [
                (
                    'A bright point shines steadily and has moved since last week. What is it?',
                    'Planets shine steadily and wander.',
                    [('A star', False), ('A planet', True)],
                ),
            ],
        ),
    ],
}

# Which part of a course the student account has finished.
PROGRESS = {
    'physics-in-the-kitchen': 1,
    'python-from-the-first-line': 0.4,
    'how-a-song-is-built': 0.3,
}

CHAT = {
    'python-from-the-first-line': [
        ('demo-kofi', 'My program says "Hello, !" when I just press Enter. Is that a bug?'),
        ('demo-instructor', 'Good find. An empty answer is still an answer to Python. The next '
                            'module shows how to check for it.'),
        ('demo-student', 'I used if name == "" and it works'),
        ('demo-mei', 'Nice. I am going to add that to mine too.'),
    ],
}  # fmt: skip


ANNOUNCEMENTS = {
    'python-from-the-first-line': [
        ('Live question hour on Thursday', 'Bring one program that does **not** work. We will find '
         'out why together, in the class chat at 18:00.'),
    ],
    'how-a-song-is-built': [
        ('New listening list', 'Three short songs to practise with. Count the bars before you read '
         'the answer.'),
    ],
}  # fmt: skip

REVIEWS = {
    'python-from-the-first-line': [
        ('demo-kofi', 5, 'Short lessons, and every one ends with something that runs.'),
        ('demo-mei', 4, 'Clear and friendly. I would like more exercises on loops.'),
    ],
    'physics-in-the-kitchen': [
        ('demo-student', 5, 'I will never look at a kettle the same way again.'),
        ('demo-mei', 5, ''),
    ],
    'how-a-song-is-built': [('demo-kofi', 4, 'Good examples. Bring headphones.')],
}


def draw(name):
    """Draw one of the lesson pictures and return a Pillow image."""
    from PIL import Image, ImageDraw

    ink, paper, red, blue, yellow = '#18213d', '#fffdf6', '#d8434e', '#2340c8', '#ffe680'
    image = Image.new('RGB', (1200, 520), paper)
    pen = ImageDraw.Draw(image)
    if name == 'moon':
        pen.rectangle((0, 0, 1200, 520), fill='#101a33')
        for step in range(7):
            x, y, radius = 130 + step * 157, 260, 62
            pen.ellipse((x - radius, y - radius, x + radius, y + radius), fill='#2b3a63')
            # Paint the lit part one row at a time.
            phase = (step + 1) / 8  # 0 is new, 0.5 is full
            for row in range(-radius, radius + 1):
                half = (radius**2 - row**2) ** 0.5
                edge = half * (1 - 4 * phase if phase <= 0.5 else 4 * phase - 3)
                line = (x + edge, x + half) if phase <= 0.5 else (x - half, x - edge)
                pen.line((line[0], y + row, line[1], y + row), fill='#f7f1d5')
    elif name == 'fractions':
        for index, parts in enumerate((1, 2, 4, 8)):
            top = 60 + index * 108
            width = 1040 / parts
            for part in range(parts):
                filled = part < parts * 3 / 4 and parts >= 4
                box = (80 + part * width, top, 80 + (part + 1) * width, top + 78)
                pen.rectangle(box, fill=yellow if filled else '#ffffff', outline=ink, width=5)
    elif name == 'keyboard':
        for key in range(10):
            fill = yellow if key in (0, 2, 4) else '#ffffff'
            pen.rectangle(
                (100 + key * 100, 70, 200 + key * 100, 450), fill=fill, outline=ink, width=5
            )
            if key in (0, 2, 4):
                pen.ellipse((130 + key * 100, 370, 170 + key * 100, 410), fill=red)
        for key in (0, 1, 3, 4, 5, 7, 8):
            pen.rectangle((170 + key * 100, 70, 230 + key * 100, 300), fill=ink)
    else:
        for step in range(5):
            shade = 245 - step * 52
            pen.rectangle(
                (80 + step * 210, 110, 270 + step * 210, 410),
                fill=(shade, shade, shade),
                outline=blue,
                width=4,
            )
    return image

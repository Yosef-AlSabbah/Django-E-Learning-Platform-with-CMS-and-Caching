<div align="center">

# Django e-learning platform

**A free, open source site for teaching and learning.**<br>
Write courses, quiz your students, talk to the class, and hand out certificates, on your own server.

[![CI](https://github.com/Yosef-AlSabbah/django-elearning/actions/workflows/ci.yml/badge.svg)](https://github.com/Yosef-AlSabbah/django-elearning/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/Yosef-AlSabbah/django-elearning?color=2340c8)](https://github.com/Yosef-AlSabbah/django-elearning/releases)
[![Python 3.12 to 3.14](https://img.shields.io/badge/python-3.12_to_3.14-2340c8.svg)](#quick-start)
[![Django 5.2 LTS](https://img.shields.io/badge/django-5.2_LTS-1f6b52.svg)](https://www.djangoproject.com/)
[![Licence: MIT](https://img.shields.io/badge/licence-MIT-2340c8.svg)](LICENSE)

[Tour](#tour) · [Quick start](#quick-start) · [Configuration](#configuration) · [Architecture](#architecture) · [API](#api) · [Deployment](#deployment) · [Contributing](#contributing)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/home-dark.webp">
  <img src="docs/screenshots/home-light.webp" alt="The home page: a large headline next to three illustrated course covers">
</picture>

</div>

- **Complete.** Courses, quizzes, progress, live chat, announcements, reviews and certificates work together from the start.
- **Yours.** It runs on your own computer or server, with no paid service and no code or fonts from other servers.
- **Light.** Ordinary HTML and a little plain JavaScript. There is no front-end framework and nothing to build.
- **For everyone.** English and Arabic, light and dark, phone and desktop, mouse and keyboard.

Try it with example courses in a few minutes: [quick start](#quick-start).

## Tour

From the home page to a certificate:

<div align="center">
<img src="docs/screenshots/tour.gif" width="800" alt="A tour in eight steps: the home page, the catalogue, a course, a lesson, a quiz, its result, the class chat and a certificate">
</div>

### Find a course

Search by topic, title or instructor, pick a subject, or sort by rating. The site draws a cover for every course, so none looks empty.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/catalogue-dark.webp">
  <img src="docs/screenshots/catalogue-light.webp" alt="The catalogue: a search field, subjects and illustrated course covers with ratings">
</picture>

### Learn at your own pace

Lessons hold text, code, pictures, videos and files. Every course remembers where you stopped and shows how much is done.

<table>
<tr>
<td width="50%" valign="top">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/lesson-dark.webp">
  <img src="docs/screenshots/lesson-light.webp" alt="A lesson with text and code, next to the list of modules and the progress">
</picture>
<br><b>A lesson</b>, with the way through the course beside it
</td>
<td width="50%" valign="top">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/my-learning-dark.webp">
  <img src="docs/screenshots/my-learning-light.webp" alt="The start page of a student: news from the courses and the course to continue">
</picture>
<br><b>My learning</b>, with news and the course to continue
</td>
</tr>
</table>

### Practise, ask, finish

Quizzes grade themselves and explain the answers once you pass. Every course has a live chat. At the end there is a certificate with a public link, ready to print.

<table>
<tr>
<td width="50%" valign="top">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/quiz-dark.webp">
  <img src="docs/screenshots/quiz-light.webp" alt="A quiz with questions that have one or several right answers">
</picture>
<br><b>A quiz</b>, with one or several right answers
</td>
<td width="50%" valign="top">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/result-dark.webp">
  <img src="docs/screenshots/result-light.webp" alt="The result of a quiz: 100 percent, passed, with an explanation of each answer">
</picture>
<br><b>The result</b>, with explanations
</td>
</tr>
</table>
<table>
<tr>
<td width="50%" valign="top">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/chat-dark.webp">
  <img src="docs/screenshots/chat-light.webp" alt="The live chat of a class">
</picture>
<br><b>Class chat</b>, live and with its history
</td>
<td width="50%" valign="top">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/certificate-dark.webp">
  <img src="docs/screenshots/certificate-light.webp" alt="A certificate with the name of the student, the course, the instructor and a link to check it">
</picture>
<br><b>A certificate</b> that anyone can check
</td>
</tr>
</table>

### Teach

Build a course from modules, and reorder everything by dragging or with the keyboard. Work on a draft until it is ready. Then follow the progress of every student, post announcements and moderate the chat.

<table>
<tr>
<td width="50%" valign="top">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/teaching-dark.webp">
  <img src="docs/screenshots/teaching-light.webp" alt="The page of a module for its instructor, with lessons, quizzes and buttons to add more">
</picture>
<br><b>A course in the making</b>
</td>
<td width="50%" valign="top">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/students-dark.webp">
  <img src="docs/screenshots/students-light.webp" alt="The students of a course with their progress, the average and the rating">
</picture>
<br><b>The class</b> and its progress
</td>
</tr>
</table>

### On a phone, and in Arabic

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/phones-dark.webp">
  <img src="docs/screenshots/phones-light.webp" alt="Four phone screens: the home page, my learning, a lesson and the class chat">
</picture>

Arabic is a full translation with a layout that runs from right to left. Visitors get the language of their browser and can switch at the bottom of each page.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/arabic-dark.webp">
  <img src="docs/screenshots/arabic-light.webp" alt="The home page in Arabic, read from right to left">
</picture>

## Quick start

You need [Python](https://www.python.org/downloads/) 3.12 or newer and Git.

```bash
git clone https://github.com/Yosef-AlSabbah/django-elearning.git
cd django-elearning
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env           # Windows: copy .env.example .env
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Open <http://127.0.0.1:8000> and sign in with one of the demo accounts:

| Account | Password | Can |
|---|---|---|
| `demo-instructor` | `learn-together` | write courses, see students, moderate the chat |
| `demo-student` | `learn-together` | take courses, chat, earn certificates |

`seed_demo` adds example courses and these accounts. Their password is public, so the command only runs with `DEBUG=True`. For an empty site, leave it out and create your own administrator with `python manage.py createsuperuser`.

### With Docker

This starts the site with PostgreSQL and Redis:

```bash
docker compose up --build --detach --wait
docker compose exec web python manage.py seed_demo
```

### Who can teach

People in the **Instructors** group. Add them in the administration at `/admin/`, or set `INSTRUCTOR_SELF_SIGNUP=True` to let everyone become an instructor from their account page. Subjects are also added in the administration.

## Configuration

Settings come from environment variables or a `.env` file. [`.env.example`](.env.example) lists them with examples.

| Variable | Default | Meaning |
|---|---|---|
| `SECRET_KEY` | none | Required when `DEBUG` is off. A long random text. |
| `DEBUG` | `False` | Only for local work |
| `ALLOWED_HOSTS` | none | Host names of the site, separated by commas |
| `CSRF_TRUSTED_ORIGINS` | none | Full addresses, such as `https://learn.example.com` |
| `DATABASE_URL` | SQLite | For PostgreSQL: `postgres://user:password@host:5432/name` |
| `DATABASE_POOL_SIZE` | `10` | Connections each process keeps open to PostgreSQL |
| `REDIS_URL` | none | Cache and chat for several processes. One process works without it. |
| `HTTPS` | `False` | Secure cookies, and a redirect from HTTP |
| `BEHIND_PROXY` | `False` | Trust `X-Forwarded-Proto`, and the last address in `X-Forwarded-For`, from the proxy |
| `HSTS_SECONDS` | `0` | How long browsers must insist on HTTPS |
| `EMAIL_URL` | server log | Mail server for password resets, such as `smtp+tls://user:password@host:587` |
| `DEFAULT_FROM_EMAIL` | `webmaster@localhost` | Sender of those messages |
| `INSTRUCTOR_SELF_SIGNUP` | `False` | Let everyone create courses |
| `SITE_NAME` | `Educa` | Name shown on the site and on certificates |
| `TIME_ZONE` | `UTC` | For example `Asia/Gaza` |
| `MAX_IMAGE_UPLOAD_MB`, `MAX_FILE_UPLOAD_MB` | `5`, `50` | Upload limits |
| `MEDIA_ROOT` | `media` | Folder for uploads |
| `LOG_LEVEL` | `WARNING` | Amount of detail in the log |

## Architecture

The project is one Django site. It serves pages and the chat's WebSocket through [Daphne](https://github.com/django/daphne). Pages are ordinary HTML with a little plain JavaScript, so there is nothing to build.

```mermaid
flowchart LR
    B([Browser]) -->|pages, chat| D
    A([Apps and scripts]) -->|REST API| D
    subgraph site [One Django site]
        D[Daphne] --> C[courses]
        D --> S[students]
        D --> Q[quizzes]
        D --> H[chat]
        D --> M[community]
        D --> U[accounts]
    end
    site --> DB[(SQLite or PostgreSQL)]
    site -.->|only for several processes| R[(Redis)]
    site --> F[/Uploads/]
```

| Folder | Responsible for |
|---|---|
| `educa` | Settings, addresses, page compression |
| `courses` | Subjects, courses, modules, lessons, the instructor area, the REST API, styles and scripts |
| `students` | Enrolment, progress, bookmarks, certificates |
| `quizzes` | Questions, attempts and grading |
| `chat` | Class chat over WebSockets, with its history |
| `community` | Reviews, announcements, the overview of students |
| `accounts` | Sign-in protection, the account page, the Instructors group |

How some parts work:

- **Lessons.** `Content` puts an item into a module and gives it a position. The item is a `Text`, `Image`, `Video` or `File`, connected with a generic relation, so a new kind of lesson needs no change to modules.
- **Access.** Everything inside a course asks `Course.can_access()`. Uploaded files are not public: a view checks the visitor first, then sends the file.
- **Cache.** Catalogue data is cached under a version number. Saving a subject, course, module or review raises the number, so visitors see changes at once.
- **Covers.** `courses/covers.py` draws each cover as an SVG from the course and its subject.

## API

The API covers the catalogue, enrolment, lessons and progress. Interactive documentation is at `/api/docs/`, and the OpenAPI schema at `/api/schema/`.

```bash
curl http://127.0.0.1:8000/api/courses/
```

For anything that belongs to a person, ask for a token first:

```bash
curl -d "username=demo-student" -d "password=learn-together" http://127.0.0.1:8000/api/auth/token/
```

Then send it with each request:

```bash
curl -H "Authorization: Token YOUR_TOKEN" http://127.0.0.1:8000/api/courses/joined/
```

[`api_examples/enroll_all.py`](api_examples/enroll_all.py) is a small complete program. People can cancel their token on their account page.

## Testing

```bash
pip install -r requirements-dev.txt
python manage.py test --parallel
```

The tests need neither Redis nor an internet connection. GitHub Actions runs them on Python 3.12, 3.13 and 3.14, and on PostgreSQL. It also checks style, migrations and translations, and starts the Docker image. CodeQL, a dependency review and pip-audit look for security problems on every pull request and once a week.

## Deployment

The image runs on any server with Docker. Build it, and make a secret key:

```bash
docker build -t educa .
```

```bash
openssl rand -hex 32
```

Then start it with your own values:

```bash
docker run -d --name educa --restart unless-stopped \
  -p 127.0.0.1:8000:8000 -v educa-data:/data \
  -e SECRET_KEY=YOUR_SECRET_KEY \
  -e ALLOWED_HOSTS=learn.example.com \
  -e CSRF_TRUSTED_ORIGINS=https://learn.example.com \
  -e DATABASE_URL=sqlite:////data/db.sqlite3 \
  -e HTTPS=True -e BEHIND_PROXY=True \
  educa
```

1. Keep the secret key and use the same one next time. A new key signs everyone out.
2. Put a web server with a certificate in front, such as Caddy or nginx. It must set `X-Forwarded-Proto` itself, replacing any value sent by visitors, add the visitor's address to `X-Forwarded-For`, and pass on WebSocket connections under `/ws/`. Caddy does all of this on its own; nginx needs a line for each.
3. Create an administrator: `docker exec -it educa python manage.py createsuperuser`.
4. Set `EMAIL_URL`, or people cannot reset their password.
5. Back up the database and the `/data` volume, which holds the uploads.

SQLite suits a small site. For a busy one, set `DATABASE_URL` to PostgreSQL. To run more than one process, also set `REDIS_URL`, which shares the chat and the cache between them. The container applies migrations when it starts.

Do not use `compose.yaml` on a public server as it is: it runs in debug mode with a known database password.

## Roadmap

Not built yet, and good places to help:

- Smaller versions of large pictures, made on upload
- Announcements by e-mail
- Blocking a removed student from joining again
- Deleting your own account and downloading your data
- Uploading your own course cover
- More languages ([how to translate](CONTRIBUTING.md#translate))
- Course files that can be exported and imported

[Suggest something else](https://github.com/Yosef-AlSabbah/django-elearning/issues/new?template=feature.yml).

## Contributing

Bug reports, translations, design, documentation and code are welcome. [CONTRIBUTING.md](CONTRIBUTING.md) explains how to start, and [SUPPORT.md](SUPPORT.md) where to ask. Please report security problems privately, as described in [SECURITY.md](SECURITY.md).

## Acknowledgements

This project began as the "Educa" e-learning project from the book [*Django 5 By Example*](https://github.com/PacktPublishing/Django-5-by-example) by Antonio Melé (Packt Publishing, 2024). The structure of its courses, content and chat, and parts of its code, come from there. Thank you for an excellent teacher.

The typefaces are Besley, Atkinson Hyperlegible and Readex Pro. [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) has the notices for all of these.

## Licence

[MIT](LICENSE) © Yousef M. Y. AlSabbah

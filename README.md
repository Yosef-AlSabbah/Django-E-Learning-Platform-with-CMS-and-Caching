# Django e-learning platform

[![CI](https://github.com/Yosef-AlSabbah/Django-E-Learning-Platform-with-CMS-and-Caching/actions/workflows/ci.yml/badge.svg)](https://github.com/Yosef-AlSabbah/Django-E-Learning-Platform-with-CMS-and-Caching/actions/workflows/ci.yml)
[![Licence: MIT](https://img.shields.io/badge/licence-MIT-2340c8.svg)](LICENSE)

A free, open source site for teaching and learning. Instructors write courses with text, pictures, videos, files and quizzes. Students work through them at their own pace, talk to their class, and earn a certificate. You run it on your own computer or server, with no paid service.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/readme-dark.webp">
  <img src="docs/screenshots/readme-light.webp" alt="The home page: a large headline and three illustrated course covers">
</picture>

[Features](#features) · [Quick start](#quick-start) · [Configuration](#configuration) · [Architecture](#architecture) · [API](#api) · [Testing](#testing) · [Deployment](#deployment) · [Roadmap](#roadmap) · [Contributing](#contributing)

## Features

**For students**

- A course catalogue with search, subjects, ratings and generated covers
- Lessons that open where you stopped, with progress for every course
- Quizzes that grade themselves and explain the answers once you pass
- A live chat, announcements and reviews in every course
- Certificates with a public link, ready to print

**For instructors**

- Courses made of modules, with text in Markdown, pictures, YouTube, Vimeo or uploaded videos, and files
- Reordering by dragging, or with buttons and the keyboard
- Drafts, so nobody sees a course before it is ready
- An overview of each student's progress and quiz results
- Chat moderation

**For everyone**

- Light and dark themes, on phones and desktops
- English and Arabic, including right-to-left layouts
- Use by keyboard and with reduced motion. An automated accessibility check covers the main pages in both themes.
- Small, quick pages: no front-end framework, and no code or fonts from other servers

| | |
|---|---|
| ![A lesson with text and code, in both themes and on a phone](docs/screenshots/lesson.webp) **Lesson** | ![A course page with its modules and reviews](docs/screenshots/course.webp) **Course page** |
| ![A quiz with several kinds of question](docs/screenshots/quiz.webp) **Quiz** | ![The class chat](docs/screenshots/chat.webp) **Class chat** |
| ![The instructor's view of a module, with its lessons and quiz](docs/screenshots/teaching.webp) **Teaching** | ![The site in Arabic, read from right to left](docs/screenshots/arabic.webp) **Arabic** |

## Quick start

You need [Python](https://www.python.org/downloads/) 3.12 or newer and Git.

```bash
git clone https://github.com/Yosef-AlSabbah/Django-E-Learning-Platform-with-CMS-and-Caching.git
cd Django-E-Learning-Platform-with-CMS-and-Caching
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

[Suggest something else](https://github.com/Yosef-AlSabbah/Django-E-Learning-Platform-with-CMS-and-Caching/issues/new?template=feature.yml).

## Contributing

Bug reports, translations, design, documentation and code are welcome. [CONTRIBUTING.md](CONTRIBUTING.md) explains how to start, and [SUPPORT.md](SUPPORT.md) where to ask. Please report security problems privately, as described in [SECURITY.md](SECURITY.md).

## Acknowledgements

This project began as the "Educa" e-learning project from the book [*Django 5 By Example*](https://github.com/PacktPublishing/Django-5-by-example) by Antonio Melé (Packt Publishing, 2024). The structure of its courses, content and chat, and parts of its code, come from there. Thank you for an excellent teacher.

The typefaces are Besley, Atkinson Hyperlegible and Readex Pro. [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) has the notices for all of these.

## Licence

[MIT](LICENSE) © Yousef M. Y. AlSabbah

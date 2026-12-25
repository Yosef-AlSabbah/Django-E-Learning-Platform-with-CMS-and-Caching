# Changelog

Changes that people who use or run the platform will notice. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## Unreleased

## 1.0.0 - 2026-12-25

### Added

- The site in Arabic, right to left. Visitors get their browser's language and can switch in the footer.
- A fuller home page with a question to try, the way through a course, and the subjects.
- **My learning** starts with the course and module you opened last.
- Password reset by e-mail, password change and an account page.
- Names and e-mail addresses at sign-up.
- An "Instructors" group with the right permissions, and an optional button to become an instructor.
- API: tokens, joined courses, progress, marking lessons as done, file downloads and documentation at `/api/docs/`.
- Ten wrong passwords in ten minutes pause sign-in for that name and address, on the site, the admin and the API.
- Ratings and reviews, and courses ordered by rating.
- Announcements for a class, shown on the students' start page.
- A page for each course with its students, their progress and its rating. Instructors can remove a student.
- Chat: remove messages, load earlier ones, and catch up after a lost connection.
- Quizzes with automatic grading, attempt limits and results for instructors. They count towards progress and certificates.
- Lesson progress, and courses that open where you left off.
- Certificates with a public link to check them, ready to print.
- Draft and published courses. Existing courses stay published.
- Course search, ordering and pages in the catalogue.
- Leaving a course without losing progress.
- A new interface with light and dark themes, for desktop and phone, with generated course covers.
- Lesson text in Markdown.
- `seed_demo`, which fills a local site with example courses and accounts.
- Settings from environment variables, PostgreSQL support, a Docker image and a Compose stack.
- Tests, continuous integration and contributor guides.

### Changed

- Faster pages: compressed HTML, fewer database queries on lesson pages and in the API, a PostgreSQL connection pool, and images the browser can reuse.
- Pages no longer jump while fonts and pictures load.
- Python 3.12 or newer and Django 5.2 LTS are required.
- `DEBUG` is off by default. Copy `.env.example` to `.env` for local work.
- Redis is optional when a single process serves the site.
- Uploads are limited in type and size, and open only for people in the course.
- Deleting a course also deletes its chat messages.

### Fixed

- Sign-up, subject pages, course content, reordering, deletion and the API contents endpoint.
- Lessons of courses whose modules share a name no longer mix.
- New and changed courses appear in the catalogue at once.

### Security

- A Content-Security-Policy: pages only run scripts from the site itself.
- Switching off an account closes its chats at once. Any change of password signs apps out.
- Behind a proxy, wrong passwords are counted for each visitor's own address.
- People who left the Instructors group can no longer post announcements.
- One password-reset message to the same account every two minutes.
- CodeQL, dependency review and pip-audit run on every pull request.
- Production refuses to start with the secret key published in the git history.
- Instructor pages, chat connections and uploaded files check who is asking.
- Chat messages can no longer run scripts in other people's browsers.

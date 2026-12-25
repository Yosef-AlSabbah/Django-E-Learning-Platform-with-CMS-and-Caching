# Contributing

Thank you for helping. Bug reports, translations, documentation, design and code are all welcome.

## Before you start

- For a small fix, open a pull request directly.
- For a new feature or a change in behaviour, [open an issue](https://github.com/Yosef-AlSabbah/Django-E-Learning-Platform-with-CMS-and-Caching/issues/new/choose) first, so we can agree on the approach before you spend time on it.
- Never report a security problem in a public issue. Follow [SECURITY.md](SECURITY.md).
- Everyone here follows the [code of conduct](CODE_OF_CONDUCT.md).

| You want to | Do this |
|---|---|
| Report something broken | Open a [bug report](https://github.com/Yosef-AlSabbah/Django-E-Learning-Platform-with-CMS-and-Caching/issues/new?template=bug.yml) |
| Suggest a feature | Open a [feature request](https://github.com/Yosef-AlSabbah/Django-E-Learning-Platform-with-CMS-and-Caching/issues/new?template=feature.yml) |
| Ask how something works | See [SUPPORT.md](SUPPORT.md) |
| Fix a bug | Write a test that fails, then make it pass |
| Change the look | Attach screenshots: desktop and phone, light and dark |
| Report a vulnerability | Follow [SECURITY.md](SECURITY.md) |

## Set up

You need Python 3.12 or newer. Redis and PostgreSQL are optional.

```bash
git clone https://github.com/Yosef-AlSabbah/Django-E-Learning-Platform-with-CMS-and-Caching.git
cd Django-E-Learning-Platform-with-CMS-and-Caching
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env           # Windows: copy .env.example .env
python manage.py migrate
python manage.py runserver
```

Then install the hooks, which check formatting on every commit:

```bash
pre-commit install
```

## Check before you push

```bash
ruff check .
ruff format --check .
python manage.py makemigrations --check --dry-run
python manage.py test --parallel
```

CI runs the same checks, repeats the tests on PostgreSQL and several Python versions, and builds the Docker image.

## Testing

- Every change in behaviour comes with a test. Tests live in the `tests` folder of each app.
- `courses/tests/factories.py` has helpers for users, courses, modules and content. Use them instead of fixtures.
- Test through the page, API or socket a person would use, and include who must **not** have access.
- Tests must pass without Redis or an internet connection.

## Rules of the code

- **Check access on the server.** Instructor views filter by owner. Anything inside a course goes through `Course.can_access()`.
- **Never trust text from people.** Let templates escape it. In JavaScript use `textContent`, not `innerHTML`.
- **Keep existing data and addresses working.** Add migrations; do not edit ones that are already on `main`.
- **Refresh the cache.** Catalogue data goes through `courses/caching.py`, and changes to it must invalidate it.
- **No front-end build.** Styles and scripts are plain files, and no page loads code from another server.
- **Design for everyone.** Pages work with a keyboard, in both themes, on a phone, and in right-to-left languages. Use logical CSS properties such as `margin-inline-start`.
- **Make text translatable** with `{% translate %}` or `gettext`.
- **Think before adding a package.** Say in the pull request why it is worth maintaining.

## Translate

The site speaks English and Arabic. To add or improve a language you need [GNU gettext](https://www.gnu.org/software/gettext/):

```bash
python manage.py makemessages -l fr --no-obsolete --add-location file
```

1. Fill in `locale/fr/LC_MESSAGES/django.po`. Tools such as Poedit help.
2. Add a new language to `LANGUAGES` in `educa/settings.py`.
3. Run `python manage.py compilemessages` and commit both the `.po` and the `.mo` file, so the site works without gettext.
4. Open a few pages in the language, also on a phone.

When you change a text, run `makemessages` for each language too. Texts without a translation appear in English.

## Pull requests

- Keep each pull request to one subject, and explain what changes for the person using the site.
- Add a line under "Unreleased" in [CHANGELOG.md](CHANGELOG.md) when users will notice the change.

## Licence of contributions

The project uses the [MIT licence](LICENSE). By contributing, you agree that your work is published under the same licence. There is no contributor licence agreement to sign. Only submit work you have the right to share.

import os
import subprocess
import sys
from html.parser import HTMLParser

from django.conf import settings
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from .checks import redis_check


class ProductionSettingsTests(SimpleTestCase):
    def start(self, **variables):
        """Load the settings in a fresh process, ignoring any local .env values."""
        return subprocess.run(
            [sys.executable, 'manage.py', 'check'],
            cwd=settings.BASE_DIR,
            env={**os.environ, 'DEBUG': 'False', 'SECRET_KEY': '', **variables},
            capture_output=True,
            text=True,
            check=False,
        )

    def test_production_needs_its_own_secret_key(self):
        for key in ('', settings.PUBLIC_SECRET_KEY):
            result = self.start(SECRET_KEY=key)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('Set SECRET_KEY', result.stderr)
        self.assertEqual(self.start(SECRET_KEY='x' * 50).returncode, 0)

    @override_settings(REDIS_URL='')
    def test_missing_redis_is_reported_before_deployment(self):
        self.assertEqual(redis_check(None)[0].id, 'educa.W001')


class InlineScripts(HTMLParser):
    """Collects the type of every script written into a page."""

    @classmethod
    def types_in(cls, html):
        parser = cls()
        parser.types = []
        parser.feed(html)
        return parser.types

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'script' and 'src' not in attrs:
            self.types.append(attrs.get('type'))


class ContentSecurityPolicyTests(TestCase):
    def test_scripts_only_come_from_this_site(self):
        for name in ('home', 'login', 'api:docs', 'admin:login'):
            response = self.client.get(reverse(name))
            policy = response['Content-Security-Policy']
            self.assertIn("script-src 'self' 'inline-speculation-rules';", policy)
            self.assertIn("frame-ancestors 'none'", policy)
            for script in InlineScripts.types_in(response.content.decode()):
                self.assertIn(script, ('speculationrules', 'application/json'), name)

import os
import subprocess
import sys

from django.conf import settings
from django.test import SimpleTestCase, override_settings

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

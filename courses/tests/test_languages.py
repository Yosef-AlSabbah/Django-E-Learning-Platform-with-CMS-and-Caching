from django.test import TestCase
from django.urls import reverse
from django.utils.translation import ngettext, override

from .factories import make_course


class LanguageTests(TestCase):
    def test_visitor_switches_to_arabic_and_stays_on_the_page(self):
        course = make_course()
        page = reverse('course_detail', args=[course.slug])
        response = self.client.post(
            reverse('set_language'), {'language': 'ar', 'next': page}, follow=True
        )
        self.assertRedirects(response, page)
        self.assertContains(response, '<html lang="ar" dir="rtl">')
        self.assertContains(response, 'الدورات')
        self.assertContains(response, course.title)

    def test_browser_language_is_used_at_first(self):
        response = self.client.get(reverse('home'), headers={'accept-language': 'ar-EG'})
        self.assertContains(response, 'dir="rtl"')
        self.assertIn('Accept-Language', response['Vary'])
        self.assertContains(self.client.get(reverse('home')), 'dir="ltr"')

    def test_switching_does_not_lead_to_other_sites(self):
        response = self.client.post(
            reverse('set_language'), {'language': 'ar', 'next': 'https://evil.example/'}
        )
        self.assertRedirects(response, '/', fetch_redirect_response=False)

    def test_arabic_plurals(self):
        with override('ar'):
            texts = [
                ngettext('%(total)s module', '%(total)s modules', n) % {'total': n}
                for n in (1, 2, 5, 11)
            ]
        self.assertEqual(texts, ['وحدة واحدة', 'وحدتان', '5 وحدات', '11 وحدة'])

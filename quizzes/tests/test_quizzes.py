from django.test import TestCase
from django.urls import reverse

from courses.tests.factories import make_course, make_instructor, make_module, make_text, make_user
from quizzes.models import Attempt, Choice, Question, Quiz
from students.models import Certificate


def make_question(quiz, right=1, wrong=2, **kwargs):
    question = Question.objects.create(quiz=quiz, text='Which one?', **kwargs)
    for number in range(right + wrong):
        Choice.objects.create(question=question, text=f'Choice {number}', is_correct=number < right)
    return question


class QuizTestCase(TestCase):
    def setUp(self):
        self.course = make_course()
        self.module = make_module(self.course)
        self.quiz = Quiz.objects.create(module=self.module, title='Check', pass_mark=50)
        self.single = make_question(self.quiz, explanation='Because it is so.')
        self.several = make_question(self.quiz, right=2)
        self.student = make_user('ada')
        self.course.students.add(self.student)
        self.client.force_login(self.student)
        self.url = self.quiz.get_absolute_url()

    def answers(self, single_right=True, several_right=True):
        single = self.single.choices.filter(is_correct=single_right).first()
        several = self.several.choices.filter(is_correct=True)
        if not several_right:
            several = several[:1]
        return {
            f'question_{self.single.pk}': single.pk,
            f'question_{self.several.pk}': [choice.pk for choice in several],
        }

    def hand_in(self, **kwargs):
        return self.client.post(self.url, self.answers(**kwargs))


class TakeQuizTests(QuizTestCase):
    def test_everything_right(self):
        make_text(self.module)
        response = self.hand_in()
        attempt = Attempt.objects.get()
        self.assertRedirects(response, attempt.get_absolute_url())
        self.assertEqual((attempt.score, attempt.total, attempt.passed), (2, 2, True))

    def test_half_of_a_multiple_answer_earns_nothing(self):
        self.hand_in(several_right=False)
        attempt = Attempt.objects.get()
        self.assertEqual((attempt.score, attempt.passed), (1, True))
        self.hand_in(single_right=False, several_right=False)
        self.assertFalse(Attempt.objects.first().passed)

    def test_every_question_needs_an_answer(self):
        response = self.client.post(self.url, {})
        self.assertContains(response, 'Answer this question.', count=2)
        self.assertFalse(Attempt.objects.exists())

    def test_choice_of_another_question_is_refused(self):
        data = self.answers()
        data[f'question_{self.single.pk}'] = self.several.choices.first().pk
        self.assertEqual(self.client.post(self.url, data).status_code, 200)
        self.assertFalse(Attempt.objects.exists())

    def test_attempts_run_out(self):
        self.quiz.max_attempts = 1
        self.quiz.save()
        self.hand_in(single_right=False, several_right=False)
        self.assertRedirects(self.hand_in(), self.url)
        self.assertEqual(Attempt.objects.count(), 1)
        self.assertContains(self.client.get(self.url), 'used all your attempts')

    def test_right_answers_stay_hidden_until_the_student_passes(self):
        self.assertNotContains(self.client.get(self.url), 'Because it is so.')
        self.hand_in(single_right=False, several_right=False)
        page = self.client.get(Attempt.objects.first().get_absolute_url())
        self.assertNotContains(page, 'Because it is so.')
        self.assertNotContains(page, 'right answer)')
        self.hand_in()
        page = self.client.get(Attempt.objects.first().get_absolute_url())
        self.assertContains(page, 'Because it is so.')
        self.assertContains(page, 'right answer)')

    def test_result_is_private(self):
        self.hand_in()
        url = Attempt.objects.get().get_absolute_url()
        other = make_user()
        self.course.students.add(other)
        self.client.force_login(other)
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_only_enrolled_students_can_hand_in(self):
        self.client.force_login(make_user())
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.assertEqual(self.hand_in().status_code, 404)
        self.client.force_login(self.course.owner)
        self.assertContains(self.client.get(self.url), 'This is a preview')
        self.hand_in()
        self.assertFalse(Attempt.objects.exists())
        self.client.logout()
        self.assertEqual(self.client.get(self.url).status_code, 302)

    def test_quiz_without_questions_is_hidden(self):
        empty = Quiz.objects.create(module=self.module, title='Unfinished quiz')
        self.assertEqual(self.client.get(empty.get_absolute_url()).status_code, 404)
        page = self.client.get(reverse('student_course_detail', args=[self.course.pk]))
        self.assertContains(page, 'Take the quiz', count=1)
        self.assertNotContains(page, 'Unfinished quiz')


class QuizProgressTests(QuizTestCase):
    def progress(self):
        page = self.client.get(reverse('student_course_detail', args=[self.course.pk]))
        return page.context['progress'].done, page.context['progress'].total

    def test_passing_counts_once_and_failing_does_not(self):
        make_text(self.module)
        self.assertEqual(self.progress(), (0, 2))
        self.hand_in(single_right=False, several_right=False)
        self.assertEqual(self.progress(), (0, 2))
        self.hand_in()
        self.hand_in()
        self.assertEqual(self.progress(), (1, 2))

    def test_certificate_waits_for_the_quiz(self):
        make_text(self.module)
        finish = reverse('student_module_finish', args=[self.course.pk, self.module.pk])
        self.assertRedirects(self.client.post(finish), self.url)
        self.assertFalse(Certificate.objects.exists())
        response = self.hand_in()
        self.assertRedirects(response, Certificate.objects.get().get_absolute_url())


class ManageQuizTests(QuizTestCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.course.owner)

    def question_data(self, *choices, **extra):
        data = {'text': 'New?', 'choices-TOTAL_FORMS': 4, 'choices-INITIAL_FORMS': 0}
        for number, (text, right) in enumerate(choices):
            data[f'choices-{number}-text'] = text
            if right:
                data[f'choices-{number}-is_correct'] = 'on'
        return {**data, **extra}

    def test_create_quiz_and_question(self):
        response = self.client.post(
            reverse('quizzes:create', args=[self.module.pk]), {'title': 'Second', 'pass_mark': 60}
        )
        quiz = Quiz.objects.get(title='Second')
        url = reverse('quizzes:question_create', args=[quiz.pk])
        self.assertRedirects(response, url)
        response = self.client.post(url, self.question_data(('Yes', True), ('No', False)))
        self.assertRedirects(response, reverse('quizzes:edit', args=[quiz.pk]))
        self.assertEqual(quiz.questions.get().choices.count(), 2)
        self.assertContains(
            self.client.get(reverse('module_content_list', args=[self.module.pk])), 'Second'
        )

    def test_question_needs_two_answers_and_a_right_one(self):
        url = reverse('quizzes:question_create', args=[self.quiz.pk])
        response = self.client.post(url, self.question_data(('Yes', True)))
        self.assertContains(response, 'at least two answers')
        response = self.client.post(url, self.question_data(('Yes', False), ('No', False)))
        self.assertContains(response, 'at least one answer as right')
        self.assertEqual(self.quiz.questions.count(), 2)

    def test_edit_question(self):
        url = reverse('quizzes:question_edit', args=[self.single.pk])
        self.assertContains(self.client.get(url), 'Choice 0')
        choices = list(self.single.choices.all())
        data = {'text': 'Better?', 'choices-TOTAL_FORMS': 3, 'choices-INITIAL_FORMS': 3}
        for number, choice in enumerate(choices):
            data[f'choices-{number}-id'] = choice.pk
            data[f'choices-{number}-text'] = choice.text
        data['choices-0-DELETE'] = data['choices-1-is_correct'] = 'on'
        self.assertRedirects(
            self.client.post(url, data), reverse('quizzes:edit', args=[self.quiz.pk])
        )
        self.single.refresh_from_db()
        self.assertEqual(self.single.text, 'Better?')
        self.assertEqual(self.single.right_choices, {choices[1].pk})

    def test_results_and_reset(self):
        self.client.force_login(self.student)
        self.hand_in(single_right=False, several_right=False)
        self.client.force_login(self.course.owner)
        results = reverse('quizzes:results', args=[self.quiz.pk])
        self.assertContains(self.client.get(results), 'ada')
        self.client.post(reverse('quizzes:reset', args=[self.quiz.pk, self.student.pk]))
        self.assertFalse(Attempt.objects.exists())
        self.assertContains(self.client.get(results), 'No answers yet')

    def test_delete(self):
        self.client.post(reverse('quizzes:question_delete', args=[self.single.pk]))
        self.assertEqual(self.quiz.questions.count(), 1)
        self.client.post(reverse('quizzes:delete', args=[self.quiz.pk]))
        self.assertFalse(Quiz.objects.exists())

    def test_other_instructors_and_students_are_kept_out(self):
        pages = [
            reverse('quizzes:create', args=[self.module.pk]),
            reverse('quizzes:edit', args=[self.quiz.pk]),
            reverse('quizzes:results', args=[self.quiz.pk]),
            reverse('quizzes:question_create', args=[self.quiz.pk]),
            reverse('quizzes:question_edit', args=[self.single.pk]),
        ]
        actions = [
            reverse('quizzes:delete', args=[self.quiz.pk]),
            reverse('quizzes:question_delete', args=[self.single.pk]),
            reverse('quizzes:reset', args=[self.quiz.pk, self.student.pk]),
        ]
        for user, status in ((make_instructor(), 404), (self.student, 403)):
            self.client.force_login(user)
            for url in pages:
                self.assertEqual(self.client.get(url).status_code, status, url)
            for url in actions:
                self.assertEqual(self.client.post(url).status_code, status, url)
        self.assertEqual(self.quiz.questions.count(), 2)

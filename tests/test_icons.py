from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import timezone

from assessments.models import Assessment, Survey  # adjust if Survey lives elsewhere
from progress.views import score_icon

User = get_user_model()


class ScoreIconFunctionTests(SimpleTestCase):
    def test_none_returns_dash_and_is_not_symbol(self):
        result = score_icon(None)
        self.assertEqual(result["icon"], "➖")
        self.assertEqual(result["label"], "No data yet")
        self.assertEqual(result["css_class"], "")
        self.assertFalse(result["is_symbol"])

    def test_low_scores_return_heart_plus_doing_well(self):
        for score in (1, 1.5, 2.5):
            with self.subTest(score=score):
                result = score_icon(score)
                self.assertEqual(result["icon"], "heart_plus")
                self.assertEqual(result["label"], "Doing well")
                self.assertEqual(result["css_class"], "icon-good")
                self.assertTrue(result["is_symbol"])

    def test_middle_scores_return_sunny_fair(self):
        for score in (2.51, 3, 3.5):
            with self.subTest(score=score):
                result = score_icon(score)
                self.assertEqual(result["icon"], "sunny")
                self.assertEqual(result["label"], "Fair")
                self.assertEqual(result["css_class"], "icon-fair")
                self.assertTrue(result["is_symbol"])

    def test_high_scores_return_wheat_struggling(self):
        for score in (3.51, 4.5, 4.51, 5):
            with self.subTest(score=score):
                result = score_icon(score)
                self.assertEqual(result["icon"], "wheat")
                self.assertEqual(result["label"], "Struggling")
                self.assertEqual(result["css_class"], "icon-poor")
                self.assertTrue(result["is_symbol"])

    def test_every_score_returns_a_dict_with_all_keys(self):
        for score in (None, 1, 2.5, 3.5, 4.5, 5):
            with self.subTest(score=score):
                result = score_icon(score)
                self.assertIsNotNone(result)
                self.assertEqual(
                    set(result), {"icon", "label", "css_class", "is_symbol"}
                )

    def test_icon_names_are_in_the_font_link(self):
        """Every symbol must be one of the icons loaded in the <link>."""
        loaded = {"heart_plus", "sunny", "wheat"}
        for score in (1, 3, 5):
            self.assertIn(score_icon(score)["icon"], loaded)


@patch("progress.views.ProgressService")
class DashboardIconRenderTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="tester", password="pass12345")
        self.client.force_login(self.user)
        self.url = reverse("progress:dashboard")  # adjust to your URL name
        # Add any other required Survey fields here.
        self.survey = Survey.objects.create(title="Test survey")

    def _make_assessment(self, score):
        return Assessment.objects.create(
            user=self.user,
            survey=self.survey,
            completed_at=timezone.now(),
            average_score=score,
        )

    def _configure_service(self, mock_service):
        instance = mock_service.return_value
        instance.current_weighted_score.return_value = 3.0
        instance.trend_direction.return_value = "STABLE"

    def test_low_score_renders_heart_plus_symbol(self, mock_service):
        self._configure_service(mock_service)
        self._make_assessment(2.0)
        response = self.client.get(self.url)
        self.assertEqual(response.context["average_score_icon"]["icon"], "heart_plus")
        self.assertContains(
            response, 'class="score-icon material-symbols-outlined icon-good"'
        )
        self.assertContains(response, "heart_plus")

    def test_middle_score_renders_sunny_symbol(self, mock_service):
        self._configure_service(mock_service)
        self._make_assessment(3.0)
        response = self.client.get(self.url)
        self.assertContains(
            response, 'class="score-icon material-symbols-outlined icon-fair"'
        )
        self.assertContains(response, "sunny")

    def test_high_score_renders_wheat_symbol(self, mock_service):
        self._configure_service(mock_service)
        self._make_assessment(4.0)
        response = self.client.get(self.url)
        self.assertContains(
            response, 'class="score-icon material-symbols-outlined icon-poor"'
        )
        self.assertContains(response, "wheat")

    def test_score_above_4_5_still_renders_an_icon(self, mock_service):
        self._configure_service(mock_service)
        self._make_assessment(4.8)
        response = self.client.get(self.url)
        self.assertIsNotNone(response.context["average_score_icon"])
        self.assertContains(response, "wheat")

    def test_no_score_renders_plain_dash_without_icon_font_class(self, mock_service):
        self._configure_service(mock_service)
        self._make_assessment(None)  # has an assessment, but no average
        response = self.client.get(self.url)
        self.assertEqual(response.context["average_score_icon"]["icon"], "➖")
        self.assertContains(response, "➖")
        self.assertNotContains(response, 'class="score-icon material-symbols-outlined')

    def test_accessibility_attributes_present(self, mock_service):
        self._configure_service(mock_service)
        self._make_assessment(3.0)
        response = self.client.get(self.url)
        self.assertContains(response, 'aria-label="Fair"')
        self.assertContains(response, 'title="Fair (3.0/5)"')

    def test_font_link_includes_all_three_icons(self, mock_service):
        self._configure_service(mock_service)
        self._make_assessment(3.0)
        response = self.client.get(self.url)
        self.assertContains(response, "icon_names=heart_plus,sunny,wheat")

    def test_no_assessments_shows_welcome_and_no_icon(self, mock_service):
        self._configure_service(mock_service)
        response = self.client.get(self.url)
        self.assertContains(response, "Welcome to your progress page")
        self.assertNotContains(response, 'class="score-icon')
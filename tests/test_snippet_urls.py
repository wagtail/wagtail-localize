import json

from django.test import TestCase
from django.urls import reverse
from wagtail.models import Locale
from wagtail.test.utils import WagtailTestUtils

from tests.testapp.models import TestCustomNamespaceSnippet
from wagtail_localize.models import Translation, TranslationSource


class TestSnippetWithCustomURLNamespace(WagtailTestUtils, TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.fr_locale = Locale.objects.create(language_code="fr")
        cls.snippet = TestCustomNamespaceSnippet.objects.create(field="Test snippet")

    def setUp(self):
        self.login()

    def create_translation(self):
        source, _ = TranslationSource.get_or_create_from_instance(self.snippet)
        translation = Translation.objects.create(
            source=source, target_locale=self.fr_locale
        )
        translation.save_target()
        return translation

    def edit_url(self, instance):
        return reverse("custom_namespace:edit", args=[instance.pk])

    def test_edit_translation(self):
        translation = self.create_translation()
        fr_snippet = translation.get_target_instance()

        response = self.client.get(self.edit_url(fr_snippet))

        self.assertEqual(response.status_code, 200)
        props = json.loads(response.context["props"])
        self.assertEqual(
            [translation["editUrl"] for translation in props["translations"]],
            [self.edit_url(self.snippet)],
        )
        self.assertEqual(
            props["links"]["deleteUrl"],
            reverse("custom_namespace:delete", args=[fr_snippet.pk]),
        )

    def test_snippet_chooser(self):
        self.snippet.snippet = self.snippet
        self.snippet.save()
        fr_snippet = self.create_translation().get_target_instance()

        response = self.client.get(self.edit_url(fr_snippet))

        props = json.loads(response.context["props"])
        widgets = {
            segment["contentPath"]: segment["location"]["widget"]
            for segment in props["segments"]
        }
        self.assertEqual(
            widgets["snippet"]["chooser_url"],
            reverse("custom_namespace_chooser:choose"),
        )

    def test_restart_translation(self):
        translation = self.create_translation()
        translation.enabled = False
        translation.save()
        edit_url = self.edit_url(translation.get_target_instance())

        response = self.client.post(edit_url, {"localize-restart-translation": "yes"})

        self.assertRedirects(response, edit_url)

    def test_submit_translation(self):
        response = self.client.post(
            reverse(
                "wagtail_localize:submit_snippet_translation",
                args=[
                    "wagtail_localize_test",
                    "testcustomnamespacesnippet",
                    self.snippet.pk,
                ],
            ),
            {"locales": [self.fr_locale.id]},
        )

        fr_snippet = self.snippet.get_translation(self.fr_locale)
        self.assertRedirects(response, self.edit_url(fr_snippet))

    def test_update_translations(self):
        translation = self.create_translation()
        url = reverse(
            "wagtail_localize:update_translations", args=[translation.source_id]
        )

        response = self.client.get(url)

        self.assertContains(response, self.edit_url(translation.get_target_instance()))

        response = self.client.post(url)

        self.assertRedirects(response, self.edit_url(self.snippet))

    def test_translations_report(self):
        translation = self.create_translation()

        response = self.client.get(reverse("wagtail_localize:translations_report"))

        self.assertContains(response, self.edit_url(translation.get_target_instance()))

    def test_snippets_api(self):
        response = self.client.get(
            reverse(
                "wagtail_localize:snippets_api_detail",
                args=[
                    "wagtail_localize_test",
                    "testcustomnamespacesnippet",
                    self.snippet.pk,
                ],
            )
        )

        self.assertEqual(response.json()["edit_url"], self.edit_url(self.snippet))

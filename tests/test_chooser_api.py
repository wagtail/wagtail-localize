from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from wagtail import VERSION as WAGTAIL_VERSION
from wagtail.documents.models import Document
from wagtail.images.models import Image
from wagtail.images.tests.utils import get_test_image_file
from wagtail.test.utils import WagtailTestUtils


if WAGTAIL_VERSION >= (8, 0):
    import swapper

    Page = swapper.load_model("wagtailcore", "Page")
else:
    from wagtail.models import Page


class TestChooserAPI(WagtailTestUtils, TestCase):
    def setUp(self):
        self.login()

    def test_page_detail(self):
        page = Page.objects.get(depth=2)

        response = self.client.get(
            reverse("wagtail_localize:pages_api_detail", args=[page.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"id": page.pk, "title": page.title})

    def test_image_detail_has_thumbnail(self):
        image = Image.objects.create(
            title="Test image", file=get_test_image_file(size=(640, 480))
        )

        response = self.client.get(
            reverse("wagtail_localize:images_api_detail", args=[image.pk])
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["id"], image.pk)
        self.assertEqual(data["title"], "Test image")
        rendition = image.get_rendition("max-165x165")
        thumbnail = data["thumbnail"]
        self.assertEqual(thumbnail["url"], rendition.url)
        self.assertEqual(thumbnail["width"], rendition.width)
        self.assertEqual(thumbnail["height"], rendition.height)

    def test_image_with_missing_file_reports_error(self):
        image = Image.objects.create(
            title="Lost image", file=get_test_image_file(size=(640, 480))
        )
        image.file.delete(save=False)

        response = self.client.get(
            reverse("wagtail_localize:images_api_detail", args=[image.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["thumbnail"], {"error": "SourceImageIOError"})

    def test_document_detail(self):
        document = Document.objects.create(
            title="Test document",
            file=SimpleUploadedFile("test.txt", b"Hello world"),
        )

        response = self.client.get(
            reverse("wagtail_localize:documents_api_detail", args=[document.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"id": document.pk, "title": "Test document"})

    def test_missing_object_returns_404(self):
        # The test project's LocaleMiddleware redirects any 404 to a language-prefixed URL
        response = self.client.get(
            reverse("wagtail_localize:images_api_detail", args=[999999]),
            follow=True,
        )

        self.assertEqual(response.status_code, 404)

    def test_requires_admin_access(self):
        visitor = get_user_model().objects.create_user(
            username="visitor", email="visitor@example.com"
        )
        self.client.force_login(visitor)
        page = Page.objects.get(depth=2)

        response = self.client.get(
            reverse("wagtail_localize:pages_api_detail", args=[page.pk])
        )

        self.assertRedirects(
            response,
            f"{reverse('wagtailadmin_login')}?next={response.request['PATH_INFO']}",
            fetch_redirect_response=False,
        )

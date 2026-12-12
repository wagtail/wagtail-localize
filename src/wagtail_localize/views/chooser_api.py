"""
Read-only lookups for the translation editor's page, image and document choosers.

Wagtail 8.1 removed the internal admin API (``/admin/api/main/``) that these
choosers used to query, so wagtail-localize serves the few fields it needs itself.
"""

from rest_framework import fields, serializers, viewsets
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.renderers import JSONRenderer
from wagtail.documents import get_document_model
from wagtail.images import get_image_model
from wagtail.images.api.fields import ImageRenditionField

from wagtail_localize.models import get_page_model


class TitledObjectSerializer(serializers.Serializer):
    id = fields.ReadOnlyField(source="pk")
    title = fields.ReadOnlyField()


class ImageSerializer(TitledObjectSerializer):
    # Same field and filter as the admin API's image endpoint. It reports a missing
    # source file as {"error": "SourceImageIOError"} instead of failing the request.
    thumbnail = ImageRenditionField("max-165x165", source="*")


class ChooserLookupViewSet(viewsets.ReadOnlyModelViewSet):
    # The choosers expect plain JSON from a session-authenticated admin request, so
    # the project's REST_FRAMEWORK defaults must not change auth, format or filtering.
    authentication_classes = [SessionAuthentication]
    permission_classes = [IsAuthenticated]
    renderer_classes = [JSONRenderer]
    filter_backends = []
    throttle_classes = []
    versioning_class = None


class PageViewSet(ChooserLookupViewSet):
    serializer_class = TitledObjectSerializer

    def get_queryset(self):
        return get_page_model().objects.all()


class ImageViewSet(ChooserLookupViewSet):
    serializer_class = ImageSerializer

    def get_queryset(self):
        return get_image_model().objects.all()


class DocumentViewSet(ChooserLookupViewSet):
    serializer_class = TitledObjectSerializer

    def get_queryset(self):
        return get_document_model().objects.all()

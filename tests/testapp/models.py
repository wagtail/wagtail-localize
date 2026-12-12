import uuid

from django.db import models
from django.utils.translation import gettext_lazy
from modelcluster.fields import ParentalKey, ParentalManyToManyField
from modelcluster.models import ClusterableModel
from wagtail import VERSION as WAGTAIL_VERSION
from wagtail import blocks
from wagtail.admin import telepath
from wagtail.admin.panels import (
    FieldPanel,
    InlinePanel,
    PageChooserPanel,
)
from wagtail.blocks import StructBlock
from wagtail.documents.blocks import DocumentChooserBlock
from wagtail.embeds.blocks import EmbedBlock
from wagtail.images.blocks import ImageBlock, ImageChooserBlock
from wagtail.models import (
    DraftStateMixin,
    Orderable,
    RevisionMixin,
    TranslatableMixin,
)
from wagtail.snippets.blocks import SnippetChooserBlock
from wagtail.snippets.models import register_snippet

from wagtail_localize.components import register_translation_component
from wagtail_localize.fields import SynchronizedField, TranslatableField
from wagtail_localize.models import TranslationSource
from wagtail_localize.segments import StringSegmentValue


if WAGTAIL_VERSION >= (8, 0):
    import swapper

    swapper.set_app_prefix("wagtailcore", "wagtail")
    PAGE_MODEL_NAME = swapper.get_model_name("wagtailcore", "Page")
else:
    PAGE_MODEL_NAME = "wagtailcore.Page"


@register_snippet
class TestSnippet(TranslatableMixin, DraftStateMixin, RevisionMixin, ClusterableModel):
    field = models.TextField(gettext_lazy("field"))
    # To test field level validation of snippets
    small_charfield = models.CharField(max_length=10, blank=True)

    translatable_fields = [
        TranslatableField("field"),
        TranslatableField("small_charfield"),
        TranslatableField("test_snippet_orderable"),
    ]

    panels = [
        FieldPanel("field"),
        FieldPanel("small_charfield"),
        InlinePanel("test_snippet_orderable"),
    ]


class TestNoDraftModel(TranslatableMixin):
    field = models.CharField(max_length=20, blank=True)

    translatable_fields = [
        TranslatableField("field"),
    ]

    panels = [
        FieldPanel("field"),
    ]


class TestRevisionsButNoDraftModel(TranslatableMixin, RevisionMixin):
    field = models.CharField(max_length=20, blank=True)

    translatable_fields = [
        TranslatableField("field"),
    ]

    panels = [
        FieldPanel("field"),
    ]


class TestSnippetOrderable(TranslatableMixin, Orderable):
    parent = ParentalKey(
        "TestSnippet",
        related_name="test_snippet_orderable",
    )
    orderable_text = models.CharField(max_length=30, null=False, blank=False)
    orderable_page = models.ForeignKey(
        PAGE_MODEL_NAME,
        blank=True,
        null=True,
        related_name="+",
        on_delete=models.CASCADE,
    )

    panels = [
        PageChooserPanel("orderable_page"),
        FieldPanel("orderable_text"),
    ]


class TestUUIDModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    charfield = models.CharField(max_length=10, blank=True)

    def __str__(self):
        return f"TestUUIDModel: {self.id}"


@register_snippet
class TestUUIDSnippet(TranslatableMixin, models.Model):
    field = models.ForeignKey(TestUUIDModel, on_delete=models.CASCADE)

    translatable_fields = [SynchronizedField("field")]

    def __str__(self):
        return f"TestUUIDModel: {self.field_id}"


@register_snippet
class TestParentalSnippet(TranslatableMixin, ClusterableModel):
    field = ParentalManyToManyField(
        TestUUIDModel,
        blank=True,
    )

    translatable_fields = [SynchronizedField("field")]


@register_snippet
class NonTranslatableSnippet(models.Model):
    field = models.TextField()

    def __str__(self):
        return self.field


class TestStructBlock(blocks.StructBlock):
    field_a = blocks.TextBlock()
    field_b = blocks.TextBlock()


class TestChooserStructBlock(blocks.StructBlock):
    page = blocks.PageChooserBlock()


class TestNestedStreamBlock(blocks.StreamBlock):
    block_a = blocks.TextBlock()
    block_b = blocks.TextBlock()
    block_l = blocks.ListBlock(blocks.CharBlock())
    chooser = blocks.PageChooserBlock()
    chooser_in_struct = TestChooserStructBlock()
    chooser_in_list = blocks.ListBlock(blocks.PageChooserBlock())


class TestNestedChooserStructBlock(blocks.StructBlock):
    nested_page = TestChooserStructBlock()


class TestStreamBlockInStructBlock(blocks.StructBlock):
    nested_stream = blocks.StreamBlock(
        [("page", blocks.PageChooserBlock()), ("checklist", TestChooserStructBlock())]
    )


class CustomStructBlock(blocks.StructBlock):
    field_a = blocks.TextBlock()
    field_b = blocks.TextBlock()

    def get_translatable_segments(self, value):
        return [
            StringSegmentValue(
                "foo", "{} / {}".format(value["field_a"], value["field_b"])
            )
        ]

    def restore_translated_segments(self, value, segments):
        for segment in segments:
            if segment.path == "foo":
                field_a, field_b = segment.render_text().split("/")
                value["field_a"] = field_a.strip()
                value["field_b"] = field_b.strip()

        return value


class CustomBlockWithoutExtractMethod(blocks.Block):
    def render_form(self, *args, **kwargs):
        """Placeholder for Wagtail < 2.13"""
        return ""

    class Meta:
        default = None


class LinksList(blocks.StructBlock):
    heading = blocks.CharBlock(label="List Heading", blank=True, required=False)
    pages = blocks.ListBlock(blocks.PageChooserBlock())


class ListStructBlock(blocks.StructBlock):
    title = blocks.CharBlock(required=False)
    items = blocks.ListBlock(blocks.CharBlock)
    links_list = blocks.ListBlock(LinksList())


class CustomBlockWithoutExtractMethodAdapter(telepath.Adapter):
    js_constructor = "CustomBlockWithoutExtractMethod"

    def js_args(self, block):
        return []


telepath.register(
    CustomBlockWithoutExtractMethodAdapter(), CustomBlockWithoutExtractMethod
)


class ImageBlockInStructBlock(StructBlock):
    the_image = ImageBlock(required=False)


class ImageBlockInListBlock(blocks.ListBlock):
    def __init__(self, search_index=True, **kwargs):
        super().__init__(ImageBlock, search_index=search_index, **kwargs)


class ImageBlockInStreamBlock(blocks.StreamBlock):
    the_image = ImageBlock()


class TestStreamBlock(blocks.StreamBlock):
    test_charblock = blocks.CharBlock(max_length=255)
    test_textblock = blocks.TextBlock(label=gettext_lazy("text block"))
    test_emailblock = blocks.EmailBlock()
    test_urlblock = blocks.URLBlock()
    test_richtextblock = blocks.RichTextBlock()
    test_rawhtmlblock = blocks.RawHTMLBlock()
    test_blockquoteblock = blocks.BlockQuoteBlock()
    test_structblock = TestStructBlock()
    test_listblock = blocks.ListBlock(blocks.TextBlock())
    test_listblock_in_structblock = ListStructBlock()
    test_nestedstreamblock = TestNestedStreamBlock()
    test_streamblock_in_structblock = TestStreamBlockInStructBlock()
    test_customstructblock = CustomStructBlock()
    test_customblockwithoutextractmethod = CustomBlockWithoutExtractMethod()
    test_pagechooserblock = blocks.PageChooserBlock()
    test_pagechooserblock_with_restricted_types = blocks.PageChooserBlock(
        ["testpages.TestHomePage", "testpages.TestPage"]
    )
    test_imagechooserblock = ImageChooserBlock()
    test_documentchooserblock = DocumentChooserBlock()
    test_snippetchooserblock = SnippetChooserBlock(TestSnippet)
    test_nontranslatablesnippetchooserblock = SnippetChooserBlock(
        NonTranslatableSnippet
    )
    test_embedblock = EmbedBlock()

    test_chooserstructblock = TestChooserStructBlock()
    test_nestedchooserstructblock = TestNestedChooserStructBlock()
    test_chooser_in_struct_in_listblock = blocks.ListBlock(
        blocks.StructBlock(
            [
                ("page", blocks.PageChooserBlock(required=False)),
            ]
        )
    )
    test_image_chooser_in_listblock = blocks.ListBlock(
        ImageChooserBlock(),
    )
    test_document_chooser_in_listblock = blocks.ListBlock(
        DocumentChooserBlock(),
    )

    # blocks in a ListBlock in a ListBlock
    test_struct_in_list_in_list = blocks.ListBlock(
        blocks.ListBlock(
            blocks.StructBlock(
                [
                    ("page", blocks.PageChooserBlock(required=False)),
                    ("image", ImageChooserBlock(required=False)),
                    ("document", DocumentChooserBlock(required=False)),
                    (
                        "snippet",
                        SnippetChooserBlock(NonTranslatableSnippet, required=False),
                    ),
                    ("url", blocks.URLBlock(required=False)),
                ]
            )
        )
    )
    test_struct_in_list_in_list_in_list = blocks.ListBlock(
        blocks.ListBlock(
            blocks.ListBlock(
                blocks.StructBlock([("page", blocks.PageChooserBlock(required=False))])
            )
        )
    )
    test_struct_in_stream_in_list_in_list = blocks.ListBlock(
        blocks.ListBlock(
            blocks.StreamBlock(
                [
                    (
                        "link",
                        blocks.StructBlock(
                            [("page", blocks.PageChooserBlock(required=False))]
                        ),
                    ),
                ]
            )
        )
    )
    test_imageblock_in_list_in_list = blocks.ListBlock(blocks.ListBlock(ImageBlock()))
    test_urlblock_in_list_in_list = blocks.ListBlock(
        blocks.ListBlock(blocks.URLBlock())
    )
    test_pagechooserblock_in_list_in_list = blocks.ListBlock(
        blocks.ListBlock(blocks.PageChooserBlock())
    )

    # chooser in struct in list in stream in listblock
    test_chooser_in_struct_in_list_in_stream_in_listblock = blocks.ListBlock(
        blocks.StreamBlock(
            [
                (
                    "list",
                    blocks.ListBlock(
                        blocks.StructBlock(
                            [
                                ("page", blocks.PageChooserBlock(required=False)),
                            ]
                        )
                    ),
                ),
            ]
        )
    )

    test_imageblock = ImageBlock()
    test_imageblock_in_structblock = ImageBlockInStructBlock()
    test_imageblock_in_listblock = ImageBlockInListBlock()
    test_imageblock_in_streamblock = ImageBlockInStreamBlock()


class TestCustomField(models.TextField):
    def get_translatable_segments(self, value):
        if not value:
            # Don't disrupt other tests
            return []

        return [StringSegmentValue("foo", f"{value} and some extra")]


class TestModel(TranslatableMixin):
    title = models.CharField(max_length=255)
    test_charfield = models.CharField(max_length=255, blank=True)
    test_textfield = models.TextField(blank=True)
    test_emailfield = models.EmailField(blank=True)

    translatable_fields = [
        TranslatableField("test_charfield"),
        TranslatableField("test_textfield"),
        TranslatableField("test_emailfield"),
    ]


class NonTranslatableModel(models.Model):
    title = models.CharField(max_length=255, blank=True)

    def __str__(self):
        return self.title


class InheritedTestModel(TestModel):
    class Meta:
        unique_together = None


class TestChildObject(TranslatableMixin, Orderable):
    page = ParentalKey("testpages.TestPage", related_name="test_childobjects")
    field = models.TextField()

    translatable_fields = [TranslatableField("field")]

    class Meta(TranslatableMixin.Meta, Orderable.Meta):
        pass


# TODO: System check for TranslatableMixin here
class TestSynchronizedChildObject(Orderable):
    page = ParentalKey(
        "testpages.TestPage", related_name="test_synchronized_childobjects"
    )
    field = models.TextField()

    translatable_fields = [TranslatableField("field")]


# FIXME: Rename me
class TestNonParentalChildObject(TranslatableMixin, Orderable):
    page = models.ForeignKey(
        "testpages.TestPage",
        on_delete=models.CASCADE,
        related_name="test_nonparentalchildobjects",  # FIXME: inconsistent related_name
    )
    field = models.TextField()

    translatable_fields = [TranslatableField("field")]


class TranslatableChildObject(TranslatableMixin, Orderable):
    page = ParentalKey(
        "testpages.TestGenerateTranslatableFieldsPage",
        related_name="test_translatable_childobjects",
    )
    field = models.TextField()

    class Meta(TranslatableMixin.Meta, Orderable.Meta):
        pass


class NonTranslatableChildObject(Orderable):
    page = ParentalKey(
        "testpages.TestGenerateTranslatableFieldsPage",
        related_name="test_nontranslatable_childobjects",
    )
    field = models.TextField()

    def __str__(self):
        return f"NonTranslatableChildObject ({self.pk}: {self.page_id}"


class TestModelWithInvalidForeignKey(TranslatableMixin, models.Model):
    fk = models.ForeignKey("wagtailcore.Site", on_delete=models.CASCADE)

    # This should raise an error as the model being pointed to is not
    # translatable!
    translatable_fields = [
        TranslatableField("fk"),
    ]

    def __str__(self):
        return (
            f"TestModelWithInvalidForeignKey ({self.pk}: {self.fk_id}, {self.locale_id}"
        )


class PageWithCustomEditHandlerChildObject(TranslatableMixin, Orderable):
    page = ParentalKey(
        "testpages.PageWithCustomEditHandler", related_name="child_objects"
    )
    field = models.TextField()

    class Meta(TranslatableMixin.Meta, Orderable.Meta):
        pass

    def __str__(self):
        return f"PageWithCustomEditHandlerChildObject ({self.pk}: {self.page_id}"


@register_translation_component(
    heading="Custom translation view component",
    help_text="This is the component help text",
    enable_text="Add custom data",
    disable_text="Do not send add custom data",
)
class CustomTranslationData(models.Model):
    translation_source = models.ForeignKey(
        TranslationSource, on_delete=models.CASCADE, editable=False
    )
    custom_text_field = models.CharField(max_length=255)

    def __str__(self):
        return f"CustomTranslationData ({self.pk}: {self.translation_source_id})"

    @classmethod
    def get_or_create_from_source_and_translation_data(
        cls, translation_source, translations, **kwargs
    ):
        custom_data, created = CustomTranslationData.objects.get_or_create(
            translation_source=translation_source, **kwargs
        )

        return custom_data, created


@register_translation_component(
    heading="Notes",
    enable_text="Add notes",
    disable_text="Do not add notes",
)
class CustomButSimpleTranslationData(models.Model):
    notes = models.CharField(max_length=255)

    def __str__(self):
        return f"CustomButSimpleTranslationData ({self.pk})"


class SubNavigationLink(Orderable, TranslatableMixin):
    sub_nav = ParentalKey(
        "wagtail_localize_test.NavigationLink",
        on_delete=models.CASCADE,
        related_name="sub_navigation_links",
        null=True,
    )

    label = models.CharField(max_length=255)

    page = models.ForeignKey(
        PAGE_MODEL_NAME,
        null=True,
        on_delete=models.SET_NULL,
        related_name="+",
        blank=True,
    )

    panels = [
        FieldPanel("label"),
        PageChooserPanel("page"),
    ]

    class Meta(TranslatableMixin.Meta):
        pass


class NavigationLink(ClusterableModel, Orderable, TranslatableMixin):
    snippet = ParentalKey(
        "wagtail_localize_test.Header",
        on_delete=models.CASCADE,
        related_name="navigation_links",
    )
    label = models.CharField(max_length=255)

    page = models.ForeignKey(
        PAGE_MODEL_NAME,
        null=True,
        on_delete=models.SET_NULL,
        related_name="+",
        blank=True,
    )

    panels = [
        FieldPanel("label"),
        PageChooserPanel("page"),
        InlinePanel("sub_navigation_links", heading="Sub navigation"),
    ]

    class Meta(TranslatableMixin.Meta):
        pass

    def __str__(self) -> str:
        return self.label


@register_snippet
class Header(ClusterableModel, TranslatableMixin):
    name = models.CharField(max_length=100, blank=True)

    panels = [
        FieldPanel("name"),
        InlinePanel("navigation_links", heading="Main navigation"),
    ]

    def __str__(self):
        return self.name

    class Meta(TranslatableMixin.Meta):
        pass

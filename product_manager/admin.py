from django.contrib import admin
from django.core.exceptions import ValidationError
from django.forms.models import BaseInlineFormSet
from django import forms
from django.utils.html import format_html

from .models import (
    Category, Quality, QualityOption,
    Product, ProductAttribute, ContactInfo
)

# =========================
# QUALITY / CATEGORY ADMIN
# =========================

class QualityOptionInline(admin.TabularInline):
    model = QualityOption
    extra = 0


@admin.register(Quality)
class QualityAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "data_type")
    list_filter = ("category", "data_type")
    search_fields = ("name",)
    prepopulated_fields = {"slug": ("name",)}
    inlines = [QualityOptionInline]


class FourQualitiesInlineFormSet(BaseInlineFormSet):
    """Ограничиваем до 4 качеств у категории."""
    def clean(self):
        super().clean()
        count = 0
        for form in self.forms:
            if not hasattr(form, "cleaned_data"):
                continue
            if form.cleaned_data.get("DELETE"):
                continue
            if form.cleaned_data.get("name"):
                count += 1
        if count > 4:
            raise ValidationError(
                "У категории может быть не более 4 качеств. Сейчас: %d." % count
            )


class QualityInline(admin.TabularInline):
    model = Quality
    extra = 4
    show_change_link = True
    formset = FourQualitiesInlineFormSet
    fields = ("name", "data_type")
    verbose_name = "Качество (атрибут)"
    verbose_name_plural = "Качества (до 4 шт.)"


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)
    prepopulated_fields = {"slug": ("name",)}
    inlines = [QualityInline]


# =========================
# PRODUCT ATTRIBUTES INLINE
# =========================

class ProductAttributeForm(forms.ModelForm):
    class Meta:
        model = ProductAttribute
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Если редактируем существующую запись — сузим опции под выбранное качество
        if self.instance and self.instance.pk and self.instance.quality_id:
            self.fields["option"].queryset = QualityOption.objects.filter(
                quality=self.instance.quality
            )


class ProductAttributeInline(admin.TabularInline):
    model = ProductAttribute
    form = ProductAttributeForm
    extra = 0
    autocomplete_fields = ("quality", "option")
    verbose_name = "Значение качества"
    verbose_name_plural = "Значения качеств (по одному на каждое качество категории)"

    # Показываем в выпадающем списке только качества категории товара
    def formfield_for_foreignkey(self, db_field, request=None, **kwargs):
        field = super().formfield_for_foreignkey(db_field, request, **kwargs)
        if db_field.name == "quality" and request and getattr(request, "resolver_match", None):
            obj_id = request.resolver_match.kwargs.get("object_id")
            if obj_id:
                try:
                    product = Product.objects.get(pk=obj_id)
                    field.queryset = field.queryset.filter(category=product.category)
                except Product.DoesNotExist:
                    pass
        return field


# =========================
# PRODUCT ADMIN + FORM
# =========================

class ProductAdminForm(forms.ModelForm):
    # Доп. поле для удобного ввода JSON-списка
    short_facts_lines = forms.CharField(
        label="Короткие факты (по одному в строке)",
        required=False,
        widget=forms.Textarea(attrs={"rows": 4})
    )

    class Meta:
        model = Product
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            self.fields["short_facts_lines"].initial = "\n".join(self.instance.short_facts or [])

    def save(self, commit=True):
        inst = super().save(commit=False)
        lines = (self.cleaned_data.get("short_facts_lines") or "").splitlines()
        inst.short_facts = [s.strip() for s in lines if s.strip()]
        if commit:
            inst.save()
        return inst


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    form = ProductAdminForm

    list_display = ("name", "category", "price", "old_price", "on_sale", "image_preview")
    list_filter = ("category", "on_sale")
    search_fields = ("name", "sku")
    autocomplete_fields = ("category",)
    prepopulated_fields = {"slug": ("name",)}
    inlines = [ProductAttributeInline]

    def image_preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" style="height:50px;border-radius:6px;" />', obj.image.url)
        return "—"
    image_preview.short_description = "Фото"

    fieldsets = (
        ("Базовое", {
            "fields": ("category", "name", "slug", "sku", "image")
        }),
        ("Цены", {
            "fields": ("on_sale", "price", "old_price")
        }),
        ("Контент страницы", {
            "fields": ("short_facts_lines", "description", ("volume_ml", "washes_count")),
            "description": "Факты — по одному пункту на строку",
        }),
    )


# =========================
# QUALITY OPTION ADMIN
# =========================

@admin.register(QualityOption)
class QualityOptionAdmin(admin.ModelAdmin):
    list_display = ("value", "quality")
    list_filter = ("quality__category", "quality")
    search_fields = ("value", "quality__name")


# =========================
# CONTACT INFO (SINGLETON)
# =========================

class ContactInfoForm(forms.ModelForm):
    work_hours_lines = forms.CharField(
        label="Режим работы (по строке на каждую)",
        widget=forms.Textarea, required=False
    )

    class Meta:
        model = ContactInfo
        exclude = ("work_hours",)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            self.fields["work_hours_lines"].initial = "\n".join(self.instance.work_hours or [])

    def save(self, commit=True):
        self.instance.work_hours = [
            s.strip() for s in (self.cleaned_data.get("work_hours_lines") or "").splitlines() if s.strip()
        ]
        return super().save(commit)


@admin.register(ContactInfo)
class ContactInfoAdmin(admin.ModelAdmin):
    form = ContactInfoForm
    list_display = ("phone_main", "address", "email")

    # Разрешаем создать только одну запись контактов
    def has_add_permission(self, request):
        return not ContactInfo.objects.exists()

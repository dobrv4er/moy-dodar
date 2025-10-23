from django.contrib import admin
from django.core.exceptions import ValidationError
from django.forms.models import BaseInlineFormSet
from django import forms

from .models import Category, Quality, QualityOption, Product, ProductAttribute


# --- Инлайн для вариантов значений (CHOICE) ---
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


# --- Ограничиваем количество качеств на категорию (не более 4) ---
class FourQualitiesInlineFormSet(BaseInlineFormSet):
    def clean(self):
        super().clean()
        count = 0
        for form in self.forms:
            if not hasattr(form, "cleaned_data"):
                continue
            if form.cleaned_data.get("DELETE"):
                continue
            name = form.cleaned_data.get("name")
            if name:
                count += 1
        if count > 4:
            raise ValidationError("У категории может быть не более 4 качеств. Сейчас: %d." % count)
        # Если хочешь требовать ровно 4, раскомментируй:
        # if count != 4:
        #     raise ValidationError("У категории должно быть ровно 4 качества. Сейчас: %d." % count)


class QualityInline(admin.TabularInline):
    model = Quality
    extra = 4  # сразу видны 4 строки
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


# --- Форма для значения атрибута ---
class ProductAttributeForm(forms.ModelForm):
    class Meta:
        model = ProductAttribute
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Если редактируем существующую строку, сузим варианты по выбранному качеству
        if self.instance and self.instance.pk and self.instance.quality_id:
            self.fields["option"].queryset = QualityOption.objects.filter(quality=self.instance.quality)


class ProductAttributeInline(admin.TabularInline):
    model = ProductAttribute
    form = ProductAttributeForm
    extra = 0
    autocomplete_fields = ("quality", "option")
    verbose_name = "Значение качества"
    verbose_name_plural = "Значения качеств (по одному на каждое качество категории)"

    # Показываем только качества выбранной категории товара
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


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "price", "attrs_summary")
    list_filter = ("category",)
    search_fields = ("name", "sku")
    autocomplete_fields = ("category",)
    prepopulated_fields = {"slug": ("name",)}
    inlines = [ProductAttributeInline]

@admin.register(QualityOption)
class QualityOptionAdmin(admin.ModelAdmin):
    list_display = ("value", "quality")
    list_filter = ("quality__category", "quality")
    search_fields = ("value", "quality__name")  
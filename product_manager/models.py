from django.db import models
from django.utils.text import slugify


class QualityDataType(models.TextChoices):
    TEXT = "TEXT", "Текст"
    INTEGER = "INTEGER", "Целое число"
    DECIMAL = "DECIMAL", "Десятичное число"
    BOOL = "BOOL", "Да/Нет"
    CHOICE = "CHOICE", "Справочник (варианты)"


class Category(models.Model):
    name = models.CharField("Название", max_length=200, unique=True)
    slug = models.SlugField("Слаг", max_length=200, unique=True, blank=True)

    class Meta:
        verbose_name = "Категория"
        verbose_name_plural = "Категории"
        ordering = ["name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class Quality(models.Model):
    category = models.ForeignKey(
        Category, on_delete=models.CASCADE, related_name="qualities", verbose_name="Категория"
    )
    name = models.CharField("Название качества", max_length=200)
    slug = models.SlugField("Слаг", max_length=200, blank=True)
    data_type = models.CharField(
        "Тип данных", max_length=10, choices=QualityDataType.choices, default=QualityDataType.TEXT
    )

    class Meta:
        verbose_name = "Качество (атрибут)"
        verbose_name_plural = "Качества"
        unique_together = ("category", "name")
        ordering = ["category", "name"]

    def __str__(self):
        return f"{self.category.name}: {self.name}"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class QualityOption(models.Model):
    quality = models.ForeignKey(
        Quality, on_delete=models.CASCADE, related_name="options", verbose_name="Качество"
    )
    value = models.CharField("Значение", max_length=200)

    class Meta:
        verbose_name = "Вариант значения"
        verbose_name_plural = "Варианты значений"
        unique_together = ("quality", "value")
        ordering = ["quality", "value"]

    def __str__(self):
        return self.value


class Product(models.Model):
    category = models.ForeignKey(
        Category, on_delete=models.PROTECT, related_name="products", verbose_name="Категория"
    )
    name = models.CharField("Название товара", max_length=255)
    slug = models.SlugField("Слаг", max_length=255, blank=True, unique=True)
    sku = models.CharField("Артикул", max_length=64, blank=True)

    image = models.ImageField("Фото", upload_to="products/", blank=True, null=True)

    # карточка/цены
    on_sale = models.BooleanField("По акции", default=False)
    old_price = models.DecimalField("Старая цена, ₽", max_digits=10, decimal_places=2, blank=True, null=True)
    price = models.DecimalField("Цена, ₽", max_digits=10, decimal_places=2, null=True, blank=True)

    # НОВОЕ: контент страницы товара
    short_facts = models.JSONField(
        "Короткие факты (список строк)",
        default=list, blank=True,
        help_text="Каждый пункт с новой строки в админке."
    )
    description = models.TextField("Полное описание", blank=True)
    volume_ml = models.IntegerField("Объём, мл", blank=True, null=True)
    washes_count = models.IntegerField("Количество стирок/циклов", blank=True, null=True)

    class Meta:
        verbose_name = "Товар"
        verbose_name_plural = "Товары"
        ordering = ["name"]
        indexes = [models.Index(fields=["category", "name"])]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def attrs_summary(self):
        parts = []
        for pv in self.attributes.select_related("quality", "option"):
            parts.append(f"{pv.quality.name}: {pv.get_value_display()}")
        return "; ".join(parts) if parts else "—"
    attrs_summary.short_description = "Характеристики"




class ProductAttribute(models.Model):
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="attributes", verbose_name="Товар"
    )
    quality = models.ForeignKey(
        Quality, on_delete=models.PROTECT, related_name="product_values", verbose_name="Качество"
    )

    value_text = models.CharField("Текст", max_length=255, blank=True, help_text="Для TEXT/Размер/Цвет и т.п.")
    value_int = models.IntegerField("Целое", null=True, blank=True, help_text="Для INTEGER (например, объём в мл)")
    value_decimal = models.DecimalField(
        "Десятичное", max_digits=10, decimal_places=2, null=True, blank=True, help_text="Для DECIMAL (л, pH, и т.п.)"
    )
    value_bool = models.BooleanField("Да/Нет", null=True, blank=True, help_text="Для BOOL")
    option = models.ForeignKey(
        QualityOption, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Вариант (для CHOICE)"
    )

    class Meta:
        verbose_name = "Значение качества"
        verbose_name_plural = "Значения качеств"
        unique_together = ("product", "quality")

    def __str__(self):
        return f"{self.product.name} — {self.quality.name}: {self.get_value_display()}"

    def clean(self):
        dtype = self.quality.data_type
        # обнуляем поля, не относящиеся к типу
        if dtype != QualityDataType.TEXT:
            self.value_text = ""
        if dtype != QualityDataType.INTEGER:
            self.value_int = None
        if dtype != QualityDataType.DECIMAL:
            self.value_decimal = None
        if dtype != QualityDataType.BOOL:
            self.value_bool = None
        if dtype != QualityDataType.CHOICE:
            self.option = None

    def get_value_display(self):
        dtype = self.quality.data_type
        if dtype == QualityDataType.TEXT:
            return self.value_text or ""
        if dtype == QualityDataType.INTEGER:
            return str(self.value_int) if self.value_int is not None else ""
        if dtype == QualityDataType.DECIMAL:
            return str(self.value_decimal) if self.value_decimal is not None else ""
        if dtype == QualityDataType.BOOL:
            return "Да" if self.value_bool else "Нет"
        if dtype == QualityDataType.CHOICE:
            return self.option.value if self.option_id else ""
        return ""

class ContactInfo(models.Model):
    phone_main = models.CharField("Основной телефон", max_length=50)
    phone_alt = models.CharField("Доп. телефон", max_length=50, blank=True)
    address = models.CharField("Адрес", max_length=255)
    schedule_note = models.CharField("Примечание к графику", max_length=255, blank=True)
    work_hours = models.JSONField("Режим работы (список строк)", default=list, blank=True)
    tg_handle = models.CharField("Telegram", max_length=50, blank=True)
    email = models.EmailField("E-mail", blank=True)

    class Meta:
        verbose_name = "Контакты"
        verbose_name_plural = "Контакты"

    def __str__(self):
        return "Контакты сайта"

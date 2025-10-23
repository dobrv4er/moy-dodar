from django.shortcuts import render, get_object_or_404
from .models import Product, Category

def index(request):
    return render(request, 'index.html')

def cleaning_offices(request):
    return render(request, 'cleaning_offices.html')


def cleaning_general_pricing(request):
    return render(request, 'cleaning_general_pricing.html')

def products_list(request):
    products = (
        Product.objects
        .select_related('category')
        .prefetch_related('attributes__quality', 'attributes__option')
        .order_by('name')
    )
    return render(request, 'products_list.html', {'products': products})

def products_by_category(request, slug):
    category = get_object_or_404(Category, slug=slug)
    products = (Product.objects
                .filter(category=category)
                .select_related('category')
                .prefetch_related('attributes__quality', 'attributes__option')
                .order_by('name'))
    ctx = {
        'products': products,
        'category': category,
    }
    return render(request, 'products_category.html', ctx)

def contacts(request):
    ctx = {
        "phone_main": "(342) 214-46-97",
        "phone_alt": "+7 933 344-91-50",
        "address": "г. Пермь, Луначарского 51",
        "schedule_note": "без выходных",
        "work_hours": [
            "пн–пт 11:00–20:00",
            "сб–вс 12:00–19:00",
        ],
        "tg_handle": "MoyDod",
        "email": "moydodyr1@perm.raid.ru",
        "delivery_text": (
            "Доставка осуществляется в пределах г. Перми "
            "(отдалённые районы по договорённости). "
            "При заказе от 2000 руб. доставка по Перми БЕСПЛАТНАЯ"
        ),
    }
    return render(request, "contacts.html", ctx)
from django.shortcuts import render, redirect  
from django.views.decorators.http import require_POST
from .models import Product, Category, ContactInfo
from .cart import Cart
from django.template.loader import render_to_string
from django.http import HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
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

def product_detail(request, slug):
    product = get_object_or_404(
        Product.objects.select_related("category").prefetch_related("attributes__quality", "attributes__option"),
        slug=slug
    )
    return render(request, "product_detail.html", {"p": product})


def contacts(request):
    info, _ = ContactInfo.objects.get_or_create(
        pk=1,
        defaults={
            "phone_main": "(342) 214-46-97",
            "phone_alt": "+7 933 344-91-50",
            "address": "г. Пермь, Луначарского 51",
            "schedule_note": "без выходных",
            "work_hours": ["пн–пт 11:00–20:00", "сб–вс 12:00–19:00"],
            "tg_handle": "MoyDod",
            "email": "moydodyr1@perm.raid.ru",
        },
    )
    ctx = {
        "phone_main": info.phone_main,
        "phone_alt": info.phone_alt,
        "address": info.address,
        "schedule_note": info.schedule_note,
        "work_hours": info.work_hours or [],
        "tg_handle": info.tg_handle,
        "email": info.email,
    }
    return render(request, "contacts.html", ctx)


def cart_detail(request):
    cart = Cart(request)
    context = {
        "cart_items": list(cart.items()),
        "total_qty": cart.total_qty(),
        "total_price": cart.total_price(),
    }
    return render(request, "cart.html", context)

@require_POST
def cart_add(request, product_id: int):
    cart = Cart(request)
    qty = int(request.POST.get("qty", 1) or 1)
    cart.add(product_id, qty=qty)
    return redirect("cart_detail")

@require_POST
def cart_set_qty(request, product_id: int):
    cart = Cart(request)
    qty = int(request.POST.get("qty", 1) or 1)
    cart.add(product_id, qty=qty, override=True)
    return redirect("cart_detail")

@require_POST
def cart_remove(request, product_id: int):
    cart = Cart(request)
    cart.remove(product_id)
    return redirect("cart_detail")

@require_POST
def cart_clear(request):
    cart = Cart(request)
    cart.clear()
    return redirect("cart_detail")    

def products_search(request):
    q = (request.GET.get("q") or "").strip()
    qs = (
        Product.objects
        .select_related("category")
        .prefetch_related("attributes__quality", "attributes__option")
        .order_by("name")
    )
    if q:
        qs = qs.filter(name__icontains=q)  # по названию; при желании добавим sku/category и т.д.

    html = render_to_string("partials/_search_results.html", {"results": qs}, request=request)
    return HttpResponse(html)
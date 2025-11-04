# product_manager/cart.py
from decimal import Decimal
from django.conf import settings
from product_manager.models import Product

CART_SESSION_ID = getattr(settings, "CART_SESSION_ID", "cart")

class Cart:
    def __init__(self, request):
        self.session = request.session
        cart = self.session.get(CART_SESSION_ID)
        if not cart:
            cart = self.session[CART_SESSION_ID] = {}
        self.cart = cart

    def add(self, product_id, qty=1, override=False):
        pid = str(product_id)
        item = self.cart.get(pid, {"qty": 0})
        item["qty"] = qty if override else item["qty"] + qty
        if item["qty"] <= 0:
            self.cart.pop(pid, None)
        else:
            self.cart[pid] = item
        self.save()

    def remove(self, product_id):
        pid = str(product_id)
        if pid in self.cart:
            del self.cart[pid]
            self.save()

    def clear(self):
        self.session[CART_SESSION_ID] = {}
        self.save()

    def save(self):
        self.session.modified = True

    # материализуем товары из БД + цены
    def items(self):
        pids = [int(pid) for pid in self.cart.keys()]
        products = {p.id: p for p in Product.objects.filter(id__in=pids)}
        for pid, data in self.cart.items():
            p = products.get(int(pid))
            if not p:
                continue
            price = Decimal(p.price or 0)
            qty = int(data["qty"])
            yield {
                "product": p,
                "qty": qty,
                "price": price,
                "line_total": price * qty,
            }

    def total_qty(self):
        return sum(int(d["qty"]) for d in self.cart.values())

    def total_price(self):
        from decimal import Decimal
        return sum((Decimal((Product.objects.get(id=int(pid)).price or 0)) * int(d["qty"]))
                   for pid, d in self.cart.items())

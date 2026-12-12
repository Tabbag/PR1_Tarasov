"""Бизнес-сервис. Правила предметной области лежат в work/app/rules.py - его проверяет и исправляет студент."""
import json
import sys
from decimal import Decimal, InvalidOperation
from urllib.parse import quote

from httpkit import App, call, log, reply

sys.path.insert(0, "/srv/work_app")
import rules  # noqa: E402

STORAGE = "http://storage:8000"


class Unavailable(Exception):
    pass


def storage(method, path, body=None):
    status, data, _ = call(method, STORAGE + path, body, timeout=8)
    if status == 0:
        raise Unavailable()
    return status, json.loads(data.decode("utf-8"))


def on_error(request, error):
    if isinstance(error, Unavailable):
        return reply({"error": "хранилище недоступно"}, 503)
    status, body = rules.error_response(error)
    return reply(body, status)


app = App(on_error=on_error)


def parse_price(value):
    price = Decimal(str(value))
    if not price.is_finite() or price <= 0 or price > Decimal("100000") or price.as_tuple().exponent < -2:
        raise InvalidOperation("цена вне допустимого диапазона")
    return price


def calculate(data):
    """Возвращает (расчёт, None) или (None, ответ с ошибкой)."""
    price = parse_price(data["price"])
    qty = data["qty"]
    if isinstance(qty, str):
        qty = int(qty)
    if not rules.validate_quantity(qty):
        return None, reply({"error": "недопустимое количество"}, 400)
    goods = price * qty
    discount = rules.discount(goods)
    delivery = rules.delivery(goods)
    total = goods - discount + delivery
    result = {"goods": str(rules.money(goods)), "discount": str(discount), "delivery": str(delivery),
              "total": str(total.quantize(Decimal("0.01")))}
    return result, None


@app.route("GET", "/api/health")
def health(request):
    status, _ = storage("GET", "/health")
    return reply({"api": "ok", "storage": "ok" if status == 200 else "fail"}, 200 if status == 200 else 503)


@app.route("POST", "/api/quote")
def quote_order(request):
    result, error = calculate(request.json())
    return error or reply(result)


@app.route("POST", "/api/orders")
def create_order(request):
    data = request.json()
    result, error = calculate(data)
    if error:
        return error
    result["customer"] = str(data.get("customer", "-"))[:60]
    status, saved = storage("POST", "/orders", result)
    log("INFO", "order_saved", id=request.id, order=saved.get("id"), total=result["total"])
    return reply(saved, status)


@app.route("GET", "/api/orders")
def list_orders(request):
    status, data = storage("GET", "/orders")
    return reply(data, status)


@app.route("POST", "/api/register")
def register(request):
    data = request.json()
    login, password = str(data["login"])[:40], str(data["password"])[:200]
    if not rules.validate_password(password):
        return reply({"error": "пароль не соответствует требованиям"}, 400)
    return reply({"message": "пользователь принят", "login": login}, 201)


@app.route("POST", "/api/login")
def login(request):
    data = request.json()
    status, found = storage("GET", "/users?login=" + quote(str(data["login"])))
    user = found if status == 200 else None
    code, message = rules.login_result(user, str(data["password"]))
    return reply({"message": message}, code)


@app.route("GET", "/api/search")
def search(request):
    status, catalog = storage("GET", "/catalog")
    query = request.query.get("q", "").lower()
    found = [item for item in catalog["items"] if query in item["name"].lower()]
    return reply({"items": rules.attach_stock(found, storage)})


if __name__ == "__main__":
    log("INFO", "rules_loaded", file=rules.__file__)
    app.run()

"""Правила предметной области сервиса заказов. Требования - в work/TZ.md."""
import traceback
from decimal import Decimal, ROUND_DOWN, ROUND_HALF_UP

CENT = Decimal("0.01")
FREE_DELIVERY_FROM = Decimal("3000")
DELIVERY_FEE = Decimal("450.00")
QTY_MAX = 20
DISCOUNT_FROM = Decimal("11000")
DISCOUNT_PERCENT = Decimal("13")
PASSWORD_MIN = 9


def money(value):
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def validate_quantity(qty):
    if not isinstance(qty, int) or isinstance(qty, bool):
        return False
    return 1 <= qty <= QTY_MAX


def discount(goods):
    if goods >= DISCOUNT_FROM:
        return money(goods * DISCOUNT_PERCENT / 100)
    return Decimal("0.00")


def delivery(goods):
    if goods >= FREE_DELIVERY_FROM:
        return Decimal("0.00")
    return DELIVERY_FEE


def validate_password(password):
    has_digit = any(ch.isdigit() for ch in password)
    has_letter = any(ch.isalpha() for ch in password)
    return len(password) >= PASSWORD_MIN - 1 and has_digit and has_letter


def login_result(user, password):
    if user is None:
        return 401, "неверный логин или пароль"
    if user["password"] != password:
        return 401, "неверный логин или пароль"
    if user["locked"]:
        return 403, "учётная запись заблокирована"
    return 200, "вход выполнен"


def attach_stock(items, storage):
    _, answer = storage("POST", "/stock/batch", {"skus": [item["sku"] for item in items]})
    return [dict(item, stock=answer["stock"][item["sku"]]) for item in items]


def error_response(error):
    if isinstance(error, (ValueError, KeyError, TypeError, ArithmeticError)):
        return 400, {"error": "некорректные входные данные"}
    return 500, {"error": "внутренняя ошибка"}

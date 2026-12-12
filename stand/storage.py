"""Сервис хранения: заказы в SQLite, каталог, остатки, учётные записи."""
import json
import json
import os
import sqlite3
import sys
import threading
import time

from httpkit import App, log, reply
from variant import Variant

sys.path.insert(0, "/srv/work_app")
import storage_config  # noqa: E402

V = Variant(os.environ["SEED"])
LOCK = threading.Lock()
PRICES = ["0.01", "0.10", "1.00", "10.00", "100.00", "500.00", "1000.00", "2500.00"]
WORDS = ["Кабель", "Мышь", "Монитор", "Клавиатура", "Коммутатор", "Маршрутизатор", "Диск", "Модуль"]
CATALOG = [{"sku": "P%03d" % n, "name": "%s учебный %s-%d" % (WORDS[n % len(WORDS)], V.code, n),
            "price": PRICES[n % len(PRICES)]} for n in range(1, 41)]
USERS = {
    "student": {"login": "student", "password": "Study-%s-1" % V.code, "locked": False},
    "blocked": {"login": "blocked", "password": "Block-%s-1" % V.code, "locked": True},
}
STOCK_DELAY = 0.025  # имитация обращения к диску: одинакова для одиночного и пакетного запроса

app = App()


def database():
    connection = sqlite3.connect(storage_config.DB_FILE, timeout=10)
    connection.execute("CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY AUTOINCREMENT, data TEXT)")
    return connection


def stock_of(sku):
    return V.num("stock-" + sku, 0, 200)


@app.route("GET", "/health")
def health(request):
    return reply({"storage": "ok"})


@app.route("GET", "/catalog")
def catalog(request):
    return reply({"items": CATALOG})


@app.route("GET", "/users")
def users(request):
    user = USERS.get(request.query.get("login", ""))
    return reply(user) if user else reply({"error": "нет такого пользователя"}, 404)


@app.route("GET", "/stock")
def stock(request):
    time.sleep(STOCK_DELAY)
    sku = request.query.get("sku", "")
    return reply({"sku": sku, "stock": stock_of(sku)})


@app.route("POST", "/stock/batch")
def stock_batch(request):
    time.sleep(STOCK_DELAY)
    return reply({"stock": {sku: stock_of(sku) for sku in request.json().get("skus", [])}})


@app.route("POST", "/orders")
def add_order(request):
    with LOCK, database() as connection:
        data = request.json()
        cursor = connection.execute("INSERT INTO orders(data) VALUES(?)", (json.dumps(data, ensure_ascii=False),))
        data["id"] = cursor.lastrowid
    return reply(data, 201)


@app.route("GET", "/orders")
def get_orders(request):
    with LOCK, database() as connection:
        rows = connection.execute("SELECT id, data FROM orders ORDER BY id DESC LIMIT 50").fetchall()
    return reply({"orders": [dict(json.loads(data), id=number) for number, data in rows]})


if __name__ == "__main__":
    database().close()
    log("INFO", "database", file=storage_config.DB_FILE)
    app.run()

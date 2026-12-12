"""Настройки практической работы 1. Менять этот файл не нужно."""
import ast
import csv
import os
import subprocess
import sys
import time

import labkit as kit

LAB = "pr1"
NUMBER = 1
TITLE = "Качество программного средства: приёмочное тестирование многоуровневого сервиса заказов"
MIN_COMMITS = 8
HEALTH = "/api/health"
THEORY_COUNT = 6
THEORY_QUESTIONS = [
    "Дайте определение качества программного средства. Чем заявленные потребности отличаются от подразумеваемых?",
    "Назовите четыре уровня модели качества и приведите пример для каждого из своего стенда.",
    "Чем внутреннее качество отличается от внешнего и от качества в использовании?",
    "Из каких подхарактеристик состоит надёжность? Приведите пример нарушения каждой.",
    "Что означает коэффициент готовности и почему каждая следующая девятка дороже предыдущей?",
    "Чем тестирование отличается от доказательства отсутствия ошибок? Назовите три принципа тестирования.",
    "Назовите уровни тестирования и что проверяет каждый.",
    "Чем нагрузочное тестирование отличается от стресс-тестирования? Что такое регрессионное тестирование?",
    "Чем чёрный ящик отличается от белого и серого? Какой метод вы применяли и когда?",
    "Объясните критерии покрытия операторов, ветвей и условий на функции из своего rules.py.",
    "Чем серьёзность дефекта отличается от приоритета? Приведите пример, когда они не совпадают.",
    "Что такое матрица трассируемости и зачем она нужна?",
    "Что такое критерии приёмки и выхода из тестирования? Приведите три примера.",
    "Что делать, если тест показал расхождение с ТЗ, но вы подозреваете, что неверно само требование?",
]

DEFECTS = ["T-1", "T-2", "T-3", "T-4", "T-5", "T-6", "T-7", "T-8", "T-9"]
DEFECT_COUNT = 5
CHARACTERISTIC_QUESTIONS = ["T-1", "T-2", "T-4", "T-5", "T-6", "T-7", "T-8"]


def params(v):
    return {
        "free": v.num("free", 2000, 5000, 500),
        "fee": v.num("fee", 300, 700, 50),
        "qmax": v.num("qmax", 20, 60, 5),
        "dfrom": v.num("dfrom", 6000, 12000, 1000),
        "pct": v.choice("pct", [5, 7, 9, 11, 13, 15]),
        "pmin": v.num("pmin", 8, 12),
        "tlimit": v.num("tlimit", 400, 800, 100),
        "calc_price": v.choice("calc_price", ["100.00", "500.00", "1000.00"]),
        "calc_qty": v.num("calc_qty", 12, 19),
        "mtbf": v.num("mtbf", 120, 900, 10),
        "mttr": v.num("mttr", 2, 12),
    }


def defects(v):
    return v.sample("defects", DEFECTS, DEFECT_COUNT)


def env(v):
    return {"PORT": v.port("port", 0)}


# ------------------------------------------------------------ генерация файлов студента

def rules_source(v):
    p, bad = params(v), set(defects(v))
    t1 = ">" if "T-1" in bad else ">="
    if "T-2" in bad:
        t2 = v.choice("t2", ["1 <= qty < QTY_MAX", "0 <= qty <= QTY_MAX"])
    else:
        t2 = "1 <= qty <= QTY_MAX"
    t3 = ">" if "T-3" in bad else ">="
    t4 = "PASSWORD_MIN - 1" if "T-4" in bad else "PASSWORD_MIN"
    t7 = "ROUND_DOWN" if "T-7" in bad else "ROUND_HALF_UP"
    if "T-5" in bad:
        search = '''    result = []
    for item in items:
        _, answer = storage("GET", "/stock?sku=" + item["sku"])
        result.append(dict(item, stock=answer["stock"]))
    return result'''
    else:
        search = '''    _, answer = storage("POST", "/stock/batch", {"skus": [item["sku"] for item in items]})
    return [dict(item, stock=answer["stock"][item["sku"]]) for item in items]'''
    if "T-6" in bad:
        errors = '''    return 500, {"error": repr(error), "trace": traceback.format_exc().splitlines()}'''
    else:
        errors = '''    if isinstance(error, (ValueError, KeyError, TypeError, ArithmeticError)):
        return 400, {"error": "некорректные входные данные"}
    return 500, {"error": "внутренняя ошибка"}'''
    locked = '''    if user["locked"]:
        return 403, "учётная запись заблокирована"'''
    wrong = '''    if user["password"] != password:
        return 401, "неверный логин или пароль"'''
    order = [wrong, locked] if "T-9" in bad else [locked, wrong]
    return '''"""Правила предметной области сервиса заказов. Требования - в work/TZ.md."""
import traceback
from decimal import Decimal, ROUND_DOWN, ROUND_HALF_UP

CENT = Decimal("0.01")
FREE_DELIVERY_FROM = Decimal("%(free)d")
DELIVERY_FEE = Decimal("%(fee)d.00")
QTY_MAX = %(qmax)d
DISCOUNT_FROM = Decimal("%(dfrom)d")
DISCOUNT_PERCENT = Decimal("%(pct)d")
PASSWORD_MIN = %(pmin)d


def money(value):
    return value.quantize(CENT, rounding=%(t7)s)


def validate_quantity(qty):
    if not isinstance(qty, int) or isinstance(qty, bool):
        return False
    return %(t2)s


def discount(goods):
    if goods %(t3)s DISCOUNT_FROM:
        return money(goods * DISCOUNT_PERCENT / 100)
    return Decimal("0.00")


def delivery(goods):
    if goods %(t1)s FREE_DELIVERY_FROM:
        return Decimal("0.00")
    return DELIVERY_FEE


def validate_password(password):
    has_digit = any(ch.isdigit() for ch in password)
    has_letter = any(ch.isalpha() for ch in password)
    return len(password) >= %(t4)s and has_digit and has_letter


def login_result(user, password):
    if user is None:
        return 401, "неверный логин или пароль"
%(first)s
%(second)s
    return 200, "вход выполнен"


def attach_stock(items, storage):
%(search)s


def error_response(error):
%(errors)s
''' % dict(p, t1=t1, t2=t2, t3=t3, t4=t4, t7=t7, search=search, errors=errors, first=order[0], second=order[1])


def storage_source(v):
    path = "/tmp/orders.db" if "T-8" in defects(v) else "/data/orders.db"
    return '''"""Настройки сервиса хранения. Каталог /data подключён как том Docker."""
DB_FILE = "%s"
''' % path


def tz_text(v):
    p = params(v)
    return """# Техническое задание: сервис заказов (вариант %(code)s)

Это эталон. Всё, что расходится с этим документом, - дефект.

| № | Требование | Как проверить |
|---|---|---|
| T-1 | Доставка бесплатна при сумме товаров от %(free)d руб. включительно, иначе стоит %(fee)d.00 руб. | POST /api/quote |
| T-2 | Количество в позиции - целое от 1 до %(qmax)d включительно, иначе ответ 400 | POST /api/quote |
| T-3 | При сумме товаров от %(dfrom)d руб. включительно даётся скидка %(pct)d%% на товары. Итог = товары - скидка + доставка; доставка определяется по сумме до скидки | POST /api/quote |
| T-4 | Пароль не короче %(pmin)d символов и содержит хотя бы одну букву и одну цифру, иначе 400 | POST /api/register |
| T-5 | 95-й процентиль времени ответа поиска не более %(tlimit)d мс при 20 одновременных запросах | GET /api/search?q= |
| T-6 | На некорректный ввод - ответ 400 с понятным сообщением без внутренних подробностей (трассировки, пути, имена исключений) | POST /api/quote с буквами вместо чисел |
| T-7 | Скидка округляется до копеек по правилу "половина вверх" (0,005 -> 0,01) | POST /api/quote |
| T-8 | Оформленные заказы сохраняются после пересоздания сервиса storage | POST /api/orders, docker compose up -d --force-recreate storage |
| T-9 | Вход: заблокированная учётная запись всегда получает 403 "учётная запись заблокирована" независимо от пароля; неверный пароль у активной - 401 "неверный логин или пароль" | POST /api/login |

## Форматы запросов

- /api/quote и /api/orders: `{"price": "100.00", "qty": 3}` - price: цена за штуку (от 0.01 до 100000), qty: количество.
- /api/register и /api/login: `{"login": "...", "password": "..."}`.

## Учётные записи стенда

| Логин | Пароль | Состояние |
|---|---|---|
| student | Study-%(code)s-1 | активна |
| blocked | Block-%(code)s-1 | заблокирована |
""" % dict(p, code=v.code)


TEST_TEMPLATE = '''"""Автотесты требований ТЗ. Запуск: python lab.py test

Один пример дан. Добавьте не меньше 11 своих тестовых методов: каждое требование T-1...T-9
должно проверяться хотя бы одним тестом, границы - по три значения.
"""
import json
import os
import unittest
import urllib.error
import urllib.request

BASE = os.environ.get("BASE_URL", "http://127.0.0.1:%(port)s")


def request(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as response:
            return response.status, json.loads(response.read())
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read())


class QuantityTests(unittest.TestCase):
    def test_tc001_one_item_is_accepted(self):
        """TC-001, T-2: нижняя допустимая граница количества."""
        status, _ = request("POST", "/api/quote", {"price": "10.00", "qty": 1})
        self.assertEqual(status, 200)


if __name__ == "__main__":
    unittest.main()
'''

LOAD_TEMPLATE = '''"""Нагрузочный прогон. Запуск: python lab.py load --requests 100 --concurrency 20"""
import argparse
import concurrent.futures
import os
import time
import urllib.error
import urllib.request

BASE = os.environ.get("BASE_URL", "http://127.0.0.1:%(port)s")


def one_request(path):
    started = time.perf_counter()
    try:
        with urllib.request.urlopen(BASE + path, timeout=60) as response:
            response.read()
            status = response.status
    except urllib.error.HTTPError as error:
        status = error.code
    except Exception:
        status = 0
    return status, (time.perf_counter() - started) * 1000


def percentile(values, percent):
    """Метод ближайшего ранга: элемент отсортированного списка с номером ceil(percent/100 * n), считая с 1."""
    raise NotImplementedError("напишите эту функцию сами")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--path", default="/api/search?q=")
    parser.add_argument("--requests", type=int, default=100)
    parser.add_argument("--concurrency", type=int, default=20)
    args = parser.parse_args()
    started = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(args.concurrency) as pool:
        results = list(pool.map(lambda _: one_request(args.path), range(args.requests)))
    total = time.perf_counter() - started
    times = [ms for _, ms in results]
    errors = sum(1 for status, _ in results if status != 200)
    print("запросов: %%d, одновременно: %%d, ошибок: %%d" %% (len(results), args.concurrency, errors))
    print("пропускная способность: %%.1f запр/с" %% (len(results) / total))
    print("мин %%.0f мс, среднее %%.0f мс, макс %%.0f мс" %% (min(times), sum(times) / len(times), max(times)))
    print("p50 %%.0f мс, p95 %%.0f мс" %% (percentile(times, 50), percentile(times, 95)))


if __name__ == "__main__":
    main()
'''

RELIABILITY_TEMPLATE = '''"""Расчёт показателей надёжности по журналу монитора work/data/monitor.csv.

Напишите программу: прочитайте csv (столбцы time,state,status; time - секунды Unix), найдите периоды
отказов и выведите число отказов n, суммарное время работы и простоя, MTBF, MTTR, A.

Договорённости (одинаковы для всех):
- интервал между двумя соседними замерами относится к состоянию первого из них;
- отказ - переход из ok в fail;
- MTBF = суммарное время работы / n;  MTTR = суммарное время простоя / n;  A = MTBF / (MTBF + MTTR).
"""
'''


def generate(v, root):
    work = root / "work"
    port = env(v)["PORT"]
    kit.write_text(work / "app" / "rules.py", rules_source(v))
    kit.write_text(work / "app" / "storage_config.py", storage_source(v))
    kit.write_text(work / "TZ.md", tz_text(v))
    kit.write_text(work / "tests" / "test_requirements.py", TEST_TEMPLATE % {"port": port})
    kit.write_text(work / "tests" / "load.py", LOAD_TEMPLATE % {"port": port})
    kit.write_text(work / "tests" / "reliability.py", RELIABILITY_TEMPLATE)
    (work / "data").mkdir(parents=True, exist_ok=True)


# ------------------------------------------------------------ вопросы и отчёт

def answer_items(v):
    p = params(v)
    items = [
        ("A01", "Номера требований, которые НЕ выполнялись в исходной версии (через запятую, например T-1, T-4)"),
    ]
    for number, requirement in enumerate(v.sample("chars", CHARACTERISTIC_QUESTIONS, 4), 2):
        items.append(("A%02d" % number, "Характеристика качества по ISO/IEC 25010, которую в первую очередь "
                      "проверяет требование %s (название одной из восьми)" % requirement))
    items += [
        ("A06", "Значения количества, которые надо проверить по граничным значениям для T-2 "
                "(шесть чисел через запятую)"),
        ("A07", "Итог по ТЗ для заказа price = %s, qty = %d (руб.)" % (p["calc_price"], p["calc_qty"])),
        ("A08", "p95 поиска до исправлений, мс (ваш замер, 100 запросов по 20)"),
        ("A09", "p95 поиска после исправлений, мс (ваш замер)"),
        ("A10", "Число отказов n по журналу монитора"),
        ("A11", "MTBF по журналу монитора, с"),
        ("A12", "MTTR по журналу монитора, с"),
        ("A13", "Коэффициент готовности A по журналу монитора (доля, 3 знака)"),
        ("A14", "Задача: MTBF = %d ч, MTTR = %d ч. Коэффициент готовности (доля, 4 знака)" % (p["mtbf"], p["mttr"])),
        ("A15", "Для той же задачи: простой за год (8760 ч), часов, 1 знак"),
        ("A16", "Короткий хеш коммита, исправившего первый из найденных вами дефектов"),
        ("A17", "X-Request-Id запроса, которым вы воспроизвели самый серьёзный дефект"),
    ]
    return items


def report_sections(v):
    return [
        {"title": "1. Изучение стенда",
         "text": "Перечислите команды, которыми вы изучали стенд, и что узнали из каждой. Объясните, почему "
                 "с хоста нельзя обратиться к api и storage напрямую.\n\n" + kit.fill("текст и команды"),
         "screens": ["S01", "S02", "S03"]},
        {"title": "2. Модель качества для этого сервиса",
         "text": kit.empty_table(["Требование", "Характеристика", "Подхарактеристика", "Метрика",
                                  "Что измеряли"], 9, "T-%d")},
        {"title": "3. Тест-дизайн",
         "text": "Эквивалентные классы и граничные значения для T-1, T-2, T-3, T-4:\n\n"
                 + kit.empty_table(["Требование", "Класс", "Допустимый?", "Представитель", "Граничные значения"], 10)
                 + "\n\nПокрытие функции login_result: какие тесты дают покрытие ветвей, а какие - только "
                   "операторов.\n\n" + kit.fill("разбор"),
         "screens": ["H02"]},
        {"title": "4. Тест-кейсы (составлены ДО запуска)",
         "text": kit.empty_table(["ID", "Требование", "Шаги и входные данные", "Ожидаемый результат",
                                  "Фактический результат", "Статус"], 12, "TC-%03d")},
        {"title": "5. Прогон автотестов на исходной версии",
         "text": "Сколько тестов запущено, сколько упало, какие требования затронуты.\n\n" + kit.fill("итог"),
         "screens": ["S04"]},
        {"title": "6. Отчёты о дефектах",
         "text": "\n\n".join(
             "### Дефект %d\n\n%s" % (n, kit.md_table(["Поле", "Значение"], [
                 [field, kit.fill("...")] for field in [
                     "Заголовок", "Нарушенное требование", "Окружение (версия коммита, ОС)",
                     "Шаги воспроизведения (команды)", "Фактический результат", "Ожидаемый результат",
                     "X-Request-Id и строка журнала сервиса", "Серьёзность и почему",
                     "Приоритет и почему", "Дефект, ошибка, отказ: что здесь что",
                     "Причина в коде (файл, строка)", "Коммит исправления"]]))
             for n in range(1, DEFECT_COUNT + 1)),
         "screens": ["S05", "S06"]},
        {"title": "7. Нагрузочное тестирование",
         "text": "Код вашей функции percentile:\n\n```\n[ЗАПОЛНИТЬ: код]\n```\n\n"
                 + kit.md_table(["Прогон", "Одновременно", "p50, мс", "p95, мс", "Макс, мс", "Запр/с", "Ошибок"],
                                [[name] + [kit.fill("...")] * 6 for name in
                                 ["до, 1 поток", "до, 20", "после, 1 поток", "после, 20", "после, 100 (стресс)"]])
                 + "\n\nОбъясните, почему время изменилось: сколько обращений api делает к storage на один "
                   "поиск до и после (докажите строками журнала).\n\n" + kit.fill("объяснение"),
         "screens": ["S07", "S08"]},
        {"title": "8. Исправление дефектов и git",
         "text": "Схема веток и по одному фрагменту `git diff` на каждый дефект с объяснением.\n\n"
                 + kit.fill("diff и объяснения"),
         "screens": ["S09"]},
        {"title": "9. Повторное и регрессионное тестирование",
         "screens": ["S10", "S11"]},
        {"title": "10. Сравнение с ТЗ: трассируемость и вердикт",
         "text": kit.empty_table(["Требование", "Тест-кейсы", "Факт до", "Факт после", "Вывод", "Действие"],
                                 9, "T-%d") + "\n\nЗаключение о приёмке: принимается ли продукт, по каким "
                 "критериям, что остаётся риском.\n\n" + kit.fill("заключение, не менее 5 предложений")},
        {"title": "11. Надёжность по собственным измерениям",
         "text": kit.empty_table(["Отказ №", "Что вы сделали", "Начало", "Конец", "Длительность, с"], 3, "%d")
                 + "\n\nКод reliability.py и его вывод:\n\n```\n[ЗАПОЛНИТЬ: код и вывод]\n```\n\n"
                   "Какие характеристики качества затронул каждый отказ?\n\n" + kit.fill("анализ"),
         "screens": ["S12", "H03"]},
    ]


def SCREENS(v):
    p = params(v)
    return [
        ("H01", "От руки: схема стенда (3 сервиса, 2 сети, том, порт)"),
        ("H02", "От руки: таблица решений для T-9 и граничные значения для T-1 (%d руб.) и T-2" % p["free"]),
        ("H03", "От руки: расчёт MTBF, MTTR, A по вашему журналу и задача A14-A15"),
        ("S01", "Вывод python lab.py ps - все контейнеры работают"),
        ("S02", "Браузер: страница стенда с вашим ФИО и результат расчёта заказа"),
        ("S03", "Вывод docker network inspect pr1_back (видны контейнеры сети и признак internal)"),
        ("S04", "python lab.py test на исходной версии: упавшие тесты"),
        ("S05", "Воспроизведение самого серьёзного дефекта командой python lab.py req (виден X-Request-Id)"),
        ("S06", "docker compose logs api: строка журнала с тем же X-Request-Id"),
        ("S07", "Нагрузочный прогон ДО исправлений"),
        ("S08", "Нагрузочный прогон ПОСЛЕ исправлений"),
        ("S09", "git log --oneline --graph --all: ветки исправлений и слияния"),
        ("S10", "python lab.py test после исправлений: все тесты пройдены"),
        ("S11", "Заказ виден после пересоздания storage (--force-recreate)"),
        ("S12", "python lab.py monitor: переходы ok -> fail -> ok"),
    ]


# ------------------------------------------------------------ команды

def tests_env(ctx):
    return dict(os.environ, BASE_URL=ctx.base_url, PYTHONIOENCODING="utf-8")


def cmd_test(ctx, args):
    proc = kit.run([sys.executable, "-m", "unittest", "discover", "-s", "work/tests", "-v"],
                   check=False, capture=True, env=tests_env(ctx), timeout=600)
    print(proc.stdout + proc.stderr)
    lines = proc.stderr.strip().splitlines()
    ran = next((line for line in lines if line.startswith("Ran ")), "")
    ctx.log("test", {"ran": ran, "result": lines[-1] if lines else "", "code": proc.returncode})


def cmd_load(ctx, args):
    proc = kit.run([sys.executable, "work/tests/load.py", "--path", args.path, "--requests", str(args.requests),
                    "--concurrency", str(args.concurrency)], check=False, capture=True, env=tests_env(ctx))
    print(proc.stdout + proc.stderr)
    ctx.log("load", {"concurrency": args.concurrency, "output": proc.stdout.strip().splitlines()[-1:]})


def cmd_monitor(ctx, args):
    path = ctx.work / "data" / "monitor.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    print("Опрос %s/api/health каждую секунду, %d с. Прервать: Ctrl+C" % (ctx.base_url, args.seconds))
    print("В другом окне вызывайте отказы: docker compose stop api / start api / stop storage ...")
    started, samples, previous = time.time(), 0, None
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["time", "state", "status"])
        try:
            while time.time() - started < args.seconds:
                tick = time.time()
                status = kit.http("GET", ctx.base_url + "/api/health", timeout=2)[0]
                state = "ok" if status == 200 else "fail"
                writer.writerow(["%.2f" % tick, state, status])
                handle.flush()
                samples += 1
                mark = "  <-- смена состояния" if previous and previous != state else ""
                print("%s  %-4s  HTTP %s%s" % (time.strftime("%H:%M:%S", time.localtime(tick)), state, status, mark))
                previous = state
                time.sleep(max(0.0, 1.0 - (time.time() - tick)))
        except KeyboardInterrupt:
            print("Остановлено.")
    ctx.log("monitor", {"samples": samples, "seconds": round(time.time() - started)})
    print("Журнал: work/data/monitor.csv (%d замеров)" % samples)


COMMANDS = {
    "test": (cmd_test, "запустить ваши автотесты", []),
    "load": (cmd_load, "нагрузочный прогон", [
        (("--path",), {"default": "/api/search?q="}),
        (("--requests",), {"type": int, "default": 100}),
        (("--concurrency",), {"type": int, "default": 20})]),
    "monitor": (cmd_monitor, "монитор готовности стенда", [(("--seconds",), {"type": int, "default": 180})]),
}


# ------------------------------------------------------------ самопроверка

def count_tests(path):
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except (OSError, SyntaxError):
        return 0
    return sum(isinstance(node, ast.FunctionDef) and node.name.startswith("test") for node in ast.walk(tree))


def outages(path):
    if not path.exists():
        return 0
    with path.open(encoding="utf-8") as handle:
        states = [row["state"] for row in csv.DictReader(handle)]
    return sum(1 for a, b in zip(states, states[1:]) if a == "ok" and b == "fail")


def check(ctx):
    results = []
    status = kit.http("GET", ctx.base_url + "/api/health")[0]
    results.append((status == 200, "стенд отвечает на /api/health"))
    total = sum(count_tests(p) for p in (ctx.work / "tests").glob("test*.py"))
    results.append((total >= 12, "тестовых методов: %d (нужно не меньше 12)" % total))
    code = ("import sys; sys.path.insert(0, 'work/tests'); from load import percentile as p; "
            "d = [15, 3, 9, 1, 7, 11, 5, 13, 19, 17]; sys.exit(0 if (p(d, 50), p(d, 95), p(d, 10)) == (9, 19, 1) else 1)")
    proc = kit.run([sys.executable, "-c", code], check=False, capture=True, env=tests_env(ctx))
    results.append((proc.returncode == 0, "percentile в load.py считает по методу ближайшего ранга"))
    count = outages(ctx.work / "data" / "monitor.csv")
    results.append((count >= 3, "отказов в журнале монитора: %d (нужно не меньше 3)" % count))
    proc = kit.run(["git", "log", "--all", "--merges", "--oneline"], check=False, capture=True)
    merges = len(proc.stdout.split("\n")) - 1 if proc.returncode == 0 else 0
    results.append((merges >= 3, "слияний веток исправлений: %d (нужно не меньше 3)" % merges))
    if status == 200 and total:
        try:
            proc = kit.run([sys.executable, "-m", "unittest", "discover", "-s", "work/tests"],
                           check=False, capture=True, env=tests_env(ctx), timeout=600)
            results.append((proc.returncode == 0, "все ваши тесты проходят на текущей версии"))
        except subprocess.TimeoutExpired:
            results.append((False, "тесты не уложились в 10 минут"))
    return results

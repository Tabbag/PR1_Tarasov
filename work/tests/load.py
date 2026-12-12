"""Нагрузочный прогон. Запуск: python lab.py load --requests 100 --concurrency 20"""
import argparse
import concurrent.futures
import os
import time
import urllib.error
import urllib.request

BASE = os.environ.get("BASE_URL", "http://127.0.0.1:18012")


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
    import math
    ordered = sorted(values)
    index = math.ceil(percent / 100 * len(ordered)) - 1
    return ordered[max(0, index)]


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
    print("запросов: %d, одновременно: %d, ошибок: %d" % (len(results), args.concurrency, errors))
    print("пропускная способность: %.1f запр/с" % (len(results) / total))
    print("мин %.0f мс, среднее %.0f мс, макс %.0f мс" % (min(times), sum(times) / len(times), max(times)))
    print("p50 %.0f мс, p95 %.0f мс" % (percentile(times, 50), percentile(times, 95)))


if __name__ == "__main__":
    main()

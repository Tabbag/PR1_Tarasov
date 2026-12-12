"""Автотесты требований ТЗ. Запуск: python lab.py test

Один пример дан. Добавьте не меньше 11 своих тестовых методов: каждое требование T-1...T-9
должно проверяться хотя бы одним тестом, границы - по три значения.
"""
import json
import os
import subprocess
import time
import unittest
import urllib.error
import urllib.request

BASE = os.environ.get("BASE_URL", "http://127.0.0.1:18012")


def request(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method, headers={"Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as response:
            return response.status, json.loads(response.read())
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read())


class Requirements(unittest.TestCase):
    def test_001(self):
        """TC-001, T-2: quote price=10.00, qty=0"""
        status, body = request("POST", "/api/quote", {"price": '10.00', "qty": 0})
        self.assertEqual(status, 400)

    def test_002(self):
        """TC-002, T-2: quote price=10.00, qty=1"""
        status, body = request("POST", "/api/quote", {"price": '10.00', "qty": 1})
        self.assertEqual(status, 200)

    def test_003(self):
        """TC-003, T-2: quote price=10.00, qty=2"""
        status, body = request("POST", "/api/quote", {"price": '10.00', "qty": 2})
        self.assertEqual(status, 200)

    def test_004(self):
        """TC-004, T-2: quote price=10.00, qty=19"""
        status, body = request("POST", "/api/quote", {"price": '10.00', "qty": 19})
        self.assertEqual(status, 200)

    def test_005(self):
        """TC-005, T-2: quote price=10.00, qty=20"""
        status, body = request("POST", "/api/quote", {"price": '10.00', "qty": 20})
        self.assertEqual(status, 200)

    def test_006(self):
        """TC-006, T-2: quote price=10.00, qty=21"""
        status, body = request("POST", "/api/quote", {"price": '10.00', "qty": 21})
        self.assertEqual(status, 400)

    def test_007(self):
        """TC-007, T-1: quote price=2999.99, qty=1"""
        status, body = request("POST", "/api/quote", {"price": '2999.99', "qty": 1})
        self.assertEqual(status, 200)
        self.assertEqual(body['delivery'], '450.00')

    def test_008(self):
        """TC-008, T-1: quote price=3000.00, qty=1"""
        status, body = request("POST", "/api/quote", {"price": '3000.00', "qty": 1})
        self.assertEqual(status, 200)
        self.assertEqual(body['delivery'], '0.00')

    def test_009(self):
        """TC-009, T-1: quote price=3000.01, qty=1"""
        status, body = request("POST", "/api/quote", {"price": '3000.01', "qty": 1})
        self.assertEqual(status, 200)
        self.assertEqual(body['delivery'], '0.00')

    def test_010(self):
        """TC-010, T-3: quote price=10999.99, qty=1"""
        status, body = request("POST", "/api/quote", {"price": '10999.99', "qty": 1})
        self.assertEqual(status, 200)
        self.assertEqual(body['discount'], '0.00')

    def test_011(self):
        """TC-011, T-3: quote price=11000.00, qty=1"""
        status, body = request("POST", "/api/quote", {"price": '11000.00', "qty": 1})
        self.assertEqual(status, 200)
        self.assertEqual(body['discount'], '1430.00')

    def test_012(self):
        """TC-012, T-3: quote price=11000.01, qty=1"""
        status, body = request("POST", "/api/quote", {"price": '11000.01', "qty": 1})
        self.assertEqual(status, 200)
        self.assertEqual(body['discount'], '1430.00')

    def test_013(self):
        """TC-013, T-7: quote price=11000.50, qty=1"""
        status, body = request("POST", "/api/quote", {"price": '11000.50', "qty": 1})
        self.assertEqual(status, 200)
        self.assertEqual(body['discount'], '1430.07')
        self.assertEqual(body['total'], '9570.43')

    def test_014(self):
        """TC-014, T-4: register password=Abcdefg1"""
        self.assertEqual(request("POST", "/api/register", {"login":"new", "password":'Abcdefg1'})[0], 400)

    def test_015(self):
        """TC-015, T-4: register password=Abcdefgh1"""
        self.assertEqual(request("POST", "/api/register", {"login":"new", "password":'Abcdefgh1'})[0], 201)

    def test_016(self):
        """TC-016, T-4: register password=Abcdefghi1"""
        self.assertEqual(request("POST", "/api/register", {"login":"new", "password":'Abcdefghi1'})[0], 201)

    def test_017(self):
        """TC-017, T-4: register password=Abcdefghi"""
        self.assertEqual(request("POST", "/api/register", {"login":"new", "password":'Abcdefghi'})[0], 400)

    def test_018(self):
        """TC-018, T-4: register password=123456789"""
        self.assertEqual(request("POST", "/api/register", {"login":"new", "password":'123456789'})[0], 400)

    def test_019(self):
        """TC-019, T-9: login student, Study-A7C45B-1"""
        self.assertEqual(request("POST", "/api/login", {"login":'student', "password":'Study-A7C45B-1'})[0], 200)

    def test_020(self):
        """TC-020, T-9: login student, wrong"""
        self.assertEqual(request("POST", "/api/login", {"login":'student', "password":'wrong'})[0], 401)

    def test_021(self):
        """TC-021, T-9: login blocked, Block-A7C45B-1"""
        self.assertEqual(request("POST", "/api/login", {"login":'blocked', "password":'Block-A7C45B-1'})[0], 403)

    def test_022(self):
        """TC-022, T-9: login blocked, wrong"""
        self.assertEqual(request("POST", "/api/login", {"login":'blocked', "password":'wrong'})[0], 403)

    def test_023(self):
        """TC-023, T-9: login unknown, wrong"""
        self.assertEqual(request("POST", "/api/login", {"login":'unknown', "password":'wrong'})[0], 401)

    def test_024(self):
        """TC-024, T-6: quote price=abc"""
        status, body = request("POST", "/api/quote", {"price":"abc", "qty":1})
        self.assertEqual(status,400)
        self.assertEqual(set(body), {"error"})
        for token in ("traceback", "invalidoperation", "/srv", "file "):
            self.assertNotIn(token, str(body).lower())

    def test_025(self):
        """TC-025, T-5: 100 поисков, 20 потоков"""
        from concurrent.futures import ThreadPoolExecutor
        from load import one_request, percentile
        with ThreadPoolExecutor(20) as pool:
            results = list(pool.map(lambda _: one_request("/api/search?q="), range(100)))
        self.assertTrue(all(status == 200 for status, ms in results))
        self.assertLessEqual(percentile([ms for status, ms in results],95),500)

    def test_026(self):
        """TC-026, T-8: создать заказ и пересоздать storage"""
        status, order = request("POST", "/api/orders", {"price":"10.00", "qty":1})
        self.assertEqual(status,201)
        subprocess.run(["docker","compose","up","-d","--force-recreate","storage"],check=True)
        for _ in range(30):
            try:
                if request("GET","/api/health")[0] == 200: break
            except Exception: pass
            time.sleep(2)
        status, body = request("GET","/api/orders")
        self.assertEqual(status,200)
        self.assertIn(order["id"], [o["id"] for o in body["orders"]])


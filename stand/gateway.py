"""Шлюз: единственный сервис, доступный с хоста. Отдаёт страницу и проксирует /api/*."""
from httpkit import App, call, page, proxy, reply

API = "http://api:8000"
app = App()

FORM = """
<p>Учебный сервис заказов. Эта страница - только интерфейс: все расчёты выполняет сервис <code>api</code>,
данные хранит сервис <code>storage</code>.</p>
<h3>Калькулятор заказа</h3>
<input id="price" value="100.00" size="8"> руб. x <input id="qty" value="1" size="4"> шт.
<button onclick="send('/api/quote', {price: v('price'), qty: num('qty')})">Рассчитать</button>
<button onclick="send('/api/orders', {price: v('price'), qty: num('qty'), customer: 'web'})">Оформить</button>
<h3>Вход</h3>
<input id="login" placeholder="логин"> <input id="password" type="password" placeholder="пароль">
<button onclick="send('/api/login', {login: v('login'), password: v('password')})">Войти</button>
<button onclick="send('/api/register', {login: v('login'), password: v('password')})">Зарегистрировать</button>
<h3>Поиск по каталогу</h3>
<input id="q" value=""> <button onclick="send('/api/search?q=' + encodeURIComponent(v('q')))">Найти</button>
<button onclick="send('/api/orders')">Список заказов</button>
<h3>Ответ сервера</h3><pre id="out">-</pre>
<script>
const v = id => document.getElementById(id).value;
const num = id => /^-?\\d+$/.test(v(id)) ? Number(v(id)) : v(id);
async function send(url, body) {
  const t = performance.now();
  const r = await fetch(url, body ? {method: 'POST', body: JSON.stringify(body)} : {});
  const text = await r.text();
  document.getElementById('out').textContent = 'HTTP ' + r.status + ', ' + Math.round(performance.now() - t)
    + ' мс, X-Request-Id ' + r.headers.get('X-Request-Id') + '\\n' + text;
}
</script>
"""


@app.route("GET", "/")
def index(request):
    return page("Сервис заказов", FORM)


@app.route("GET", "/health")
def health(request):
    return reply({"gateway": "ok"})


def forward(request):
    if request.path.startswith("/api/"):
        return proxy(request, API, timeout=20)
    return reply({"error": "не найдено"}, 404)


app.fallback = forward

if __name__ == "__main__":
    app.run()

import sys
from pathlib import Path
p=Path("work/app/rules.py")
s=p.read_text(encoding="utf-8")
fixes={
    'T-1': ('goods > FREE_DELIVERY_FROM', 'goods >= FREE_DELIVERY_FROM'),
    'T-2': ('return 1 <= qty < QTY_MAX', 'return 1 <= qty <= QTY_MAX'),
    'T-3': ('goods > DISCOUNT_FROM', 'goods >= DISCOUNT_FROM'),
    'T-4': ('PASSWORD_MIN - 1', 'PASSWORD_MIN'),
    'T-9': ('    if user["password"] != password:\n        return 401, "неверный логин или пароль"\n    if user["locked"]:\n        return 403, "учётная запись заблокирована"\n', '    if user["locked"]:\n        return 403, "учётная запись заблокирована"\n    if user["password"] != password:\n        return 401, "неверный логин или пароль"\n'),
}
a,b=fixes[sys.argv[1]]
if a not in s: raise SystemExit("Original fragment not found")
p.write_text(s.replace(a,b,1),encoding="utf-8")
print("Fixed",sys.argv[1])

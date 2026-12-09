"""Кофейняның нақты кіру бетін тексереді.

Selenium және searchInput қолданылмайды. index.html ішінде ондай өріс жоқ.
"""

import sys
from pathlib import Path

html = Path(__file__).with_name("index.html").read_text(encoding="utf-8")
required = ["loginScreen", "username", "password", "role", "mainContent", "loginForm"]
missing = [item for item in required if f'id="{item}"' not in html]

if missing:
    print("FAIL жоқ өрістер:", ", ".join(missing))
    sys.exit(1)
if 'id="searchInput"' in html:
    print("FAIL searchInput күтпеген жерден бар")
    sys.exit(1)
if "js/menu.js" not in html or "js/orders.js" not in html or "js/auth.js" not in html:
    print("FAIL модуль скрипті қосылмаған")
    sys.exit(1)
print("PASS кіру бетінің нақты өрістері бар, searchInput жоқ")
sys.exit(0)

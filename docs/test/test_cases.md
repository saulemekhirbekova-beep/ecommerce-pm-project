# ЛЗ 5. Тестілеу. Кейстер

Жоба: Coffee Shop Management System. Дерек: тест процесінің жады. Банкке төлем жіберілмейді.

| ID | ЛЗ | Функция | Қадам | Күтілетін нәтиже | Код |
| --- | --- | --- | --- | --- | --- |
| MENU-1 | 5 | Өнім қосу | Атау, санат, баға 1200 беріп `saveItem` шақыру | `menu` ішінде жаңа жазба | `js/menu.js` |
| MENU-2 | 5 | Өнімді өзгерту | Сол id-мен атау мен бағаны 1300 қылу | Ескі жазба жаңарады | `js/menu.js` |
| MENU-3 | 5 | Өнімді жою | `deleteItem` | Жазба жоқ | `js/menu.js` |
| CART-1 | 5 | Себет | Эспрессо 800 ₸ екі рет қосу, сосын алу | Сома 1600, алған соң себет бос | `js/orders.js` |
| ORD-1 | 5 | Тапсырыс құру | Үстел 1, 2 эспрессо | `total` 1600, күй `pending`, үстел `occupied` | `js/orders.js` |
| ORD-2 | 5 | Бос себет | Үстел бар, себет бос | Тапсырыс сақталмайды | `js/orders.js` |
| ORD-3 | 5 | Күй | `pending` → `preparing` → `ready` → `delivered` | Соңғы күй `delivered` | `js/orders.js` |
| ORD-4 | 5 | Құрамды өзгерту | `editOrder` | BLOCKED. Құрам өзгермейді | `js/orders.js` |
| CUS-1 | 5 | Клиент телефоны | 9 цифр, сосын 11 цифр | Қысқа нөмір сақталмайды. `87001234567` сақталады | `js/customers.js` |
| CUS-2 | 5 | Іздеу | «Тест» сөзі | Тек сол клиент шығады | `js/customers.js` |
| PAY-1 | 5 | Төлем | `delivered`, сома 800, әдіс қолма-қол | Бір жазба, `paid` true, банк жоқ | `js/payments.js` |
| PAY-2 | 5 | Қайта төлем | Сол тапсырысқа екінші әдіс | Екінші жазба жоқ | `js/payments.js` |
| PAY-3 | 5 | Ерте төлем | Күй `pending` | Төлем жоқ | `js/payments.js` |
| REV-1 | 5 | Пікір | Аты, баға, мәтін | Жазба сақталады және бетте көрінеді | `js/reviews.js` |
| AUTH-1 | 5 | Дұрыс кіру | manager / 123 / manager | Кіреді, құпия сөз сессияда жоқ | `js/auth.js` |
| AUTH-2 | 5 | Қате кіру | manager / wrong-pass | Кірмейді | `js/auth.js` |
| RPT-1 | 5 | Есеп | Бір тапсырыс 1800 және бір төлем | Бүгінгі тапсырыс 1, табыс 1800 | `js/dashboard.js`, `js/payments.js` |
| RPT-2 | 5 | Excel | `exportToExcel` | BLOCKED. Файл жоқ | `js/payments.js` |
| AI-1 | 5 | Денсаулық | `GET /api/ai/health` | 200, `provider` бар | `server.js` |
| AI-2 | 5 | Бос пікір | `POST /api/ai/analyze` бос мәтін | 400 | `server.js` |
| AI-3 | 5 | Бұзық JSON | `{` | 400 | `server.js` |
| AI-4 | 5 | Дұрыс пікір | «Кофе дәмді, қызмет жақсы.» | 200 және `ok: true` өрістері. Қате болса FAIL, ойдан PASS жоқ | `ai/engine.js` |
| API-1 | 5 | Жоқ мәзір API | `GET /api/menu` | 404 | `server.js` |
| UI-1 | 5 | Бет | `index.html` | `username`, `password`, `role` бар. `searchInput` жоқ | `index.html` |

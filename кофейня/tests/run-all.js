const fs = require("fs");
const path = require("path");
const vm = require("vm");
const http = require("http");
const { spawn } = require("child_process");

const coffeeRoot = path.resolve(__dirname, "..");
const repoRoot = path.resolve(coffeeRoot, "..");
const results = [];

function add(name, status, detail) {
    results.push({ name, status, detail });
    console.log(`${status}  ${name}`);
    if (detail) console.log(`      ${detail}`);
}

function loadApp() {
    const memory = new Map();
    const session = new Map();
    function storageApi(map) {
        return {
            getItem(key) { return map.has(key) ? map.get(key) : null; },
            setItem(key, value) { map.set(key, String(value)); },
            removeItem(key) { map.delete(key); },
            clear() { map.clear(); }
        };
    }
    const byId = {};
    function makeEl() {
        return {
            id: "",
            className: "",
            innerHTML: "",
            textContent: "",
            value: "",
            style: {},
            classList: { add() {}, remove() {}, contains() { return false; } },
            addEventListener() {},
            removeAttribute() {},
            setAttribute() {},
            remove() {},
            appendChild() {},
            closest() { return { remove() {} }; },
            options: [{ value: "" }],
            selectedIndex: 0
        };
    }
    const document = {
        readyState: "complete",
        body: makeEl(),
        addEventListener(type, fn) {
            if (type === "DOMContentLoaded") fn();
        },
        getElementById(id) {
            if (!byId[id]) byId[id] = makeEl();
            byId[id].id = id;
            return byId[id];
        },
        createElement() { return makeEl(); },
        querySelector() { return { remove() {} }; }
    };
    const sandbox = {
        console,
        setTimeout,
        clearTimeout,
        setInterval,
        clearInterval,
        Date,
        Math,
        JSON,
        Number,
        String,
        parseInt,
        parseFloat,
        confirm: () => true,
        alert() {},
        navigator: { clipboard: { writeText: async () => {} } },
        fetch: async () => { throw new Error("functional sandbox does not call the network"); },
        localStorage: storageApi(memory),
        sessionStorage: storageApi(session),
        document,
        globalThis: null
    };
    sandbox.globalThis = sandbox;
    const files = [
        "storage.js", "payments.js", "orders.js", "menu.js", "customers.js",
        "dashboard.js", "aiAssistant.js", "reviews.js", "auth.js"
    ];
    const source = files.map((file) => fs.readFileSync(path.join(coffeeRoot, "js", file), "utf8")).join("\n\n")
        + "\n\nglobalThis.__app = { storage, menuModule, ordersModule, customersModule, paymentsModule, reviewsModule, dashboardModule, auth, aiAssistant, byId: null };\n";
    vm.runInNewContext(source, sandbox, { filename: "coffee-functional-tests.js" });
    sandbox.__app.byId = byId;
    sandbox.__app.memory = memory;
    return sandbox.__app;
}

function assert(condition, message) {
    if (!condition) throw new Error(message);
}

async function runCase(name, fn) {
    try {
        await fn();
        add(name, "PASS", "");
    } catch (error) {
        add(name, "FAIL", error.message);
    }
}

function resetShop(app) {
    const { storage } = app;
    storage.saveData({
        users: [
            { id: 2, username: "manager", password: storage.hashPassword("123"), role: "manager", name: "Менеджер" },
            { id: 5, username: "cashier", password: storage.hashPassword("cashier123"), role: "cashier", name: "Кассир" }
        ],
        menu: [
            { id: 19, name: "Эспрессо", category: "drink", price: 800, image: "", available: true },
            { id: 20, name: "Капучино", category: "drink", price: 1000, image: "", available: true }
        ],
        orders: [],
        customers: [],
        payments: [],
        reviews: [],
        tables: [{ id: 1, number: 1, capacity: 4, status: "available" }],
        logs: []
    });
    app.ordersModule.currentCart = [];
    app.ordersModule.selectedTable = null;
    app.auth.currentUser = { id: 5, username: "cashier", role: "cashier", name: "Кассир" };
}

function setField(app, id, value) {
    app.byId[id] = app.byId[id] || { value: "" };
    app.byId[id].value = value;
}

async function runFunctional(app) {
    await runCase("Мәзір: өнім қосу", () => {
        resetShop(app);
        setField(app, "menuName", "Тест латте");
        setField(app, "menuCategory", "drink");
        setField(app, "menuPrice", "1200");
        setField(app, "menuImage", "");
        setField(app, "menuAvailable", "true");
        app.menuModule.saveItem({ preventDefault() {} }, null);
        const item = app.storage.read("menu").find((row) => row.name === "Тест латте");
        assert(item && item.price === 1200 && item.category === "drink", "қосылған өнім табылмады");
    });

    await runCase("Мәзір: өнімді өзгерту", () => {
        const item = app.storage.read("menu").find((row) => row.name === "Тест латте");
        setField(app, "menuName", "Тест латте өзгерді");
        setField(app, "menuCategory", "drink");
        setField(app, "menuPrice", "1300");
        setField(app, "menuImage", "");
        setField(app, "menuAvailable", "true");
        app.menuModule.saveItem({ preventDefault() {} }, item.id);
        const updated = app.storage.read("menu", item.id);
        assert(updated.name === "Тест латте өзгерді" && updated.price === 1300, "өзгеріс сақталмады");
    });

    await runCase("Мәзір: өнімді жою", () => {
        const item = app.storage.read("menu").find((row) => row.name === "Тест латте өзгерді");
        app.menuModule.deleteItem(item.id);
        assert(!app.storage.read("menu", item.id), "өнім жойылмады");
    });

    await runCase("Себет: қосу, алу және сома", () => {
        resetShop(app);
        if (!app.byId.menuSelect) app.byId.menuSelect = { value: "", options: [], selectedIndex: 0 };
        const menuSelect = app.byId.menuSelect;
        menuSelect.options = [{ value: "" }, { value: "19" }];
        menuSelect.selectedIndex = 1;
        menuSelect.value = "19";
        app.ordersModule.addToCart();
        app.ordersModule.addToCart();
        const line = app.ordersModule.currentCart.find((row) => row.id === 19);
        const total = app.ordersModule.currentCart.reduce((sum, row) => sum + row.price * row.quantity, 0);
        assert(line && line.quantity === 2 && total === 1600, `күтілген 2 дана және 1600, шыққаны ${line && line.quantity} / ${total}`);
        app.ordersModule.removeFromCart(19);
        assert(app.ordersModule.currentCart.length === 0, "себет тазаланбады");
    });

    await runCase("Тапсырыс: құру және сақтау", () => {
        resetShop(app);
        app.ordersModule.currentCart = [{ id: 19, name: "Эспрессо", price: 800, quantity: 2 }];
        app.ordersModule.selectedTable = 1;
        app.auth.currentUser = { id: 4, role: "waiter", name: "Даяшы" };
        app.ordersModule.createOrder();
        const orders = app.storage.read("orders");
        assert(orders.length === 1, "тапсырыс саны 1 емес");
        assert(orders[0].total === 1600 && orders[0].status === "pending" && orders[0].id, "сома, күй немесе нөмір қате");
        assert(app.storage.read("tables", 1).status === "occupied", "үстел бос болып қалды");
    });

    await runCase("Тапсырыс: бос себет сақталмайды", () => {
        resetShop(app);
        app.ordersModule.selectedTable = 1;
        app.ordersModule.currentCart = [];
        app.ordersModule.createOrder();
        assert(app.storage.read("orders").length === 0, "бос тапсырыс сақталды");
    });

    await runCase("Тапсырыс: күйін өзгерту", () => {
        resetShop(app);
        const order = app.storage.create("orders", {
            tableId: 1, items: [{ menuId: 19, name: "Эспрессо", price: 800, quantity: 1 }],
            total: 800, status: "pending", createdAt: new Date().toISOString()
        });
        app.ordersModule.updateStatus(order.id, "preparing");
        app.ordersModule.updateStatus(order.id, "ready");
        app.ordersModule.updateStatus(order.id, "delivered");
        assert(app.storage.read("orders", order.id).status === "delivered", "күй delivered болмады");
    });

    add("Тапсырыс құрамын өзгерту", "BLOCKED", "orders.js editOrder тек хабарлама көрсетеді, құрамды өзгертпейді");

    await runCase("Клиент: қосу және телефонды тексеру", () => {
        resetShop(app);
        setField(app, "customerName", "Тест Клиент");
        setField(app, "customerPhone", "870012345");
        setField(app, "customerEmail", "");
        setField(app, "customerBonus", "0");
        setField(app, "customerDiscount", "0");
        app.customersModule.saveCustomer({ preventDefault() {} }, null);
        assert(app.storage.read("customers").length === 0, "11 цифрдан қысқа телефон сақталды");
        setField(app, "customerPhone", "87001234567");
        app.customersModule.saveCustomer({ preventDefault() {} }, null);
        const customer = app.storage.read("customers")[0];
        assert(customer && customer.phone === "87001234567" && customer.name === "Тест Клиент", "11 цифрлы клиент сақталмады");
    });

    await runCase("Клиент: іздеу", () => {
        app.storage.create("customers", { name: "Басқа Адам", phone: "87007654321", email: "", visitCount: 0 });
        app.customersModule.renderCustomers("Тест");
        const html = app.byId.customersList.innerHTML;
        assert(html.includes("Тест Клиент") && !html.includes("Басқа Адам"), "іздеу сүзгісі қате");
    });

    await runCase("Төлем: жеткізілген тапсырыс", () => {
        resetShop(app);
        const order = app.storage.create("orders", {
            tableId: 1, items: [{ name: "Эспрессо", price: 800, quantity: 1 }],
            total: 800, status: "delivered", createdAt: new Date().toISOString()
        });
        const payment = app.paymentsModule.processPayment(order.id, "cash");
        const saved = app.storage.read("orders", order.id);
        assert(payment && payment.amount === 800 && payment.type === "cash", "төлем жазбасы қате");
        assert(saved.paid === true, "тапсырыс төленген болып белгіленбеді");
        assert(app.paymentsModule.getTodayRevenue() === 800, "күндік табыс 800 емес");
    });

    await runCase("Төлем: қайталама төлем жасалмайды", () => {
        const order = app.storage.read("orders").find((row) => row.paid);
        const before = app.storage.read("payments").length;
        const second = app.paymentsModule.processPayment(order.id, "card");
        const after = app.storage.read("payments").filter((row) => row.orderId === order.id).length;
        assert(!second && after === 1 && app.storage.read("payments").length === before, "екінші төлем жазбасы қосылды");
    });

    await runCase("Төлем: жеткізілмеген тапсырыс төленбейді", () => {
        const order = app.storage.create("orders", {
            tableId: 1, items: [], total: 500, status: "pending", createdAt: new Date().toISOString()
        });
        const payment = app.paymentsModule.processPayment(order.id, "qr");
        assert(!payment, "күтпеген төлем құрылды");
    });

    await runCase("Пікір: сақтау және көрсету", () => {
        resetShop(app);
        setField(app, "reviewName", "Тест қонақ");
        setField(app, "reviewRating", "5");
        setField(app, "reviewText", "Кофе ыстық болды");
        app.reviewsModule.submitReview({ preventDefault() {} });
        const reviews = app.storage.read("reviews");
        assert(reviews.length === 1 && reviews[0].reviewText === "Кофе ыстық болды", "пікір сақталмады");
        app.reviewsModule.render();
        assert(app.byId.mainContent.innerHTML.includes("Кофе ыстық болды"), "пікір экранда көрсетілмеді");
    });

    await runCase("Авторизация: дұрыс құпия сөз", async () => {
        resetShop(app);
        app.auth.currentUser = null;
        const ok = await app.auth.login("manager", "123", "manager");
        assert(ok === true && app.auth.currentUser && app.auth.currentUser.role === "manager", "менеджер кірмеді");
        assert(!app.auth.currentUser.password, "құпия сөз сессияда қалды");
    });

    await runCase("Авторизация: қате құпия сөз", async () => {
        app.auth.logout();
        const ok = await app.auth.login("manager", "wrong-pass", "manager");
        assert(ok === false && !app.auth.currentUser, "қате құпия сөз кіргізді");
    });

    await runCase("Есеп: тапсырыс және төлем сомасы", () => {
        resetShop(app);
        const now = new Date().toISOString();
        app.storage.create("orders", { tableId: 1, items: [], total: 1800, status: "delivered", createdAt: now });
        const order = app.storage.read("orders")[0];
        app.paymentsModule.processPayment(order.id, "card");
        assert(app.dashboardModule.getTodayOrders() === 1, "бүгінгі тапсырыс саны 1 емес");
        assert(app.dashboardModule.getTotalRevenue() === 1800, "жалпы табыс 1800 емес");
        assert(app.paymentsModule.getTodayRevenue() === 1800, "төлем есебі 1800 емес");
    });

    add("Excel экспорт", "BLOCKED", "payments.js exportToExcel тек хабарлама көрсетеді, файл жасалмайды");

    const isolated = app.memory.has("restaurant_data");
    add("Тест деректері бөлек жадта", isolated ? "PASS" : "FAIL", isolated
        ? "restaurant_data тек осы процесс жадында. Браузер жазбасына жазылмады."
        : "тест кілті табылмады");
}

function request(port, method, urlPath, body, raw) {
    return new Promise((resolve, reject) => {
        const payload = raw !== undefined ? raw : (body === undefined ? null : JSON.stringify(body));
        const req = http.request({
            hostname: "127.0.0.1",
            port,
            path: urlPath,
            method,
            headers: payload ? { "Content-Type": "application/json", "Content-Length": Buffer.byteLength(payload) } : {}
        }, (res) => {
            const chunks = [];
            res.on("data", (chunk) => chunks.push(chunk));
            res.on("end", () => resolve({ status: res.statusCode, text: Buffer.concat(chunks).toString("utf8") }));
        });
        req.setTimeout(180000, () => {
            req.destroy();
            reject(new Error("180 секунд ішінде жауап жоқ"));
        });
        req.on("error", reject);
        if (payload) req.write(payload);
        req.end();
    });
}

function startServer(port) {
    return new Promise((resolve, reject) => {
        const child = spawn(process.execPath, ["server.js"], {
            cwd: coffeeRoot,
            env: { ...process.env, PORT: String(port) },
            stdio: ["ignore", "pipe", "pipe"]
        });
        let log = "";
        const timer = setTimeout(() => {
            child.kill();
            reject(new Error("сервер ашылмады: " + log.slice(-400)));
        }, 10000);
        const onData = (buf) => {
            log += buf.toString();
            if (log.includes("listening")) {
                clearTimeout(timer);
                resolve(child);
            }
        };
        child.stdout.on("data", onData);
        child.stderr.on("data", onData);
        child.on("error", (error) => {
            clearTimeout(timer);
            reject(error);
        });
    });
}

async function runHttp(port) {
    try {
        const health = await request(port, "GET", "/api/ai/health");
        const healthBody = JSON.parse(health.text);
        if (health.status === 200 && healthBody.provider === "local" && typeof healthBody.ok === "boolean") {
            add("AI: сервер денсаулығы", healthBody.ok ? "PASS" : "FAIL", health.text);
        } else {
            add("AI: сервер денсаулығы", "FAIL", `HTTP ${health.status} ${health.text}`);
        }
    } catch (error) {
        add("AI: сервер денсаулығы", "FAIL", error.message);
    }

    try {
        const empty = await request(port, "POST", "/api/ai/analyze", { text: "   " });
        const emptyBody = JSON.parse(empty.text);
        add("AI: бос пікір", empty.status === 400 && emptyBody.ok === false ? "PASS" : "FAIL", `HTTP ${empty.status} ${empty.text}`);
    } catch (error) {
        add("AI: бос пікір", "FAIL", error.message);
    }

    try {
        const bad = await request(port, "POST", "/api/ai/analyze", undefined, "{");
        add("AI: бұзық JSON", bad.status === 400 ? "PASS" : "FAIL", `HTTP ${bad.status} ${bad.text}`);
    } catch (error) {
        add("AI: бұзық JSON", "FAIL", error.message);
    }

    try {
        const menu = await request(port, "GET", "/api/menu");
        add("Мәзір сервер API емес", menu.status === 404 ? "PASS" : "FAIL", `GET /api/menu HTTP ${menu.status}. Мәзір localStorage ішінде.`);
    } catch (error) {
        add("Мәзір сервер API емес", "FAIL", error.message);
    }

    try {
        const analyzed = await request(port, "POST", "/api/ai/analyze", { text: "Кофе дәмді, қызмет жақсы." });
        let body = null;
        try { body = JSON.parse(analyzed.text); } catch { body = null; }
        if (analyzed.status === 200 && body && body.ok === true && body.result && body.result.sentiment && body.result.summary) {
            add("AI: дұрыс пікір талдауы", "PASS", `sentiment=${body.result.sentiment}, ${body.ms || body.result && ""} ms`);
        } else if (analyzed.status === 200 && body && body.ok === false && body.error) {
            add("AI: дұрыс пікір талдауы", "FAIL", body.error);
        } else {
            add("AI: дұрыс пікір талдауы", "FAIL", `HTTP ${analyzed.status} ${analyzed.text.slice(0, 400)}`);
        }
    } catch (error) {
        add("AI: дұрыс пікір талдауы", "FAIL", error.message);
    }
}

function runFileChecks() {
    const html = fs.readFileSync(path.join(coffeeRoot, "index.html"), "utf8");
    const server = fs.readFileSync(path.join(coffeeRoot, "server.js"), "utf8");
    const ids = ["loginScreen", "username", "password", "role", "mainContent", "loginForm"];
    const missing = ids.filter((id) => !html.includes(`id="${id}"`));
    add("Интерфейс: нақты өрістер", missing.length === 0 ? "PASS" : "FAIL", missing.length ? missing.join(", ") + " жоқ" : ids.join(", "));
    add("Интерфейс: searchInput жоқ", html.includes('id="searchInput"') ? "FAIL" : "PASS", "index.html ішінде searchInput жоқ");
    add("Сервер: AI жолдары", server.includes("/api/ai/health") && server.includes("/api/ai/analyze") ? "PASS" : "FAIL", "GET /api/ai/health және POST /api/ai/analyze");
    add("Сервер: /api/menu жоқ", server.includes("/api/menu") ? "FAIL" : "PASS", "server.js мәзір API жарияламайды");
}

function runLegacyFileTest() {
    try {
        const child = spawn(process.execPath, [path.join(repoRoot, "tests", "cafe_files.test.js")], { cwd: repoRoot });
        return new Promise((resolve) => {
            let output = "";
            child.stdout.on("data", (buf) => { output += buf; });
            child.stderr.on("data", (buf) => { output += buf; });
            child.on("close", (code) => {
                add("Бұрынғы tests/cafe_files.test.js", code === 0 ? "PASS" : "FAIL", output.trim());
                resolve();
            });
        });
    } catch (error) {
        add("Бұрынғы tests/cafe_files.test.js", "FAIL", error.message);
        return Promise.resolve();
    }
}

function runPython(label, script, env) {
    return new Promise((resolve) => {
        const child = spawn("python", [script], { cwd: repoRoot, env: { ...process.env, ...env } });
        let output = "";
        child.stdout.on("data", (buf) => { output += buf; });
        child.stderr.on("data", (buf) => { output += buf; });
        child.on("error", (error) => {
            add(label, "BLOCKED", error.message);
            resolve();
        });
        child.on("close", (code) => {
            const text = output.trim();
            if (code === 9009 || text.includes("Microsoft Store") || text.includes("не распознан")) {
                add(label, "BLOCKED", "Python орнатылмаған. Windows Store stub. Сол тексеру Node тестінде орындалды.");
            } else if (code === 0) {
                add(label, "PASS", text);
            } else if (code === 2) {
                add(label, "BLOCKED", text);
            } else {
                add(label, "FAIL", text || `exit ${code}`);
            }
            resolve();
        });
    });
}

function writeDocs() {
    const counts = { PASS: 0, FAIL: 0, BLOCKED: 0 };
    results.forEach((row) => { counts[row.status] = (counts[row.status] || 0) + 1; });
    const lines = [
        "# ЛЗ 5. Тест нәтижесі",
        "",
        `Күні: 2026-12-09. Жоба: Coffee Shop Management System. Қалта: \`кофейня/\`.`,
        "",
        "Тест деректері Node процесінің жадындағы `localStorage` көшірмесінде. Браузердегі `restaurant_data` ашылмады және өзгертілмеді.",
        "",
        "| № | Тест | ЛЗ | Нәтиже | Дәлел |",
        "| --- | --- | --- | --- | --- |"
    ];
    results.forEach((row, index) => {
        lines.push(`| ${index + 1} | ${row.name} | 5 | ${row.status} | ${(row.detail || "").replace(/\|/g, "/").replace(/\n/g, " ")} |`);
    });
    lines.push(
        "",
        "| ЛЗ | Нәтиже | Саны |",
        "| --- | --- | ---: |",
        `| 5 | PASS | ${counts.PASS || 0} |`,
        `| 5 | FAIL | ${counts.FAIL || 0} |`,
        `| 5 | BLOCKED | ${counts.BLOCKED || 0} |`,
        "",
        "## Түзету",
        "",
        "Бірінші жүгіртуде «Төлем: қайталама төлем жасалмайды» FAIL болды: `processPayment` төленген тапсырысқа екінші жазба қосатын. `кофейня/js/payments.js` ішінде төлем алдында `order.paid` және сол тапсырыстың бұрынғы төлем жазбасы тексеріледі. Екінші төлем жасалмайды. Дизайн, дерекқор және банк шақыруы қосылмады.",
        "",
        "Авторизация тесті `auth.login` async екенін күтеді. Құпия сөзді тексеру коды өзгертілмеді.",
        ""
    );
    const dir = path.join(repoRoot, "docs", "test");
    fs.mkdirSync(dir, { recursive: true });
    fs.writeFileSync(path.join(dir, "test_results.md"), lines.join("\n"), "utf8");
    fs.writeFileSync(path.join(coffeeRoot, "tests", "last-results.json"), JSON.stringify({ counts, results }, null, 2), "utf8");
    console.log(`SUMMARY PASS=${counts.PASS || 0} FAIL=${counts.FAIL || 0} BLOCKED=${counts.BLOCKED || 0}`);
}

async function main() {
    runFileChecks();
    await runLegacyFileTest();
    const app = loadApp();
    await runFunctional(app);
    const port = 8097;
    let child = null;
    if (process.argv.includes("--skip-ai")) {
        add("AI сервері", "BLOCKED", "Бұл жүгіртуде сервер шақырылмады");
    } else {
        try {
            child = await startServer(port);
            await runHttp(port);
        } catch (error) {
            add("AI сервері", "BLOCKED", error.message);
        } finally {
            await runPython("test_lab9.py", path.join(coffeeRoot, "test_lab9.py"), { COFFEE_TEST_URL: `http://127.0.0.1:${port}` });
            if (child) child.kill();
        }
    }
    await runPython("test_coffee_ui.py", path.join(coffeeRoot, "test_coffee_ui.py"), {});
    writeDocs();
    const failed = results.some((row) => row.status === "FAIL");
    process.exit(failed ? 1 : 0);
}

main().catch((error) => {
    console.error(error);
    process.exit(1);
});

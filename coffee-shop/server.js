const http = require('http');
const fs = require('fs');
const path = require('path');
const { spawn } = require('child_process');

const PORT = Number(process.env.PORT) || 8080;
const { analyzeText, health } = require("./ai/engine");
const ROOT = __dirname;

const MIME = {
    '.html': 'text/html; charset=utf-8',
    '.js': 'text/javascript; charset=utf-8',
    '.css': 'text/css; charset=utf-8',
    '.json': 'application/json; charset=utf-8',
    '.png': 'image/png',
    '.jpg': 'image/jpeg',
    '.jpeg': 'image/jpeg',
    '.svg': 'image/svg+xml',
    '.ico': 'image/x-icon',
    '.webp': 'image/webp'
};

function keepAlive(message) {
    console.log(message);
    setInterval(() => {}, 1 << 30);
}

function sendJson(res, status, body) {
    const data = JSON.stringify(body);
    res.writeHead(status, {
        'Content-Type': 'application/json; charset=utf-8',
        'Content-Length': Buffer.byteLength(data)
    });
    res.end(data);
}

function readBody(req) {
    return new Promise((resolve, reject) => {
        const chunks = [];
        req.on('data', (chunk) => chunks.push(chunk));
        req.on('end', () => {
            const raw = Buffer.concat(chunks).toString('utf8');
            if (!raw) return resolve({});
            try {
                resolve(JSON.parse(raw));
            } catch (error) {
                reject(error);
            }
        });
        req.on('error', reject);
    });
}

function pythonCommand() {
    if (process.env.PM_PYTHON && fs.existsSync(process.env.PM_PYTHON)) return process.env.PM_PYTHON;
    const candidate = path.join(process.env.USERPROFILE || '', '.local', 'bin', 'python3.15.exe');
    if (fs.existsSync(candidate)) return candidate;
    return 'python';
}

function runPm(args, input) {
    return new Promise((resolve) => {
        const child = spawn(pythonCommand(), [path.join(ROOT, 'pm_ai', 'main.py'), ...args], {
            cwd: ROOT,
            env: process.env,
            windowsHide: true
        });
        let out = '';
        let err = '';
        child.stdout.on('data', (chunk) => { out += chunk.toString('utf8'); });
        child.stderr.on('data', (chunk) => { err += chunk.toString('utf8'); });
        child.on('error', (error) => resolve({ ok: false, error: error.message }));
        child.stdin.end(input || '');
        child.on('close', () => {
            try {
                resolve(JSON.parse(out));
            } catch (error) {
                resolve({ ok: false, error: err.trim() || 'Python жауап бермеді' });
            }
        });
    });
}

function safeReportPath(name) {
    if (!/^[\w.-]+$/.test(name || '')) return null;
    if (!name.endsWith('.md') && !name.endsWith('.json')) return null;
    const full = path.resolve(ROOT, 'reports', name);
    const reportsDir = path.resolve(ROOT, 'reports');
    if (!full.startsWith(reportsDir + path.sep)) return null;
    return full;
}

function listPmReports() {
    const dir = path.join(ROOT, 'reports');
    if (!fs.existsSync(dir)) return [];
    return fs.readdirSync(dir)
        .filter((name) => /^sprint-.+-status\.json$/.test(name) || name === 'accuracy_log.md')
        .map((name) => {
            if (name.endsWith('.json')) {
                try {
                    const status = JSON.parse(fs.readFileSync(path.join(dir, name), 'utf8'));
                    return {
                        sprint: status.sprint || name,
                        date: status.date || null,
                        status: status.status || 'Белгісіз',
                        file: status.file || null
                    };
                } catch (error) {
                    return { sprint: name, date: null, status: 'Оқылмады', file: null };
                }
            }
            return { sprint: 'Accuracy log', date: null, status: 'Журнал', file: name };
        });
}

const server = http.createServer(async (req, res) => {
    const requestUrl = new URL(req.url || '/', 'http://localhost');
    let urlPath = decodeURIComponent(requestUrl.pathname);
    if (urlPath === '/api/pm/health') {
        sendJson(res, 200, await runPm(['health']));
        return;
    }
    if (urlPath === '/api/pm/snapshot') {
        sendJson(res, 200, await runPm(['snapshot']));
        return;
    }
    if (urlPath === '/api/pm/report' && req.method === 'POST') {
        try {
            const body = await readBody(req);
            const sprint = ['sprint-1', 'sprint-2', 'all'].includes(body.sprint) ? body.sprint : 'all';
            sendJson(res, 200, await runPm(['report', '--sprint', sprint]));
        } catch (error) {
            sendJson(res, 400, { ok: false, error: 'Сұраныс JSON емес' });
        }
        return;
    }
    if (urlPath === '/api/pm/chat' && req.method === 'POST') {
        try {
            const body = await readBody(req);
            sendJson(res, 200, await runPm(['chat'], JSON.stringify({ question: body.question || '', lang: body.lang === 'ru' ? 'ru' : 'kk' })));
        } catch (error) {
            sendJson(res, 400, { ok: false, error: 'Сұраныс JSON емес' });
        }
        return;
    }
    if (urlPath === '/api/pm/reports') {
        sendJson(res, 200, { ok: true, reports: listPmReports() });
        return;
    }
    if (urlPath === '/api/pm/reports/download') {
        const full = safeReportPath(requestUrl.searchParams.get('name'));
        if (!full || !fs.existsSync(full)) {
            sendJson(res, 404, { ok: false, error: 'Есеп файлы табылмады' });
            return;
        }
        const data = fs.readFileSync(full);
        res.writeHead(200, {
            'Content-Type': 'text/markdown; charset=utf-8',
            'Content-Disposition': `attachment; filename="${path.basename(full)}"`
        });
        res.end(data);
        return;
    }
    if (urlPath === '/api/ai/health') {
        sendJson(res, 200, await health());
        return;
    }
    if (urlPath === '/api/ai/analyze' && req.method === 'POST') {
        try {
            const body = await readBody(req);
            const text = String(body.text || '').trim();
            if (!text) {
                sendJson(res, 400, { ok: false, error: 'Пікір мәтіні бос' });
                return;
            }
            sendJson(res, 200, await analyzeText(text));
        } catch (error) {
            sendJson(res, 400, { ok: false, error: 'Сұраныс JSON емес' });
        }
        return;
    }
    if (urlPath === '/') urlPath = '/index.html';

    const filePath = path.normalize(path.join(ROOT, urlPath));
    if (!filePath.startsWith(ROOT)) {
        res.writeHead(403);
        res.end('Forbidden');
        return;
    }

    fs.readFile(filePath, (err, data) => {
        if (err) {
            res.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' });
            res.end('Not found');
            return;
        }
        const ext = path.extname(filePath).toLowerCase();
        res.writeHead(200, { 'Content-Type': MIME[ext] || 'application/octet-stream' });
        res.end(data);
    });
});

server.on('error', (err) => {
    if (err.code === 'EADDRINUSE') {
        keepAlive(`Server already listening on http://localhost:${PORT}`);
        return;
    }
    console.error(err);
    process.exit(1);
});

server.listen(PORT, () => {
    console.log(`Restaurant app listening on http://localhost:${PORT}`);
});

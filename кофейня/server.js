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

const server = http.createServer(async (req, res) => {
    let urlPath = decodeURIComponent((req.url || '/').split('?')[0]);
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
    if (urlPath === '/api/pm/status' && req.method === 'GET') {
        sendJson(res, 200, await pmStatus());
        return;
    }
    if (urlPath === '/api/pm/generate' && req.method === 'POST') {
        const result = await runWeeklyStatus(['--prompts', 'report_prompt_v2.md']);
        sendJson(res, result.code === 0 ? 200 : 502, result.body);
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

function pythonBin() {
    const candidate = path.join(process.env.LOCALAPPDATA || '', 'Programs', 'Python', 'Python312', 'python.exe');
    if (fs.existsSync(candidate)) return candidate;
    return 'python';
}

function readJsonFile(file) {
    try {
        return JSON.parse(fs.readFileSync(file, 'utf8'));
    } catch {
        return null;
    }
}

async function pmStatus() {
    const root = path.join(ROOT, '..', 'docs', 'lab13');
    const facts = readJsonFile(path.join(root, 'facts.json'));
    const meta = readJsonFile(path.join(root, 'run_meta.json'));
    let ollama = false;
    let ollamaError = 'Ollama қосылмаған. http://127.0.0.1:11434 ашылмады.';
    try {
        const response = await fetch('http://127.0.0.1:11434/api/tags');
        ollama = response.ok;
        ollamaError = ollama ? '' : `Ollama HTTP ${response.status}`;
    } catch {
        ollama = false;
    }
    const historyDir = path.join(root, 'history');
    const history = fs.existsSync(historyDir) ? fs.readdirSync(historyDir).filter((name) => name.endsWith('.md')).sort().reverse().slice(0, 12) : [];
    return {
        ok: true,
        ollama,
        ollama_error: ollamaError,
        model_expected: 'qwen2.5:3b',
        facts: facts ? {
            repository: facts.repository,
            issues_open: facts.issues_open,
            issues_closed: facts.issues_closed,
            pulls_open: facts.pulls_open,
            pulls_merged: facts.pulls_merged,
            commit_count_since_2026_11_01: facts.commit_count_since_2026_11_01,
            milestones: facts.milestones,
            milestone_note: facts.milestone_note,
            actions: (facts.actions || []).slice(0, 5),
            actions_note: facts.actions_note,
            sprints: facts.sprints
        } : null,
        meta,
        history,
        facts_missing: facts ? '' : 'Ақпарат жеткіліксіз'
    };
}

function runWeeklyStatus(args) {
    return new Promise((resolve) => {
        const child = spawn(pythonBin(), [path.join(ROOT, '..', 'scripts', 'weekly_status.py'), ...args], {
            cwd: path.join(ROOT, '..'),
            env: process.env
        });
        let out = '';
        let err = '';
        child.stdout.on('data', (chunk) => { out += chunk; });
        child.stderr.on('data', (chunk) => { err += chunk; });
        child.on('error', (error) => {
            resolve({ code: 1, body: { ok: false, error: error.message } });
        });
        child.on('close', (code) => {
            let body = null;
            try {
                const line = out.trim().split(/\r?\n/).filter(Boolean).pop();
                body = JSON.parse(line);
            } catch {
                body = { ok: false, error: (err || out || 'Python жауабы JSON емес').slice(0, 400) };
            }
            resolve({ code, body });
        });
    });
}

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

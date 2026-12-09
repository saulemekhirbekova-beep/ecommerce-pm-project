const pmAssistant = {
    snapshot: null,
    lang: "kk",

    escape(value) {
        return String(value ?? "")
            .replaceAll("&", "&amp;")
            .replaceAll("<", "&lt;")
            .replaceAll(">", "&gt;")
            .replaceAll('"', "&quot;");
    },

    metric(value) {
        return value === null || value === undefined || value === "" ? "Ақпарат жеткіліксіз" : this.escape(value);
    },

    async render() {
        const mainContent = document.getElementById("mainContent");
        mainContent.innerHTML = `
            <div class="content-section pm-page">
                <div class="pm-head">
                    <h2>PM AI Assistant</h2>
                    <button class="btn btn-secondary" onclick="pmAssistant.load()">Refresh GitHub</button>
                </div>
                <div id="pmBody"><p>GitHub деректері жиналып жатыр...</p></div>
            </div>
        `;
        await this.load();
    },

    async load() {
        const body = document.getElementById("pmBody");
        if (!body) return;
        try {
            const response = await fetch("/api/pm/snapshot");
            this.snapshot = await response.json();
        } catch (error) {
            body.innerHTML = `<p class="pm-error">Серверге қосылу мүмкін болмады.</p>`;
            return;
        }
        body.innerHTML = this.view(this.snapshot);
        this.filterTasks("all");
        this.saveTime(true);
        await this.loadHistory();
    },

    view(data) {
        const metrics = data.metrics || {};
        const risks = metrics.projectRisks || [];
        const offline = data.connection && data.connection.status !== "connected";
        const show = (value, note) => offline ? "Дерек қолжетімсіз" : (note || this.metric(value));
        const connection = data.connection || {};
        const reason = connection.error_message || connection.apiError || "";
        const connected = connection.connected === true || connection.status === "connected";
        const paths = (connection.paths || []).map((item) => `${item.path}: ${item.exists ? "бар" : "жоқ"}`).join("; ");
        return `
            <section>
                <h3>GitHub Connection</h3>
                <div class="pm-metrics">
                    ${this.card("Connection", "Күй", connected ? "connected" : (reason || connection.status || "Ақпарат жеткіліксіз"))}
                    ${this.card("Repository", "Репозиторий", connection.repository)}
                    ${this.card("Owner", "Иесі", connection.owner)}
                    ${this.card("Branch", "Тармақ", connection.branch)}
                    ${this.card("Last Sync", "Соңғы синхрон", connection.last_sync || connection.lastSync)}
                    ${this.card("Access", "Қолжетімділік", connection.access_status || connection.access)}
                </div>
                <p class="pm-note">HTTP ${this.escape(connection.http_status ?? connection.httpStatus ?? "—")}. API Error: ${this.escape(reason || "жоқ")}. Token: ${connection.token_present || connection.tokenPresent ? "бар" : "жоқ"}. Жолдар: ${this.escape(paths || "тексерілмеді")}.</p>
            </section>
            <section>
                <h3>Dashboard</h3>
                <p class="pm-note">Санды Python есептейді. Дереккөз: GitHub Issues, Pull Requests, Commits. open_issues_count PR-ды қосады, сондықтан карточкада ол сан қолданылмайды.</p>
                <div class="pm-metrics">
                    ${this.card("Total Issues", "Issue, PR емес", show(metrics.totalTasks))}
                    ${this.card("Open Issues", "Ашық", show(metrics.openTasks))}
                    ${this.card("Closed Issues", "Жабық", show(metrics.completedTasks))}
                    ${this.card("In Progress", "Белгі", show(metrics.inProgress, data.labelNotes && data.labelNotes.inProgress))}
                    ${this.card("Blocked", "Белгі", show(metrics.blockedTasks, data.labelNotes && data.labelNotes.blocked))}
                    ${this.card("Pull Requests", "Алынған PR", show(data.pullRequests && data.pullRequests.fetched))}
                    ${this.card("Merged PR", "merged_at бар", show(data.pullRequests && data.pullRequests.merged))}
                    ${this.card("Commits", "Соңғы бет", show(data.commits && data.commits.fetched))}
                    ${this.card("Sprint Progress", "Тек мерзімі бар sprint", show(metrics.sprintProgress, metrics.sprintProgress === null || metrics.sprintProgress === undefined ? null : metrics.sprintProgress + "%"))}
                    ${this.card("Project Risks", "Дәлелі бар", offline ? "Дерек қолжетімсіз" : risks.length)}
                </div>
                <div class="pm-risks">
                    ${risks.length === 0 ? "<p>Дәлелі бар тәуекел жоқ.</p>" : risks.map((risk) => `<p><b>${this.escape(risk.title)}</b> · ${this.escape(risk.severity || "—")}<br>${this.escape(risk.evidence)}<br>${this.escape(risk.related || "")}<br>${this.escape(risk.action || "")}</p>`).join("")}
                </div>
            </section>
            <section>
                <h3>Task Manager</h3>
                <div class="pm-lang">
                    ${["all", "open", "closed", "in-progress", "blocked", "high"].map((name) => `<button class="btn btn-secondary" onclick="pmAssistant.filterTasks('${name}')">${name}</button>`).join("")}
                </div>
                <div id="pmTasks"></div>
            </section>
            <section>
                <h3>Team Activity</h3>
                ${this.activity(data)}
            </section>
            <section>
                <h3>Time Savings</h3>
                <p class="pm-note">Үш қолмен өлшеу бос болса, нәтиже «Өлшеу қажет».</p>
                <div class="pm-chat-form">
                    <input id="pmManual1" type="number" min="0" placeholder="Қолмен 1, минут">
                    <input id="pmManual2" type="number" min="0" placeholder="Қолмен 2, минут">
                    <input id="pmManual3" type="number" min="0" placeholder="Қолмен 3, минут">
                    <button class="btn btn-secondary" onclick="pmAssistant.saveTime()">Сақтау</button>
                </div>
                <p id="pmTimeResult"></p>
            </section>
            <section>
                <h3>Sprint Management</h3>
                <div class="pm-sprints">
                    ${(data.sprints || []).map((sprint) => this.sprintCard(sprint, connected ? "" : reason)).join("")}
                </div>
            </section>
            <section>
                <h3>AI Chat Assistant</h3>
                <div class="pm-lang">
                    <button class="btn btn-secondary" onclick="pmAssistant.setLang('kk')">Қазақша</button>
                    <button class="btn btn-secondary" onclick="pmAssistant.setLang('ru')">Русский</button>
                </div>
                <div class="pm-questions">
                    ${this.questions().map((item) => `<button class="btn btn-secondary" onclick="pmAssistant.ask(${JSON.stringify(item).replaceAll('"', "&quot;")})">${this.escape(item)}</button>`).join("")}
                </div>
                <div class="pm-chat-form">
                    <input id="pmQuestion" type="text" placeholder="Сұрағыңызды жазыңыз">
                    <button class="btn btn-success" onclick="pmAssistant.ask(document.getElementById('pmQuestion').value)">Сұрау</button>
                </div>
                <div id="pmAnswer" class="pm-answer"></div>
            </section>
            <section>
                <h3>Report Generator</h3>
                <div class="pm-actions">
                    <button class="btn btn-success" onclick="pmAssistant.generate('sprint-1')">Sprint 1 есебі</button>
                    <button class="btn btn-success" onclick="pmAssistant.generate('sprint-2')">Sprint 2 есебі</button>
                    <button class="btn btn-primary pm-inline" onclick="pmAssistant.generate('all')">Generate Report</button>
                </div>
                <div id="pmReport" class="pm-report"></div>
            </section>
            <section>
                <h3>Reports History</h3>
                <div id="pmHistory"><p>Тарих жүктеліп жатыр...</p></div>
            </section>
        `;
    },

    activity(data) {
        const commits = data.commits && data.commits.items || [];
        const pulls = data.pullRequests && data.pullRequests.items || [];
        const closed = (data.issues || []).filter((item) => item.state === "closed").sort((a, b) => String(b.closedAt || "").localeCompare(String(a.closedAt || "")))[0];
        if (data.connection && data.connection.status !== "connected") return "<p>Дерек қолжетімсіз</p>";
        return `
            <p>Соңғы commit: ${commits[0] ? this.escape(commits[0].date + " " + commits[0].sha + " " + commits[0].message) : "Дерек жоқ"}</p>
            <p>Соңғы PR: ${pulls[0] ? this.escape("#" + pulls[0].number + " " + pulls[0].title) : "Дерек жоқ"}</p>
            <p>Соңғы жабылған Issue: ${closed ? this.escape("#" + closed.number + " " + closed.title) : "Дерек жоқ"}</p>
            <ul>${commits.slice(0, 8).map((item) => `<li>${this.escape(item.date)} ${this.escape(item.sha)} ${this.escape(item.message)}</li>`).join("") || "<li>Commit жоқ</li>"}</ul>
        `;
    },

    filterTasks(mode) {
        const host = document.getElementById("pmTasks");
        const issues = (this.snapshot && this.snapshot.issues) || [];
        if (!host) return;
        if (this.snapshot && this.snapshot.connection && this.snapshot.connection.status !== "connected") {
            host.innerHTML = "<p>Дерек қолжетімсіз</p>";
            return;
        }
        const rows = issues.filter((item) => {
            const labels = (item.labels || []).join(" ").toLowerCase();
            if (mode === "open") return item.state === "open";
            if (mode === "closed") return item.state === "closed";
            if (mode === "in-progress") return labels.includes("progress");
            if (mode === "blocked") return labels.includes("block");
            if (mode === "high") return labels.includes("high") || labels.includes("priority-high");
            return true;
        });
        if ((mode === "in-progress" || mode === "blocked") && !rows.length) {
            host.innerHTML = "<p>Бұл белгі репозиторийде жоқ немесе сәйкес Issue жоқ. Сан ойдан қойылмады.</p>";
            return;
        }
        host.innerHTML = `<table class="pm-table"><thead><tr><th>#</th><th>Атауы</th><th>Күй</th><th>Белгі</th><th>Assignee</th><th>Жаңартылған</th><th>Сілтеме</th></tr></thead><tbody>${rows.slice(0, 40).map((item) => `<tr><td>${item.number}</td><td>${this.escape(item.title)}</td><td>${this.escape(item.state)}</td><td>${this.escape((item.labels || []).join(", "))}</td><td>${this.escape(item.assignee || "—")}</td><td>${this.escape((item.updatedAt || "").slice(0, 10))}</td><td>${item.url ? `<a href="${this.escape(item.url)}" target="_blank">GitHub</a>` : "—"}</td></tr>`).join("")}</tbody></table>`;
    },

    saveTime(readOnly) {
        const result = document.getElementById("pmTimeResult");
        if (!result) return;
        const keys = ["pmManual1", "pmManual2", "pmManual3"];
        if (!readOnly) {
            const values = keys.map((id) => document.getElementById(id).value);
            localStorage.setItem("pmManualTimes", JSON.stringify(values));
        }
        const saved = JSON.parse(localStorage.getItem("pmManualTimes") || "[]");
        keys.forEach((id, index) => {
            const input = document.getElementById(id);
            if (input && saved[index]) input.value = saved[index];
        });
        const numbers = saved.map((item) => Number(item)).filter((item) => Number.isFinite(item) && item > 0);
        result.textContent = numbers.length < 3 ? "Өлшеу қажет" : `Қолмен орташа: ${(numbers.reduce((sum, item) => sum + item, 0) / numbers.length).toFixed(1)} минут. Генерация, тексеру және түзету уақыты бөлек секундомермен алынбаса, таза үнем есептелмейді.`;
    },

    card(title, local, value) {
        return `<article class="pm-card"><span>${this.escape(title)}</span><b>${this.metric(value)}</b><small>${this.escape(local)}</small></article>`;
    },

    sprintCard(sprint, blockedReason) {
        if (blockedReason) {
            return `<article class="pm-sprint"><h4>${this.escape(sprint.name)}</h4><p>Дерек қолжетімсіз. ${this.escape(blockedReason)}</p></article>`;
        }
        return `
            <article class="pm-sprint">
                <h4>${this.escape(sprint.name)}</h4>
                <p>Мерзімі: ${this.metric(sprint.period)}</p>
                <p>Жалпы: ${this.metric(sprint.total)}</p>
                <p>Орындалған: ${this.metric(sprint.completed)}</p>
                <p>Орындалмаған: ${this.metric(sprint.pending)}</p>
                <p>Кешіккен: ${this.metric(sprint.overdue)}</p>
                <p>Орындалу пайызы: ${sprint.progress === null || sprint.progress === undefined ? "Ақпарат жеткіліксіз" : this.escape(sprint.progress + "%")}</p>
                <p>Нәтиже: ${this.escape(sprint.result || sprint.reason || "Ақпарат жеткіліксіз")}</p>
            </article>
        `;
    },

    questions() {
        if (this.lang === "ru") {
            return [
                "Сделай отчет по Sprint 1.",
                "Проанализируй результат Sprint 2.",
                "Какие задачи просрочены?",
                "Какие есть риски?",
                "Какие задачи не выполнены?",
                "Сравни два спринта.",
                "Дай рекомендации для следующего спринта.",
                "Оцени текущее состояние проекта."
            ];
        }
        return [
            "Sprint 1 бойынша есеп жаса.",
            "Sprint 2 нәтижесін талда.",
            "Қандай тапсырмалар кешігіп жатыр?",
            "Қандай тәуекелдер бар?",
            "Қандай тапсырмалар орындалмаған?",
            "Екі Sprint-ті салыстыр.",
            "Келесі Sprint үшін ұсыныстар бер.",
            "Жобаның қазіргі жағдайын бағала."
        ];
    },

    setLang(lang) {
        this.lang = lang;
        const box = document.querySelector(".pm-questions");
        if (!box) return;
        box.innerHTML = this.questions().map((item) => `<button class="btn btn-secondary" onclick="pmAssistant.ask(${JSON.stringify(item).replaceAll('"', "&quot;")})">${this.escape(item)}</button>`).join("");
    },

    async ask(question) {
        const answer = document.getElementById("pmAnswer");
        if (!answer || !question) return;
        answer.textContent = "Жауап дайындалып жатыр...";
        const response = await fetch("/api/pm/chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ question, lang: this.lang })
        });
        const body = await response.json();
        const text = body.answer || body.error || "Жауап жоқ";
        const note = body.modelUsed ? "" : "\n\nДереккөз: GitHub фактісі. Модель жалған жауап берген жоқ.";
        answer.textContent = text + (body.warning ? `\n\n${body.warning}` : "") + note;
    },

    async generate(sprint) {
        const report = document.getElementById("pmReport");
        report.textContent = "Есеп жиналып жатыр...";
        const response = await fetch("/api/pm/report", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ sprint })
        });
        const body = await response.json();
        const blocks = body.reports || [];
        if (!blocks.length) {
            report.textContent = body.error || body.message || "Есеп жасалмады.";
        } else {
            report.innerHTML = blocks.map((item) => {
                if (item.markdown) {
                    return `<p><b>${this.escape(item.sprint)}</b> — <a href="/api/pm/reports/download?name=${encodeURIComponent(item.file)}">Жүктеп алу</a></p><pre>${this.escape(item.markdown)}</pre>`;
                }
                return `<p><b>${this.escape(item.sprint || sprint)}</b> — ${this.escape(item.error || "Есеп жасалмады")}</p>`;
            }).join("");
        }
        await this.loadHistory();
    },

    async loadHistory() {
        const history = document.getElementById("pmHistory");
        if (!history) return;
        const response = await fetch("/api/pm/reports");
        const body = await response.json();
        const rows = body.reports || [];
        if (!rows.length) {
            history.innerHTML = "<p>Сақталған Sprint есебі жоқ.</p>";
            return;
        }
        history.innerHTML = `
            <table class="pm-table">
                <thead><tr><th>Sprint</th><th>Report Date</th><th>Report Status</th><th>Файл</th></tr></thead>
                <tbody>
                    ${rows.map((row) => `<tr><td>${this.escape(row.sprint)}</td><td>${this.escape(row.date || "—")}</td><td>${this.escape(row.status)}</td><td>${row.file ? `<a href="/api/pm/reports/download?name=${encodeURIComponent(row.file)}">${this.escape(row.file)}</a>` : "—"}</td></tr>`).join("")}
                </tbody>
            </table>
        `;
    }
};

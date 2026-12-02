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
                    <button class="btn btn-secondary" onclick="pmAssistant.load()">Жаңарту</button>
                </div>
                <p class="pm-note">Дерек көзі: GitHub API. Пікір анализаторына тәуелсіз. Жоқ дерек ойдан толтырылмайды.</p>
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
        await this.loadHistory();
    },

    view(data) {
        const metrics = data.metrics || {};
        const risks = metrics.projectRisks || [];
        const repo = data.repository || {};
        const warning = data.message || (data.warnings || []).join(" ");
        const source = repo.fullName
            ? `<p class="pm-note">GitHub: ${this.escape(repo.fullName)} · ${this.escape(repo.branch || "")} · ${this.escape(repo.projectPath || "")} · PR ${this.metric(data.pullRequests ? data.pullRequests.fetched : null)} · commits ${this.metric(data.commits ? data.commits.fetched : null)}</p>`
            : "";
        return `
            ${source}
            ${warning ? `<p class="pm-warning">${this.escape(warning)}</p>` : ""}
            <section>
                <h3>Dashboard</h3>
                <div class="pm-metrics">
                    ${this.card("Total Tasks", "Жалпы тапсырмалар", metrics.totalTasks)}
                    ${this.card("Completed Tasks", "Орындалған", metrics.completedTasks)}
                    ${this.card("Open Tasks", "Ашық", metrics.openTasks)}
                    ${this.card("Overdue Tasks", "Кешіккен", metrics.overdueTasks)}
                    ${this.card("Active Sprint", "Белсенді Sprint", metrics.activeSprint)}
                    ${this.card("Sprint Progress", "Прогресс", metrics.sprintProgress === null || metrics.sprintProgress === undefined ? null : metrics.sprintProgress + "%")}
                    ${this.card("Project Risks", "Тәуекелдер", risks.length)}
                </div>
                <div class="pm-risks">
                    ${risks.length === 0 ? "<p>Ереже бойынша тәуекел жоқ.</p>" : risks.map((risk) => `<p><b>${this.escape(risk.title)}</b> — ${this.escape(risk.evidence)}</p>`).join("")}
                </div>
            </section>
            <section>
                <h3>Sprint Management</h3>
                <div class="pm-sprints">
                    ${(data.sprints || []).map((sprint) => this.sprintCard(sprint)).join("")}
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

    card(title, local, value) {
        return `<article class="pm-card"><span>${this.escape(title)}</span><b>${this.metric(value)}</b><small>${this.escape(local)}</small></article>`;
    },

    sprintCard(sprint) {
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

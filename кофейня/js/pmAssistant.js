const pmAssistant = {
    busy: false,

    escape(value) {
        return String(value ?? "")
            .replaceAll("&", "&amp;")
            .replaceAll("<", "&lt;")
            .replaceAll(">", "&gt;");
    },

    isStaff() {
        return typeof auth !== "undefined" && auth.currentUser && (auth.currentUser.role === "manager" || auth.currentUser.role === "admin");
    },

    sprintBlock(sprint) {
        if (!sprint) return "<p>Ақпарат жеткіліксіз</p>";
        const issues = (sprint.issues || []).map((item) => `<li>#${item.number} ${this.escape(item.title)} — ${this.escape(item.state)}</li>`).join("");
        return `
            <div class="ai-high">
                <h4>${this.escape(sprint.name)} · ${this.escape(sprint.start)} — ${this.escape(sprint.end)}</h4>
                <p>${this.escape(sprint.calendar_note)}</p>
                <p>Бастапқы: ${sprint.planned}. Ашық: ${sprint.open}. Жабық: ${sprint.closed}. Pull request: ${sprint.pull_count}. Commit: ${sprint.commit_count}.</p>
                <p>In Progress белгісі: ${sprint.in_progress && sprint.in_progress.length ? sprint.in_progress.join(", ") : "Ақпарат жеткіліксіз"}.</p>
                <p>Blocked: ${sprint.blocked && sprint.blocked.length ? sprint.blocked.join(", ") : "белгі жоқ"}.</p>
                <ul>${issues}</ul>
            </div>
        `;
    },

    render() {
        const main = document.getElementById("mainContent");
        if (!main) return;
        if (!this.isStaff()) {
            main.innerHTML = `<div class="content-section"><h2>PM Assistant</h2><p>Бұл бөлім менеджерге арналған.</p></div>`;
            return;
        }
        main.innerHTML = `
            <div class="content-section">
                <section class="ai-panel">
                    <div class="ai-panel-head">
                        <h3>PM AI Assistant</h3>
                        <p>Санды Python есептейді. Модель тек мәтін жазады. Пікір талдауынан бөлек.</p>
                    </div>
                    <div class="ai-actions">
                        <button class="btn btn-success" onclick="pmAssistant.generate()">Generate Report</button>
                    </div>
                    <div id="pmStatus" class="ai-status"></div>
                    <div id="pmBody"><p>Дерек жүктеліп жатыр.</p></div>
                </section>
            </div>
        `;
        this.load();
    },

    setStatus(message, isError) {
        const box = document.getElementById("pmStatus");
        if (!box) return;
        box.textContent = message;
        box.className = isError ? "ai-status ai-error" : "ai-status";
    },

    async load() {
        try {
            const response = await fetch("/api/pm/status");
            const body = await response.json();
            this.draw(body);
        } catch {
            this.setStatus("Серверге қосылу мүмкін болмады.", true);
        }
    },

    draw(body) {
        const host = document.getElementById("pmBody");
        if (!host || !body) return;
        const facts = body.facts;
        const github = facts
            ? `Қосылған. ${this.escape(facts.repository)}. Ашық Issue ${facts.issues_open}, жабық ${facts.issues_closed}, біріктірілген PR ${facts.pulls_merged}.`
            : "Ақпарат жеткіліксіз";
        const ollama = body.ollama
            ? `Ollama қосылған. Күтілетін модель: ${body.model_expected}.`
            : (body.ollama_error || "Ollama қосылмаған.");
        const actions = facts && facts.actions && facts.actions.length
            ? facts.actions.map((item) => `<li>${this.escape(item.name)} · ${this.escape(item.conclusion)} · ${this.escape(item.created_at)}</li>`).join("")
            : "<li>Ақпарат жеткіліксіз</li>";
        const history = (body.history || []).map((name) => `<li>${this.escape(name)}</li>`).join("") || "<li>Әлі жоқ</li>";
        const runs = body.meta && body.meta.runs ? body.meta.runs : [];
        const analysis = runs.length
            ? runs.map((item) => `<li>${this.escape(item.prompt)} / ${this.escape(item.sprint)}: ${this.escape(item.provider || "қате")} ${this.escape(item.model || "")}, ${item.seconds} с. ${this.escape(item.error || "")}</li>`).join("")
            : "<li>Ақпарат жеткіліксіз</li>";
        const sprints = facts && facts.sprints ? facts.sprints : [];
        host.innerHTML = `
            <div class="ai-high"><h4>Dashboard</h4><p>${github}</p><p>${this.escape(facts ? facts.milestone_note : "Ақпарат жеткіліксіз")}</p></div>
            <div class="ai-high"><h4>GitHub Connection</h4><p>${github}</p></div>
            ${this.sprintBlock(sprints[0])}
            ${this.sprintBlock(sprints[1])}
            <div class="ai-high"><h4>GitHub Actions</h4><ul>${actions}</ul></div>
            <div class="ai-high"><h4>AI Analysis</h4><p>${this.escape(ollama)}</p><ul>${analysis}</ul></div>
            <div class="ai-high"><h4>Report History</h4><ul>${history}</ul></div>
            <div class="ai-high"><h4>Verification Log</h4><p>Журнал: docs/lab13/verification_log.md. Соңғы автоматты үлес экрандағы AI Analysis қатарында.</p></div>
            <div class="ai-high"><h4>Time Savings</h4><p>Қолмен үш өлшеу енгізілмеген. Таза үнем есептелмейді. Генерация секунды AI Analysis тізімінде.</p></div>
        `;
    },

    async generate() {
        if (this.busy) return;
        this.busy = true;
        this.setStatus("GitHub дерегі алынып, есеп жазылып жатыр. Бұл бірнеше минут алуы мүмкін.");
        try {
            const response = await fetch("/api/pm/generate", { method: "POST" });
            const body = await response.json();
            if (!body.ok) {
                this.setStatus(body.error || "Есеп жасалмады", true);
                return;
            }
            const provider = body.meta && body.meta.runs && body.meta.runs[0] ? body.meta.runs[0].provider : "";
            this.setStatus(provider === "ollama"
                ? "Есеп сақталды."
                : "Ollama qwen2.5:3b қосылмаған. Есеп жергілікті GGUF арқылы сақталды, ол qwen2.5:3b емес.");
            await this.load();
        } catch {
            this.setStatus("Сервер жауап бермеді. Жалған сәттілік көрсетілмейді.", true);
        } finally {
            this.busy = false;
        }
    }
};

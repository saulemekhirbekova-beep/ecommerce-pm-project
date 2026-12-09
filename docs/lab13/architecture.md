# Архитектура

Екі бөлек функция бар. Пікір талдауы `POST /api/ai/analyze`. PM Assistant `GET /api/pm/status` және `POST /api/pm/generate`.

1. `scripts/github_client.py` GitHub API-ден Issue, PR, commit, milestone, Actions алады. Токен `GH_TOKEN` немесе жергілікті git credential. Файлға жазылмайды.
2. `scripts/facts_builder.py` ашық, жабық, PR, commit санын есептейді.
3. `scripts/ai_generator.py` алдымен Ollama `qwen2.5:3b`, `http://127.0.0.1:11434/api/generate`, temperature 0.2, stream false. Қосылмаса және орта GitHub-hosted болмаса, жергілікті `qwen2.5-1.5b-instruct-q4_k_m.gguf` іске қосылады. Ол 3b деп аталмайды.
4. `scripts/report_validator.py` жолдарды факт сөздігімен салыстырады.
5. `scripts/weekly_status.py` Markdown жазады.

Экран: `кофейня/js/pmAssistant.js`. Менеджер мен әкімші ғана ашады.

GitHub Actions `ubuntu-latest` ішінде localhost осы компьютердің Ollama-сы емес. `PM_RUNTIME=github` кезінде жергілікті GGUF өшіріледі. Ollama керек болса, репозиторий айнымалысы `PM_RUNNER` self-hosted runner аты, `OLLAMA_BASE_URL` localhost болмауы керек.

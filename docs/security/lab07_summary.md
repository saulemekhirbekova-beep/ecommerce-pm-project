# ЛЗ 7. Қорытынды

Есеп күні: 2026-12-09. Жоба: Coffee Shop Management System, қалта `кофейня/`. Иесі: Сауле. Бір орындаушы. ЛЗ 3–6 файлдары өзгертілмеді. `kofeinya-ci` workflow өзгертілмеді.

## Не шықты

23 тәуекел. Жалпы EMV: 83.40 сағат. ЛЗ 5 үлгісіндегі 54 сағаттан 29.40 сағатқа көп. Тәуекел резерві 83.40. Басқару резерві ретінде 54 сағат бөлек қалады. Екеуі қосылмайды.

Топ-5: R02 уақыт 12.00, R04 жергілікті сақтау 9.00, R03 мерзім 7.20, R07 браузер деректері 6.60, R20 қалпына келтіру сынағы 5.00.

STRIDE алты санаты жабылды. Көбі Open. Статикалық файл жолының `ROOT` тексерісі Mitigated. AI жауабын автожіберу жоқ.

Trivy 0.77.0: `cross-spawn` 7.0.6 CRITICAL, `tar` 7.5.23 HIGH. Екеуі `node-llama-cpp` тәуелділігі. Gitleaks 8.30.1: 20 commit ішінде құпия жоқ. `finmodel.ods` blob толық оқылмады.

Сәйкестік парағы кодтағы өрістер бойынша толты. Келісім мәтіні мен сақтау мерзімі жоқ. ЖОО ережесі және № 326-VIII күшіне ену күні: Тексеру қажет.

Үш шара GitHub Issue және «Кофейня тақтасы» Todo бағанында:

- [#43](https://github.com/saulemekhirbekova-beep/ecommerce-pm-project/issues/43) құпия кілт, мерзімі 2026-12-16, R06
- [#44](https://github.com/saulemekhirbekova-beep/ecommerce-pm-project/issues/44) көшірме және қалпына келтіру, мерзімі 2026-12-23, R07 және R20
- [#45](https://github.com/saulemekhirbekova-beep/ecommerce-pm-project/issues/45) авторизация және дерек, мерзімі 2026-12-30, R10, R11, R21, R23

Тақта: https://github.com/users/saulemekhirbekova-beep/projects/5

## Файлдар

- `docs/security/raid.md`
- `docs/security/emv_analysis.md`
- `docs/security/emv_check.py`
- `docs/security/stride_threat_model.md`
- `docs/security/threat_dragon_model.json`
- `docs/security/compliance_checklist.md`
- `docs/security/trivy_report.md`
- `docs/security/gitleaks_report.md`
- `docs/security/sbom.cdx.json`
- `docs/security/lab07_summary.md`
- `docs/security/screenshots/README.md`

## Threat Dragon

Модель `docs/security/threat_dragon_model.json` Threat Dragon v2.6.2-latest ішіне импортталды. Нұсқа 2.2.0 қабылданды, диаграмма ашылды. Атауы: «Тапсырыс және localStorage». Иесі: Сауле.

Диаграммада: External User, Coffee Shop Web Application, localStorage restaurant_data, API Server, AI Service, төрт data flow, екі trust boundary (Браузер шекарасы, Компьютер шекарасы).

Есеп: 7 қауіп. Open 6, Mitigated 1. Mitigated тек статикалық файл жолы (`filePath.startsWith(ROOT)`). Қалған шаралар орындалмаған, Open қалды.

STRIDE: Spoofing, Tampering, Repudiation, Information Disclosure, Denial of Service, Elevation of Privilege.

Кенептегі flow жазуы құралда әдепкі «Data Flow» болып тұрады. Атаулар модельдің `data.name` өрісінде және есепте қазақша. Диаграмма скриншотында сол атаулар көрсетілген.

## Скриншоттар

Барлығы `docs/security/screenshots/` ішінде. Құпия мән жоқ.

| Файл | Нені дәлелдейді |
| --- | --- |
| threat-dragon-main.png | Threat Dragon v2.6.2 негізгі терезесі, local-user сессиясы |
| threat-model-diagram.png | Coffee Shop диаграммасы: компоненттер, ағындар, trust boundary |
| stride-threats.png | Spoofing, Elevation of Privilege, Tampering, Repudiation, Information Disclosure |
| stride-threat-details.png | Қалған жолдар: Tampering Mitigated және Denial of Service Open, сипаттама мен қорғаныс |
| raid-register.png | GitHub-тағы RAID журналы |
| emv-analysis.png | EMV кестесі, қосынды 83.40 сағат |
| trivy-results.png | Trivy командасы: CRITICAL 1, HIGH 24, MEDIUM 1, барлығы 26 |
| gitleaks-results.png | Gitleaks командасы: 21 commit, no leaks found. `finmodel.ods` blob оқылмады |
| compliance-checklist.png | Сәйкестік чек-парағының басы |
| github-issues.png | #45, #44, #43 үш SECURITY issue |

Gitleaks скриншоты 2026-12-09 12:28 қайта жүргізілді. Алдыңғы мәтінді есеп 20 commit еді. Кейінгі commit қосылған соң 21 commit шықты. Құпия екі ретте де жоқ.

Тексеру командасы:

```powershell
python docs/security/emv_check.py
```

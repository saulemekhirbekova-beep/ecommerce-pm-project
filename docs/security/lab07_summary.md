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

Threat Dragon: https://www.threatdragon.com/ адресін ашып, Open an existing model деп `threat_dragon_model.json` файлын таңдаңыз. Диаграмма атауы: «Тапсырыс және localStorage».

Тексеру командасы:

```powershell
python docs/security/emv_check.py
```

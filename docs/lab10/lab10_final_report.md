# ЛЗ 10 қорытынды

Күні: 2026-12-09. Өнім: `кофейня/`. HTML, CSS, JavaScript. Сервер: `node server.js`. Python жоба емес. Pytest тек `tests/test_smoke_api.py` үшін қалды.

## Бастапқы жағдай

`.github/workflows/ci.yml` бұрын `kofeinya-ci` деп аталатын, Python тексерулерін орындайтын. Dockerfile жоқ. `package.json` кофейняда бар, өндірістік тәуелділік жоқ. `gh` орнатылмаған. Git дайын токені бар, ол файлға жазылмады.

## Pipeline

Файл сол орнында кеңейтілді. Іске қосылуы: `main` push және Pull Request. Шектеу: 10 минут.

Кезеңдер: checkout, Python 3.11, бұрынғы құжат және қаржы тексеруі, Monte Carlo, ескі DORA проксиі, pytest, Node 22, `node --check`, `node tests/run-all.js --skip-ai`, 9 модульдің файлдық қамтуы, `npm audit`, Gitleaks 8.24.2, статикалық build, artifact, `scripts/dora.py`.

Actions нұсқасы: `checkout@v7`, `setup-python@v7`, `setup-node@v7`, `upload-artifact@v7`. Олардың `action.yml` файлы `node24` деп белгіленген. Бұрынғы v4/v5 Node.js 20 ескертуін беретін. Жаңа жүгіріс осы өзгерістен кейін тексеріледі.

ESLint қосылмады. Жобада eslint баптауы жоқ, бар код стиль үшін өзгертілмеді. Lint — синтаксис.

Жолдық coverage өлшенбеді. Тест кодты `vm` ішінде орындайды, c8 оны көрмейді. Шектеу 50% файлдық қамтуға қойылды. 9 модульдің 9-ы бар, нәтиже 100%.

## Жергілікті тексеру

| Тексеру | Нәтиже |
| --- | --- |
| node --check | 21 файл, қате жоқ |
| Node тест `--skip-ai` | PASS 22, FAIL 0, BLOCKED 4 |
| pytest | 11 passed |
| npm audit | 0 vulnerabilities |
| Gitleaks `--no-git` | no leaks found |
| Build | 34 файл |
| scripts/dora.py | commits 37, PR 4, runs 43, deployments 0 |
| dashboard/app.py | `dashboard/output/dora_dashboard.png` |

Git тарихын Gitleaks оқи алмады: `finmodel.ods` blob қатесі. Сондықтан CI жұмыс ағашын қарайды. Тарихтағы құпия осы жүгірісте расталмады. ЛЗ 7-де Gitleaks құпия таппаған.

PR #49 қосылған: https://github.com/saulemekhirbekova-beep/ecommerce-pm-project/pull/49. Ол жабық. Жаңа PR ашылмады, `main` қайта қосылмады. Кейінгі түзету `feature/lab10-cicd-dora` тармағында қалады.

Жасыл жүгіріс, Actions v7: https://github.com/saulemekhirbekova-beep/ecommerce-pm-project/actions/runs/48256567257. Ұзақтығы 18 секунд. Барлық кезең success. Node.js 20 ескертуі жоқ. Артефакт сол жүгірісте сақталды. Бұрынғы v4 жүгіріс те жасыл: https://github.com/saulemekhirbekova-beep/ecommerce-pm-project/actions/runs/48254388754. Бірінші жүгіріс Gitleaks өз файлын оқып қызыл болған.

## DORA

Deploy — стендке шығару. CI success deploy емес.

Төрт метрика `NOT AVAILABLE`. Деңгей анықталмаған. Streamlit тақтасы баған салмайды және 0 жазбайды. Мәтін: «Дерек жеткіліксіз». API жазбаларының графигі commit, PR және workflow санын көрсетеді. Deployment жиілігі ол графикте жоқ.

## Жақсарту

1. PR кезінде CI. Іске асырылды.
2. Автоматты deploy. Іске асырылмады. Pages қосылмады. Болжам `improvement_plan.md` ішінде. Қайта өлшеу 2026-12-23.

## Релиз және кері қайтару

Релиз жоспар. Терезе: сәрсенбі, 11:00–12:00, Asia/Almaty. Жауапты: жалғыз орындаушы.

Кері қайтару шешімін бір өзі сол орындаушы қабылдайды. Мақсат 30 минут, өлшем емес.

## main қорғауы

Осы есеп жазылғанда branch protection қойылмады. Бір approval талап етілмеді: екінші ревьюер жоқ, оны ойдан қоюға болмайды. Тікелей push тыйымы қосылса, жалғыз орындаушы өз PR-ын өзі бекіте алмауы мүмкін. Қолмен баптау: Settings → Rules → Rulesets → `main`. PR міндетті. CI міндетті, тексеру аты `CI`. Approval санын 0 қалдыру. Тармақ 3 күннен ұзақ тұрмайды деген келісім `wiki/Lab10.md` ішінде. Бұл платформа ережесі емес.

## Шектеу

- Өндірістік стенд жоқ.
- Actions нәтижесі PR-дан кейін ғана белгілі.
- Жолдық coverage жоқ.
- `scripts/dora_metrics.py` әлі commit проксиін басады. Ол осы есептің саны емес.

# Релиз тізімі

Жоспар. 2026-12-09 күні релиз жасалмады. Құсбелгі қойылған жол осы зертханада жергілікті тексерілді. Deployment жолы бос.

- [x] Барлық тестілер өтті. Node: PASS 22, FAIL 0. pytest: 11 passed.
- [x] CI жасыл. Actions v7: https://github.com/saulemekhirbekova-beep/ecommerce-pm-project/actions/runs/48256567257
- [x] Қауіпсіздік тексерісі өтті. `кофейня` npm audit: 0 vulnerabilities.
- [x] Құпия токендер кодта жоқ. Gitleaks 8.24.2, `--no-git`, no leaks found.
- [x] Build сәтті. `BUILD OK files=34`.
- [x] Артефакт сақталды. Аты: `coffee-shop-static`. Жергілікті `dist/` репозиторийге кірмейді.
- [ ] Deployment тексерілді. Deployments саны 0.
- [x] Негізгі функциялар жұмыс істейді. Мәзір, тапсырыс, күй, төлем тесттері PASS.
- [x] Релиз туралы ақпарат дайын. `release_plan.md`.

# DORA тақтасы

Іске қосу, репозиторий түбінен:

```
python scripts/dora.py
python dashboard/app.py
```

Екінші команда `dashboard/output/index.html` және `dashboard/output/dora_dashboard.png` жасайды. HTML файлын браузерде ашыңыз.

`GH_TOKEN` болса, скрипт соны оқиды. Токен файлға жазылмайды. Токенсіз де ашық репозиторийді оқуға болады. Шектеуге тірелсе, GitHub → Settings → Developer settings → Fine-grained token, тек осы репозиторийді оқу. Содан кейін Actions secret атауы `GH_TOKEN` емес: workflow ішіндегі `secrets.GITHUB_TOKEN` дайын токен, оны қолмен қою керек емес.

Deployment жоқ кезде төрт метриканың мәні `Дерек жеткіліксіз`. Ол 0 емес.

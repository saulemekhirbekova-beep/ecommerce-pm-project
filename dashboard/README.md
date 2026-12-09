# DORA тақтасы

Репозиторийде `coffee-shop/` қалтасы жоқ. Тақта осы `dashboard/` қалтасында.

Іске қосу, репозиторий түбінен:

```
pip install -r dashboard/requirements.txt
python scripts/dora.py
streamlit run dashboard/app.py
```

Бет қазақ тілінде. Төрт метриканың мәні дерек жоқ кезде «Дерек жеткіліксіз». Ол баған да, нөл де емес.

`GH_TOKEN` тек орта айнымалысы. Кодқа жазылмайды. Actions ішінде дайын `secrets.GITHUB_TOKEN` қолданылады.

# ЛЗ 6. Мерзімнің ықтималдық болжамы

Coffee Shop Management System. Орындаушы: 1 адам. Нәтиже `lab6/` ішінде. ЛЗ 5 файлдары және `kofeinya-ci` өзгермеген.

## Құрылым

```text
lab6/
  data/throughput.csv
  notebook/monte_carlo.ipynb
  charts/throughput_histogram.png
  charts/cumulative_probability.png
  presentation/customer_forecast.pptx
  docs/planning_poker.md
  docs/forecast_report.md
  docs/data_source.md
  README.md
```

## Іске қосу

Жұмыс бумасы репозиторий түбірі.

```powershell
python -m jupyter nbconvert --to notebook --execute lab6\notebook\monte_carlo.ipynb --inplace --ExecutePreprocessor.timeout=180
```

Бір рет орнату: `python -m pip install jupyterlab numpy pandas matplotlib python-pptx`.

Дән 42. 10 000 жүгіру. N = 12. Есеп күнін код өзі алады.

## CI

Қолданыстағы `kofeinya-ci` `scripts/monte_carlo.py` файлын басқа дәнмен және басқа дерекпен тексереді. Сол қадамға бұл notebook қосылмады, себебі ескі тексеру бұзылмауы керек. Notebook-ты бөлек тексеру керек болса, жоғарыдағы команда жеке қадам бола алады. Ол қазіргі workflow-қа кірмеген.

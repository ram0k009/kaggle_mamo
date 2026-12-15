# Прогноз месячных продаж 1656 товаров (Kaggle, метрика WAPE)

Прогноз продаж каждого товара на декабрь 2021, январь и февраль 2022 по истории с 2019-01 по 2021-11.
Финальная модель: для каждого из трех месяцев прогноза свой GradientBoostingRegressor
(loss='absolute_error', продажи в долях от уровня товара), к ее прогнозу добавлено 20% прогноза
как год назад. Подробности, таблицы WAPE и MASE и выводы в [REPORT.md](REPORT.md).

Результат: Public WAPE 0.35566. На валидации по четырем окнам средний WAPE 0.259 против 0.314
у seasonal baseline («как год назад»).

## Состав репозитория

| Путь | Что это |
| --- | --- |
| `src/make_submission.py` | собирает `submissions/submission.csv` с нуля |
| `src/validate.py` | проверка на четырех окнах: WAPE и MASE модели и baseline |
| `evaluate_sku.py` | WAPE и MASE по SKU |
| `notebooks/01_eda.ipynb` | анализ данных |
| `notebooks/02_baselines.ipynb` | валидация и baseline |
| `notebooks/03_model.ipynb` | путь к финальной модели, эксперименты |
| `submissions/` | `submission.csv` (итоговый файл) и `validation.csv` (прогноз на окне 2021-08) |
| `REPORT.md` | отчет |
| `requirements.txt` | версии библиотек для воспроизведения |
| `requirements-notebooks.txt` | дополнительно для блокнотов |

Данные в репозитории не хранятся (`data/` и `*.csv` в `.gitignore`, кроме файлов в `submissions/`).

## Как получить submission.csv с нуля (Linux, только CPU)

Нужен Python 3.12 (проверено на 3.12.10).

```bash
git clone <ссылка на этот репозиторий>
cd <папка репозитория>

python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# положить файлы данных в data/
mkdir -p data
cp /путь/к/train.csv data/train.csv
cp /путь/к/test.csv  data/test.csv

python src/make_submission.py
```

Результат: `submissions/submission.csv` со столбцами `id` и `prediction`, 4968 строк, порядок строк
как в `data/test.csv`. В конце запуска скрипт печатает время работы (на windows 29 сек).

Что нужно для запуска:
- файлы `data/train.csv` и `data/test.csv` (файл `sample_submission.csv` не нужен);
- интернет только для `pip install`;

Воспроизводимость:
- все версии библиотек зафиксированы в `requirements.txt`;
- случайное зерно задано (`random_state=42`), других источников случайности в коде нет;
- скрипт использует только пути относительно корня репозитория и работает из любой текущей папки;

## Как проверить качество на валидации

Проверка на четырех окнах (cutoff 2020-10, 2020-11, 2020-12, 2021-08): для каждого окна модель
обучается только на данных до cutoff и прогнозирует следующие 3 месяца, как на Kaggle.

```bash
python src/validate.py
```

Скрипт печатает и сохраняет в `submissions/validation_summary.csv` таблицу: WAPE, медиана MASE и доля
SKU с MASE < 1 для итоговой модели и для baseline (seasonal, mean_12m, last_month). 

Проверка одного окна скриптом курса (прогноз окна 2021-08 лежит в `submissions/validation.csv`):

```bash
python evaluate_sku.py --train data/train.csv --submission submissions/validation.csv --cutoff 2021-08
```

## Блокноты

Порядок: `01_eda` -> `02_baselines` -> `03_model`. Для запуска:

```bash
pip install -r requirements-notebooks.txt
jupyter lab
```

В блокнотах путь к данным записан для компьютера автора (`E:/kaggle_mamo/data/...`); при запуске у себя
замените его на `data/train.csv`. Для воспроизведения итогового файла блокноты не нужны.

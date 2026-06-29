# `pipeline/`

Тонка обгортка. Сам конвеєр тепер живе в корені проєкту (`../run_all.py`) — єдине джерело правди,
без дублювання коду. Цей файл просто запускає його:

```bash
python3 pipeline/run_all.py                 # завантажити дані з GitHub + аналіз + усі звіти
python3 pipeline/run_all.py --report-only   # лише перебудувати звіти
python3 pipeline/run_all.py --no-reports    # лише аналіз
```

Те саме, що й `python3 run_all.py` з кореня. Опис усього проєкту — у кореневому `README.md`.

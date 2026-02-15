# Mini Parser: books.toscrape.com → Excel/CSV + logs + incremental

Тестовый проект:
- парсинг каталога с пагинацией (HTML → данные)
- экспорт результата в Excel и CSV
- логирование запусков
- инкрементальный режим: отдельная выгрузка **только новых** записей (дельта)

Источник: https://books.toscrape.com/

---

## Tech stack
- Python 3.12+
- requests, beautifulsoup4, lxml
- pandas, openpyxl

---

## Setup (WSL / Ubuntu)
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -U pip
pip install requests beautifulsoup4 lxml pandas openpyxl

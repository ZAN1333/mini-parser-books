# Mini Parser (Demo): books.toscrape.com → Excel/CSV + logs

Тестовый проект:
- сбор карточек с пагинацией
- экспорт в Excel и CSV
- логирование запусков и ошибок

Источник: https://books.toscrape.com/ 

## Setup (WSL / Ubuntu)
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -U pip
pip install requests beautifulsoup4 lxml pandas openpyxl

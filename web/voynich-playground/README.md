# Voynich playground

Генератор на слогах в браузере: тот же Python, что в репозитории, через Pyodide.
Числа считает `metrics.py`, канон берёт из `canon.py` — формул в браузере нет.

## Как открыть

Площадка выкладывается на GitHub Pages из этого каталога
(`.github/workflows/pages.yml`):

- один раз: репозиторий → **Settings → Pages → Source: GitHub Actions**;
- после push в `main` (или ручного запуска workflow `pages`) —
  <https://kirillvy.github.io/voynich-constraints/>.

Первый запуск качает Pyodide (~10 МБ) с CDN, поэтому страница думает 10–30 секунд.

## Как пользоваться

- **Пресеты**: «по умолчанию» (237 ручных чтений), «ближе к ядру» (learned,
  1 000 слов, 6/7), «то же на 30 000 слов» (4/7).
- **Механизм**: модель, порядок, длина, буфер, k/t, контроль, вес, seed, объём.
- **Числа**: получено / канон / отклонение / коридор; зелёная строка — в коридоре.
- **Закодировать**: текст → поток слов рукописи и обратно (компактный режим или
  битовый, обратимость видно рядом с кнопками).

Ссылки прямо с параметрами:

```
/?lang=en&preset=close
/?preset=close&text=Hello%20Voynich
```

## Пересобрать бандл

Если поменялись `scripts/`, `data/` или модель:

```bash
./run -m scripts.tools.playground_bundle
git add web/voynich-playground/bundle.zip && git commit -m "playground: бандл"
```

Бандл — zip без `__pycache__`: `scripts/`, `data/device`, `data/words` и
сокращённая `eva_lines.jsonl`.

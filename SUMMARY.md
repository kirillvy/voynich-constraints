# Рукопись Войнича: что показала проверка

Одностраничное резюме. Полные данные и ограничения — в [RESULTS.ru.md](RESULTS.ru.md),
обзор — в [README.md](README.md).

---

## Русский

**Вопрос.** Рукопись Войнича (Библиотека Бейнеке, MS 408; 227 страниц, XV век) — это
настоящий текст на неизвестном языке, шифр, или имитация? В работе проверялись все
три версии на статистике самой рукописи и на семи реальных корпусах сравнения
(венецианские рецептарии и травники, латынь Плиния и Цезаря, средневековая латынь
рукописей, латинская алхимия 1515–1648, окситанский сборник).

**Метод.** Восемь чисел, которые считаются одинаково для любого текста: размер
словаря, доля слов, встречающихся один раз, длина слова, энтропия второго порядка,
число возможных продолжений, доля десяти самых частых пар букв, связь букв внутри
слова и связь на границе слов.

**Что осталось после проверки.** Пять пунктов; два из них — не независимые факты
(плотность была ошибкой объёма, стык сводится к одной парной таблице), но числа
и оставшиеся факты такие:

1. **Плотность словаря — не аномалия.** Раньше здесь стояло «вдвое плотнее»:
   это была ошибка сравнения разных объёмов. При 30 000 токенов у рукописи
   6 298 типов (0,210 на токен), у Данте 6 428 (0,214), у medit 7 163 (0,239):
   рукопись не плотнее письменных корпусов, а реже некоторых. Таблица —
   `results/numbers/baseline/compare.md`, числа — `docs/INDEX.md`.
2. **Связь букв внутри слова в 2–3 раза выше.** 1,67 против 0,52–0,91 у всех
   проверенных корпусов. Слово предсказуемо изнутри, но не предсказывает
   соседнее. На настоящих слогах рукописи её воспроизводит слоговая биграмма
   (1,63, ADR-0020); перенос на прозу не подтверждён: ни сжатие (ADR-0022),
   ни чередование в контексте (ADR-0023, recall 0,48) не выводят ручные слоги,
   поэтому `внутри` — мера ручного инвентаря, а не любого текста.
3. **Связь на стыке слов есть, но у каждого раздела своя — и вместе это дешёвая
   мера.** Корпусное 0,164 против 0,024–0,106 у прозы; разложение по разделам
   при равном объёме даёт 0,150 (травник), 0,160 (фарма), 0,205 (космология),
   0,214 (звёзды), 0,262 (биология) — разброс в 1,75 раза, корпусное число —
   смесь разделов (`results/mechanisms/boundary/sections.md`). Воспроизводится
   одной таблицей «последняя буква → первая» (Δ −0,002), поэтому независимым
   доказательством не считается — ADR-0019, ADR-0026. «Слабый и плоский» —
   это про травник, а не про всю рукопись.
4. **Числового слоя нет вообще.** Ни римских, ни арабских цифр, ни мер: 0,9 промилле
   против 4,8–52,4 у настоящих рецептариев и алхимии.
5. **Подписи не упоминаются в тексте.** Слово подписи встречается в соседнем абзаце
   в 1,8% случаев; в латинском травнике Tractus de herbis имя растения повторяется
   в своём описании в 85%. Оговорка: ротационный шифр (сид меняется от слова к слову)
   снимает такое эхо по построению — 2,3% против 1,8% у рукописи, — поэтому сам по
   себе этот факт шифр не исключает.

**Рукопись — смесь режимов, а не один текст.** Абзацные строки пяти разделов дают
разные числа: доля десяти самых частых пар 41–51% (у рукописи в среднем 35,6%),
продолжения 5,7–7,5, стык 0,07–0,13. Это не разброс вокруг среднего: по продолжениям
диапазон разделов вообще не пересекается с коридором ядра (8,3–10,3), по топ-10 — почти
не пересекается (32–40%), по стыку — лишь краем. На равном объёме (окна по 800 токенов
по строкам) различия сохраняются: продолжения 5,3–6,7, топ-10 42–51%. Значит, это
разные режимы, а не эффект размера. Следствие: у каждого раздела свой инвентарь и своя
таблица переходов, и проверять раздел общим коридором нельзя — общий коридор описывает
среднее по рукописи, а не её части. Записи: `results/numbers/acceptance/section_corridor.md`,
`results/numbers/acceptance/section_corridor_volume.md`, `results/structure/sections/section_transitions.md`.

**Чего не хватает.** Все классы подстановки закрыты арифметикой: слоговой — нехваткой
односложных итальянских слов (1 003 против 429), буквенный и словесный — тем, что
подстановка сохраняет связь внутри слова, а у рукописи она 1,67 против 0,52–0,91 у
семи корпусов. Последний непроверенный слой — запись с потерями (сокращение, лигатура,
нотация); он не подтверждён и не отвергнут, потому что для проверки нужен внешний
якорь: пара «написанное слово ↔ известное название».

**Внутренние маршруты криба закрыты.** Имена Симона по фармацевтическим подписям —
0 решений (`results/mechanisms/cribs/crib_labels.md`); градусы по опубликованным спискам —
все классы отвергнуты, замкнутого списка 20–25 имён на страницу нет
(`results/mechanisms/cribs/crib_degrees.md`, `docs/research/degree_lists_survey.md`);
префиксы подписей не привязаны к знаку (0,24 внутри знака против 0,24 между,
`results/structure/zodiac/zodiac_prefix_sets.md`). Значит, внешнего ключа нет, и получить
его из статистики самой рукописи нельзя — нужен независимый источник.

**Аудит старых опытов.** Записи, которые когда-то давали совпадение по продолжениям,
пересчитаны одной линейкой: `twowheel`, `twolevel`, `hybrid`, `wordcipher`, `decay`,
`encode_summa`, `medit_full_battery`. Ни один не «заработал»: прежние 12,78 у рукописи
и 13–45 у схем были старой формулой, на текущей — 8,23 и 5,4–13,7. Совпадения
с 6–7 числами из 8 оказались артефактом формулы, а не механизма. Скрипты
восстановлены (`scripts/mechanisms/generators/`, `scripts/analysis/device/decay.py`),
сводка — `results/review.md`.

**Что проверено и отвергнуто.** Простая замена (шифр Цезаря и омофоническая):
выход не воспроизводит связь внутри слова. Сокращённое письмо и лигатуры: чтобы
поднять плотность, нужно ~100 лигатур — алфавит вчетверо больше рукописного.
Комбинаторная нотация и «кодовая книга»: различающих статистических признаков нет,
а внешнего ключа тоже нет. Мистификация: статистически неотличима от шифра.
Список названий (каталог): чистый поток существительных из латинской алхимии даёт
те же прозаические числа, что и обычный текст.

**Почему это не объяснение.** Восемь чисел можно воспроизвести машиной «список слов
+ таблица переходов», но только если её детали взяты из самой рукописи: из любого
чужого текста та же машина выдаёт обычную прозу (средняя ошибка 37–44%, до 96% по отдельным мерам). То есть у нас
есть точное **описание**, но не **объяснение**.

**Что это значит.** Рукопись ведёт себя как компактная знаковая система с урезанным
инвентарём — список из нескольких тысяч единиц, расходуемых по простому правилу.
Это одинаково совместимо с алхимическим каталогом, с шифром и с имитацией; чтобы
различить их, нужен внешний ключ — привязка подписи к изображению или к известному
названию, — а его пока нет.

**Рабочая гипотеза (не установлено).** Текст мог быть каталогом с минимальной базой:
200 самых частых слов покрывают 56% токенов — как у реального травника (52%);
новые слова добавляются до конца (1 040 новых типов в последней пятой части).
Плотность каталога совпадает с сокращённым: статья травника — 97 слов против 192
у Трактата (27% статей и 14% текста), а рецепты не перенесены в фармацевтику
(2,6 тыс. слов на 234 подписи), а отброшены — `results/structure/sections/catalog_density.md`.
Записи начинаются с отдельного регистра имён: первое слово абзаца новее и длиннее
(длина 6,07 против 4,96, гапакс 94% против 68%, на `o` 6,9% против 20,6%).
Общей словообразовательной основы у имён нет: общие начала — свойство всего словаря EVA.
Это описывает устройство текста, а не шифр; проверка — `results/structure/lexicon/vocab_position.md`,
`results/structure/titles/headwords.md`. Опровергло бы: если на отложенных страницах регистр
заголовков исчезает.

**Набивка букв в банках (наблюдение).** В фармацевтике 106 префиксов и 79
суффиксов встречаются только там; около 70% из них — общая форма плюс одна
буква (`qool` → `qol`, `foyl` → `fol`). Ядра (те же 11) не набиваются. Слой
тонкий: 81% токенов всей рукописи имеют неизуродованные P/S, в банках
побитых 21,6% против 18,8% вне банков — `results/structure/hypotheses/ps_clean.md`,
`results/structure/hypotheses/nulled_ps.md`, `results/structure/labels/jar_units.md`.



**Словарные слои (гипотеза).** Восемь разделов делят 45 типов — это 20% всех токенов
(ядро: `daiin`, `chedy`, `ol`, `chol`…); 7 197 типов (78% словаря) встречаются только
в одном разделе и дают 22% текста; остальные 58% токенов — слова из 2–7 разделов.
Слои различаются устройством строки: приватные слова длиннее (7,0 против 4,0), втрое
чаще стоят на краях строки и открывают абзацы (1,9% против 0,0%), ядро — короткий
клей середины строки. Чёткой границы между слоями нет — роль меняется плавно;
«отдельных словарей разделов» как дискретных наборов гипотеза не подтверждает.
Проверка — `results/structure/sections/section_vocab_overlap.md`, `core_vs_private.md`.
Опровергло бы: приватные слова, начинающие абзац, не отличаются от прочих
на отложенных страницах.


**Конструктор.** Простой вариант «префикс + ядро + окончание» из инвентарей
травника воспроизводит пять мер из восьми (длина 5,21, h2 2,35, продолжения 7,94,
топ-10 36,3%, внутри 1,63), а с пустым ядром, уникальными вставками и связью слов
по последнему знаку — все восемь в пределах 8% (`constructor_null.md`). Это значит,
что статистику рукописи можно **породить** из её же таблиц, не имея латинского
источника: конструктор описывает, а не объясняет. Словарная атака на таком
механизме не работает: код перестраивает словарь (68% гапакса), а криба нет —
повторы не дают периодичности (`results/structure/grammar/repeat_periodicity.md`).

**Цена каталожности.** Чтобы конструктор попал в словарь травника, ему нужно
вдвое больше одноразовых вставок, чем латыни: 0,10 против 0,04–0,08 по типам,
и 0,20 против 0,00–0,10 по гапаксу. Только у рукописи эти два числа расходятся
(0,10 и 0,20): на каждый тип приходится непропорционально много слов, встречающихся
один раз. Стоит это дорого — внутри падает с 1,65 до 1,34 при 0,20
(`results/mechanisms/generators/constructors/constructor_rate.md`).

**Предел без ключа.** Если рукопись — Decknamen (условные имена вместо названий),
связь «слово ↔ значение» произвольна и статистикой не восстанавливается. Наши данные
это допускают: подписи не повторяются в тексте (совпадений меток с зачинами ~10%,
`results/structure/lexicon/internal_pairs.md`), имена переиспользуются между разделами, и ни
одной пары с известным значением нет. Отличить Decknamen от шифра без внешнего ключа
статистика не может; вывод «описание, а не объяснение» верен в обоих случаях.

---

## English

**Question.** The Voynich Manuscript (Beinecke MS 408, 227 pages, 15th c.) — a real
text in an unknown language, a cipher, or an imitation? All three readings were tested
against the manuscript's own statistics and against seven real comparison corpora
(Venetian recipe books and herbals, Pliny and Caesar, medieval Latin charters, Latin
alchemy 1515–1648, an Occitan divination book).

**Method.** Eight numbers computed identically for any text: vocabulary size, share of
hapax legomena, word length, second-order entropy, number of possible continuations,
share of the ten commonest letter pairs, letter coupling inside words, and coupling
across word boundaries.

**Vocabulary density is not anomalous.** At equal 30,000-token samples the manuscript
yields 6,298 types, in line with the comparison corpora; an earlier claim that the
vocabulary was "twice as dense" compared samples of different size.

**Four facts that survive.** (1) Coupling inside words is 2–3× higher (1.67 vs
0.52–0.91), while words do not predict their neighbours. (2) Boundary coupling exists
but is weak and flat (0.164 vs 0.024–0.106). (3) There is no numeral layer at all —
0.9 per mille against 4.8–52.4 in real recipe books and alchemy. (4) Labels are never
echoed in the running text (1.8%), whereas a Latin herbal repeats a plant's name in its
own entry 85% of the time.

**Rejected.** Simple substitution and homophonic ciphers do not reproduce the
intra-word coupling; abbreviation and ligatures need ~100 signs, four times the
manuscript's alphabet; combinatorial notation and codebook cannot be separated
statistically, and no external key exists; a hoax is statistically indistinguishable
from a cipher; a pure noun catalogue behaves like ordinary prose.

**The manuscript is a mixture of regimes, not one text.** Paragraph lines of its five
sections give different numbers: top-10 letter pairs 41–51% (35.6% on average),
continuations 5.7–7.5, boundary coupling 0.07–0.13. This is not spread around the mean:
on continuations the section range does not overlap the core corridor (8.3–10.3) at all,
on top-10 it barely does (32–40%), and on boundary only at its edge. Equal-volume windows
(800 tokens, cut along lines) keep the differences, so they are regimes, not a size
effect. Consequently each section has its own inventory and transition table, and a
section cannot be accepted by the common corridor: that corridor describes the manuscript
on average, not its parts. Records: `results/numbers/acceptance/section_corridor.md`,
`results/numbers/acceptance/section_corridor_volume.md`, `results/structure/sections/section_transitions.md`.

**Why this is not an explanation.** The eight numbers can be reproduced by a "word list
+ transition table" device, but only when its parts are taken from the manuscript
itself; fed any real text, the same device produces ordinary prose (mean error 37–44%, up to 96% on single measures).
We have a precise description, not an explanation.

**What it means.** The manuscript behaves like a compact sign system with a reduced
inventory — a list of a few thousand units consumed by a simple rule. That is equally
compatible with an alchemical catalogue, a cipher, and an imitation; telling them apart
requires an external key (label-to-image or label-to-name).

**Internal crib routes are closed.** Simon's names against the pharmaceutical labels —
0 solutions (`results/mechanisms/cribs/crib_labels.md`); degrees against published lists — every
class rejected, and no closed list of 20–25 names per page exists
(`results/mechanisms/cribs/crib_degrees.md`, `docs/research/degree_lists_survey.md`); label
prefixes are not tied to the sign (0.24 within a sign vs 0.24 between,
`results/structure/zodiac/zodiac_prefix_sets.md`). So there is no external key, and statistics
of the manuscript itself cannot supply one.

**Audit of old experiments.** Records that once matched on continuations were recomputed
on one ruler: `twowheel`, `twolevel`, `hybrid`, `wordcipher`, `decay`, `encode_summa`,
`medit_full_battery`. None of them "started working": the old 12.78 for the manuscript and
13–45 for the schemes came from the old formula, the current values are 8.23 and 5.4–13.7.
Matches on 6–7 of 8 numbers were an artifact of the formula, not of a mechanism. The
scripts are restored (`scripts/mechanisms/generators/`, `scripts/analysis/device/decay.py`);
the summary is `results/review.md`.

**Working hypothesis (not established).** The text may be a catalogue with a minimal
base: the 200 most frequent words cover 56% of tokens, as in a real herbal (52%), and
new words keep appearing to the end (1,040 new types in the last fifth). The catalogue
density matches an abridged copy: a herbal entry is 97 words against 192 in the
Tractatus (27% of articles, 14% of the text), and the recipes were dropped rather
than moved to the pharmaceutical section (2.6k words over 234 labels) —
`results/structure/sections/catalog_density.md`. Entries open
with a separate name register: the first word of a paragraph is newer and longer
(length 6.07 vs 4.96, hapax 94% vs 68%, initial `o` 6.9% vs 20.6%). The names share no
word-forming root: shared onsets are a property of the whole EVA lexicon. This describes
how the text is organised, not how it was encoded; see `results/structure/lexicon/vocab_position.md`
and `results/structure/titles/headwords.md`. It would be refuted if the head-word register
disappears on held-out pages.

**Vocabulary layers (hypothesis).** The eight sections share 45 types — 20% of all
tokens (the core: `daiin`, `chedy`, `ol`, `chol`…); 7,197 types (78% of the vocabulary)
occur in one section only and give 22% of the text; the remaining 58% of tokens are
words from 2–7 sections. The layers differ in line structure: private words are longer
(7.0 vs 4.0), three times as often at line edges, and they open paragraphs (1.9% vs
0.0%); the core is the short glue of the line middle. There is no sharp boundary — the
role changes gradually; separate section dictionaries as discrete sets are not
supported. See `results/structure/sections/section_vocab_overlap.md` and `core_vs_private.md`.
It would be refuted if paragraph-initial private words stop differing from the rest
on held-out pages.

**A constructor.** The simple "prefix + core + ending" version from the herbal
inventories reproduces five of eight numbers (length 5.21, h2 2.35, continuations
7.94, top-10 36.3%, within 1.63); with an empty core, unique insertions and
word-to-word coupling by the last glyph it reproduces all eight within 8%
(`constructor_null.md`). So the manuscript's statistics can be **generated**
from its own tables without a Latin source: the constructor describes, it does
not explain. A dictionary attack on such a mechanism does not work: the code
rebuilds the vocabulary (68% hapax) and there is no crib — repeats give no
periodicity (`results/structure/grammar/repeat_periodicity.md`).

**The price of being a catalogue.** For the constructor to hit the herbal
vocabulary it needs twice as many one-off insertions as Latin: 0.10 vs 0.04–0.08
for types and 0.20 vs 0.00–0.10 for hapax. Only in the manuscript do the two
diverge (0.10 and 0.20): each type comes with disproportionately many
once-only words. The cost is visible: within drops from 1.65 to 1.34 at 0.20
(`results/mechanisms/generators/constructors/constructor_rate.md`).

**Letter padding in the jars (observation).** 106 prefixes and 79 suffixes occur
only in the pharmaceutical section; about 70% of them are a common form plus one
letter (`qool` → `qol`, `foyl` → `fol`). The 11 vowel cores are never padded.
The layer is thin: 81% of all tokens have unaltered P/S; in the jars padded
forms are 21.6% against 18.8% elsewhere — `results/structure/hypotheses/ps_clean.md`.

**The limit without a key.** If the manuscript is Decknamen (cover names instead of
plant names), the word–meaning link is arbitrary and cannot be recovered statistically.
Our data are consistent with this: labels do not recur in the text (label–headword
overlap about 10%, `results/structure/lexicon/internal_pairs.md`), names are reused across
sections, and there is no pair with a known meaning. Statistics cannot distinguish
Decknamen from a cipher without an external key; the conclusion "a description, not an
explanation" holds in both cases.


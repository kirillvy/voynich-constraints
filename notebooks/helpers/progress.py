"""Прогресс и покрытие слогами: сколько разобрано, сколько осталось.

Важно разделять три вещи, которые раньше сливались в «словарь»:

- **разбор** — у типа заполнена хотя бы одна из частей;
- **значение** — заполнено `meaning` (только это считают ворота);
- **полное разложение** — слово целиком собирается из уже размеченных слогов.

Ворота этапа смотрят на значение и подтверждение (ADR-0010), а не на разбор.
"""
from __future__ import annotations

from notebooks.helpers.config import GATE, VOCAB_PATH
from notebooks.helpers.styles import STYLE
from notebooks.helpers.config import DEFERRED_PATH
from notebooks.helpers.records import type_meta, words
from notebooks.helpers.storage import deferred_words, vocabulary
from notebooks.helpers.syllables import decompose, learned_units


def unresolved(line_type="paragraph", limit=None, include_deferred=False,
               voc=None, path=VOCAB_PATH, deferred_path=DEFERRED_PATH):
    """Типы, которые ещё не собираются из размеченных слогов.

    Это не то же самое, что `records.unsplit`: слово может быть без
    собственного разбора, но уже раскладываться на известные слоги. Здесь —
    только те, для которых разложения нет; порядок — по частоте.
    """
    voc = voc if voc is not None else vocabulary(path)
    units = learned_units(voc)
    cnt = words(line_type=line_type)
    deferred = deferred_words(deferred_path)
    out = [(w, n) for w, n in cnt.items()
           if (include_deferred or w not in deferred)
           and (not units or decompose(w, units) is None)]
    out.sort(key=lambda x: (-x[1], x[0]))
    return out[:limit] if limit else out


def next_unresolved(word=None, line_type="paragraph", include_deferred=False,
                    path=VOCAB_PATH, deferred_path=DEFERRED_PATH):
    """Следующий неразложенный тип после `word` — для кнопки карточки."""
    rows = unresolved(line_type=line_type, include_deferred=include_deferred,
                      path=path, deferred_path=deferred_path)
    if not rows:
        return None
    order = [w for w, _ in rows]
    if word in order:
        return order[(order.index(word) + 1) % len(order)]
    return order[0]


def decomposition_stats(voc=None, line_type="paragraph"):
    """Сколько типов/токенов целиком собирается из размеченных слогов."""
    voc = voc if voc is not None else vocabulary()
    cnt = words(line_type=line_type)
    units = learned_units(voc)
    full_types, full_tokens = 0, 0
    missing = []
    for w, n in cnt.items():
        seg = decompose(w, units) if units else None
        if seg is not None:
            full_types += 1
            full_tokens += n
        else:
            missing.append((w, n))
    total_types = len(cnt)
    total_tokens = sum(cnt.values())
    missing.sort(key=lambda x: -x[1])
    missing = missing[:12]
    return {
        "types_full": full_types,
        "types_total": total_types,
        "type_share": full_types / total_types if total_types else 0.0,
        "tokens_full": full_tokens,
        "tokens_total": total_tokens,
        "token_share": full_tokens / total_tokens if total_tokens else 0.0,
        "units": len(units),
        "missing": missing,
    }


def progress(voc=None, line_type="paragraph", sec_per_word=120,
             path=VOCAB_PATH, target_types=None):
    """Сводка: разбор, значение, полное разложение, отложенные, время."""
    voc = voc if voc is not None else vocabulary(path)
    cnt = words(line_type=line_type)
    total_types = len(cnt)
    total_tokens = sum(cnt.values())

    split = {t for t, e in voc.items()
             if t in cnt and (e.get("prefix") or e.get("core") or e.get("ending"))}
    done = {t for t, e in voc.items()
            if t in cnt and (e.get("meaning") or "").strip()}
    confirmed = {t for t in done
                 if (voc[t].get("confidence") or "") == "confirmed"}
    deferred = deferred_words()
    dep = {t for t in deferred if t in cnt}

    tokens_split = sum(cnt[t] for t in split)
    tokens_done = sum(cnt[t] for t in done)
    tokens_conf = sum(cnt[t] for t in confirmed)

    decomp = decomposition_stats(voc, line_type=line_type)
    target = GATE["confirmed_types"] if target_types is None else target_types
    remaining_split = total_types - len(split)
    remaining_conf = max(0, target - len(confirmed))
    sec = max(1, int(sec_per_word))
    return {
        "voc_size": len(voc),
        "types_total": total_types,
        "tokens_total": total_tokens,
        "types_split": len(split),
        "split_share": len(split) / total_types if total_types else 0.0,
        "tokens_split": tokens_split,
        "types_done": len(done),
        "done_share": len(done) / total_types if total_types else 0.0,
        "tokens_done": tokens_done,
        "types_confirmed": len(confirmed),
        "confirmed_share": len(confirmed) / total_types if total_types else 0.0,
        "tokens_confirmed": tokens_conf,
        "target_types": target,
        "remaining_split": remaining_split,
        "remaining_confirmed": remaining_conf,
        "hours_split": remaining_split * sec / 3600,
        "hours_confirmed": remaining_conf * sec / 3600,
        "sec_per_word": sec,
        "deferred": len(dep),
        "decomposition": decomp,
    }


def _bar(label, done, total, colour="#1d5c2e"):
    pct = (100.0 * done / total) if total else 0.0
    return (
        f'<div class="v-bar"><span class="v-bar-label">{label}</span>'
        f'<span class="v-bar-track"><span class="v-bar-fill" '
        f'style="width:{pct:.1f}%;background:{colour}"></span></span>'
        f'<span class="v-bar-num">{done} / {total} ({pct:.1f}%)</span></div>'
    )


def progress_html(pr=None):
    """Таблица прогресса для ноутбука."""
    pr = pr or progress()
    d = pr["decomposition"]
    parts = [
        STYLE,
        '<div class="v-card"><h4>Прогресс</h4>',
        _bar("разбор", pr["types_split"], pr["types_total"], "#8a4b00"),
        _bar("значение", pr["types_done"], pr["types_total"], "#2b4b8a"),
        _bar("полное разложение", d["types_full"], pr["types_total"], "#1d5c2e"),
        _bar("подтверждено (цель)", pr["types_confirmed"], pr["target_types"], "#a33"),
        '<p>Осталось разложить: <b>{}</b> типов; при {} с на слово это ≈ '
        '<b>{:.1f} ч</b>.</p>'.format(
            pr["remaining_split"], pr["sec_per_word"], pr["hours_split"]),
        '<p>До ворот ({} подтверждённых): осталось <b>{}</b>; ≈ <b>{:.1f} ч</b>. '
        'Отложено: <b>{}</b>.</p>'.format(
            pr["target_types"], pr["remaining_confirmed"],
            pr["hours_confirmed"], pr["deferred"]),
        '<p>Полностью разлагаются: <b>{}</b> из {} типов ({:.1f}%), '
        '<b>{}</b> из {} токенов ({:.1f}%); слогов в инвентаре: <b>{}</b>; '
        'статей в словаре: <b>{}</b>.</p>'.format(
            d["types_full"], d["types_total"], 100 * d["type_share"],
            d["tokens_full"], d["tokens_total"], 100 * d["token_share"],
            d["units"], pr["voc_size"]),
        '<p class="dim">Не разлагаются (частые): ' + ", ".join(
            f"<code>{w}</code> {n}" for w, n in d["missing"][:10]) + "</p>",
        '</div>',
    ]
    return "".join(parts)

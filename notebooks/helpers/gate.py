"""Ворота этапа 1: коридор ядра и покрытие словаря (ADR-0010)."""
from __future__ import annotations

import html

from notebooks.helpers.config import GATE, SECTION_ORDER, VOCAB_PATH
from notebooks.helpers.records import section_title, words
from notebooks.helpers.storage import vocabulary
from notebooks.helpers.styles import STYLE
from scripts.lib.core import target
from scripts.lib.out import corpus


def coverage(voc=None, path=VOCAB_PATH):
    """Покрытие словаря: типы и токены, назначенные и подтверждённые."""
    voc = voc if voc is not None else vocabulary(path)
    cnt = words()
    total_tokens = sum(cnt.values())
    total_types = len(cnt)
    assigned = {t for t, e in voc.items() if (e.get("meaning") or "").strip()}
    confirmed = {t for t in assigned
                 if (voc[t].get("confidence") or "") == "confirmed"}
    covered = sum(cnt[t] for t in assigned if t in cnt)
    covered_conf = sum(cnt[t] for t in confirmed if t in cnt)
    by_sec = []
    for sec in SECTION_ORDER:
        c = words(sec)
        tot = sum(c.values())
        cov = sum(c[t] for t in assigned if t in c)
        by_sec.append({"section": sec, "раздел": section_title(sec),
                       "токенов": tot, "покрыто": cov,
                       "покрытие, %": round(100 * cov / tot, 1) if tot else 0.0})
    return {
        "types_total": total_types,
        "types_assigned": len(assigned),
        "types_confirmed": len(confirmed),
        "tokens_total": total_tokens,
        "tokens_covered": covered,
        "tokens_confirmed": covered_conf,
        "type_share": len(assigned) / total_types if total_types else 0.0,
        "token_share": covered / total_tokens if total_tokens else 0.0,
        "confirmed_token_share": covered_conf / total_tokens if total_tokens else 0.0,
        "by_section": by_sec,
        "unassigned_tokens": total_tokens - covered,
    }


def gate(voc=None, path=VOCAB_PATH):
    """Финальный прогон: коридор ядра + покрытие словаря."""
    voc = voc if voc is not None else vocabulary(path)
    core = target.check(corpus.manuscript())  # 7 мер, глифы, CORE_BAND
    cov = coverage(voc)
    checks = [
        {"что": "все семь мер рукописи в CORE_BAND",
         "факт": "да" if core["ok"] else "нет: " + ", ".join(core["failed"]),
         "надо": "все семь", "ок": core["ok"]},
        {"что": "внешне подтверждённых типов (ADR-0010)",
         "факт": str(cov["types_confirmed"]),
         "надо": f"≥ {GATE['confirmed_types']}",
         "ок": cov["types_confirmed"] >= GATE["confirmed_types"]},
        {"что": "подтверждённые типы покрывают токены (ADR-0010)",
         "факт": f"{100 * cov['confirmed_token_share']:.1f}%",
         "надо": f"≥ {100 * GATE['confirmed_token_share']:.0f}%",
         "ок": cov["confirmed_token_share"] >= GATE["confirmed_token_share"]},
    ]
    return {"ok": all(c["ок"] for c in checks), "checks": checks,
            "core": core, "coverage": cov}


def gate_html(result=None):
    """Таблица ворот: что проверено, что вышло, порог, вердикт."""
    r = result or gate()
    cov = r["coverage"]
    colour = "#1d5c2e" if r["ok"] else "#a33"
    parts = [STYLE, '<div class="v-card">',
             (f'<h3 style="color:{colour}">Ворота словаря: '
             f'{"ПРОЙДЕНЫ" if r["ok"] else "НЕ ПРОЙДЕНЫ"}</h3>'),
             "<table><tr><th>проверка</th><th>факт</th><th>порог</th><th></th></tr>"]
    for c in r["checks"]:
        parts.append(f'<tr><td>{html.escape(c["что"])}</td>'
                     f'<td>{html.escape(c["факт"])}</td>'
                     f'<td>{html.escape(c["надо"])}</td>'
                     f'<td>{"ок" if c["ок"] else "НЕТ"}</td></tr>')
    parts.append("</table>")
    parts.append(
        f'<p>Назначено: <b>{cov["types_assigned"]}</b> из {cov["types_total"]} типов '
        f'({100 * cov["type_share"]:.1f}%), покрывают <b>{cov["tokens_covered"]}</b> '
        f'из {cov["tokens_total"]} токенов ({100 * cov["token_share"]:.1f}%). '
        f'Не назначено токенов: {cov["unassigned_tokens"]}.</p>')
    parts.append("<p>Коридор ядра на рукописи (не меняется от правок словаря):</p><table>"
                 "<tr><th>мера</th><th>значение</th><th>коридор</th><th></th></tr>")
    for row in r["core"]["rows"]:
        parts.append(f'<tr><td>{row["key"]}</td><td>{row["value"]:.3f}</td>'
                     f'<td>{row["lo"]:.2f}–{row["hi"]:.2f}</td>'
                     f'<td>{"ок" if row["ok"] else "НЕТ"}</td></tr>')
    parts.append("</table>")
    parts.append("<p>Покрытие по разделам:</p><table>"
                 "<tr><th>раздел</th><th>токенов</th><th>покрыто</th><th>%</th></tr>")
    for row in cov["by_section"]:
        parts.append(f'<tr><td>{html.escape(row["раздел"])}</td><td>{row["токенов"]}</td>'
                     f'<td>{row["покрыто"]}</td><td>{row["покрытие, %"]:.1f}</td></tr>')
    parts.append("</table></div>")
    return "".join(parts)

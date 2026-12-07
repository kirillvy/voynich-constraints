"""Единый CSS для HTML-блоков ноутбука."""

STYLE = """
<style>
.v-card{font:14px/1.45 Georgia,serif;max-width:980px}
.v-card table{border-collapse:collapse;margin:6px 0}
.v-card td,.v-card th{border-bottom:1px solid #ddd;padding:2px 8px;text-align:left}
.v-card .pre{color:#8a4b00}.v-card .core{color:#1d5c2e}.v-card .suf{color:#2b4b8a}
.v-card .unknown{color:#a33}
.v-card .dim{color:#777}
.v-card .ok{color:#1d5c2e}
.v-card .bad{color:#a33;font-weight:bold}
.v-card .warn{color:#8a4b00}
.v-card.v-split p{margin:4px 0}
.v-card code{background:#f4efe2;padding:0 3px}
.v-bar{display:flex;align-items:center;gap:8px;margin:3px 0}
.v-bar-label{width:170px}
.v-bar-track{flex:1;height:10px;background:#e8e0cf;border-radius:5px;overflow:hidden}
.v-bar-fill{display:block;height:100%}
.v-bar-num{width:170px;text-align:right;font-variant-numeric:tabular-nums}
.v-crops{display:flex;flex-wrap:wrap;gap:10px;align-items:flex-start;max-width:580px}
.v-crop{position:relative;overflow:hidden;border:1px solid #d8cfb8;background:#f7f2e6}
.v-crop img{position:absolute;max-width:none}
.v-crop-card{margin:0;flex:0 0 auto}
.v-crop-card figcaption{font:12px/1.3 ui-monospace,monospace;color:#555;max-width:560px}
.v-eva-inline{font:26px/1.2 'Voynich EVA','VoynichEVA','Voynich Unicode',serif;color:#3b2f13}
.v-eva-word{display:block;font:24px/1.2 'Voynich EVA','VoynichEVA','Voynich Unicode',serif;color:#3b2f13}
</style>
"""

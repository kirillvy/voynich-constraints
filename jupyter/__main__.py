"""`./run -m jupyter <команда>` — как `jupyter`, но из репозитория (ADR-0013).

Пакет `jupyter` здесь локальный: он перекрывает модуль `jupyter.py` из
site-packages только когда корень репозитория есть в `sys.path` (запуск `./run`
из корня). Делегируем всю диспетчеризацию `jupyter_core`, поэтому работают
`lab`, `nbconvert`, `--version` и остальные команды.
"""

from jupyter_core.command import main

raise SystemExit(main())

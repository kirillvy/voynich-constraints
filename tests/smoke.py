"""Смоук: все запускаемые скрипты — параллельно, с таймаутом и списком падений.

    ./run tests/smoke.py                 # быстрый набор (долгие пропускаются)
    ./run tests/smoke.py --all           # включая долгие
    ./run tests/smoke.py --jobs 8
    ./run tests/smoke.py --only device   # только модули, где в пути есть «device»
"""
import argparse
import concurrent.futures as cf
import os
import subprocess
import sys
import time

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _REPO not in sys.path:
    sys.path.insert(0, _REPO)

SLOW = {
    # долгие прогоны: десятки минут или требуют внешних файлов
    "scripts.experiments.schemes.anneal",
    "scripts.analysis.device.tune_draft",
    "scripts.analysis.device.blind_device",
    "scripts.analysis.blind.blind_morpheme",
    "scripts.experiments.attacks.attack",
    "scripts.experiments.attacks.attack_real",
    "scripts.experiments.cracking.crack_self",
    "scripts.experiments.cracking.crack_self2",
    "scripts.mechanisms.generators.twolevel",
    "scripts.mechanisms.generators.trie_gen",
    "scripts.mechanisms.generators.twocomp",
    "scripts.experiments.probes.nn_probe",
    "scripts.experiments.probes.lm_probe",
    "scripts.corpora.fetch_all",
    "scripts.corpora.build_emlap",
}


def discover():
    root = os.path.join(_REPO, "scripts")
    out = []
    for base, _, files in os.walk(root):
        for f in files:
            if not f.endswith(".py") or f == "__init__.py":
                continue
            rel = os.path.relpath(os.path.join(base, f), root)[:-3].replace(os.sep, ".")
            if "__main__" in open(os.path.join(base, f), encoding="utf-8").read():
                out.append("scripts." + rel)
    return sorted(out)


def run(mod, timeout):
    t0 = time.time()
    try:
        p = subprocess.run([sys.executable, "-m", mod], capture_output=True,
                           text=True, timeout=timeout,
                           cwd=_REPO)
    except subprocess.TimeoutExpired:
        return mod, "таймаут %ds" % timeout, time.time() - t0
    if p.returncode == 0:
        return mod, None, time.time() - t0
    out = (p.stdout or "") + (p.stderr or "")
    if p.returncode == 2 and ("использование" in out or "usage" in out.lower()):
        return mod, None, time.time() - t0  # CLI без аргументов — не падение
    tail = (p.stderr or p.stdout).strip().splitlines()[-3:]
    return mod, " | ".join(tail), time.time() - t0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=min(8, os.cpu_count() or 4))
    ap.add_argument("--timeout", type=int, default=180)
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--only", default="")
    a = ap.parse_args()

    mods = [m for m in discover() if a.only in m]
    if not a.all:
        mods = [m for m in mods if m not in SLOW]
    print("смоук: %d модулей, %d процессов" % (len(mods), a.jobs))
    t0 = time.time()
    bad = []
    with cf.ThreadPoolExecutor(max_workers=a.jobs) as ex:
        futs = {ex.submit(run, m, a.timeout): m for m in mods}
        done = 0
        for f in cf.as_completed(futs):
            mod, err, dt = f.result()
            done += 1
            if err:
                bad.append((mod, err))
                print("  FAIL %-55s %5.1fs  %s" % (mod.replace("scripts.", ""), dt, err))
            elif done % 10 == 0:
                print("  ... %d/%d" % (done, len(mods)))
    print("\nитог: %d ок, %d провалов, %.1f c" % (len(mods) - len(bad), len(bad), time.time() - t0))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

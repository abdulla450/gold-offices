# -*- coding: utf-8 -*-
"""زر «غيّر البوست» باللوحة: يختار نسخة ثانية ويسويها بدون نشر. تنتشر بموعدها."""
import os, sys, subprocess, pathlib
from common import log
HERE = pathlib.Path(__file__).resolve().parent
mode, pick = (sys.argv[1].split(":") + ["auto"])[:2]
run = lambda *a: subprocess.run([sys.executable, *a], cwd=HERE, capture_output=True, text=True, encoding="utf-8", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
for step in (("office5.py", "change", mode, pick), ("office1.py",), ("office2.py", mode)):
    r = run(*step)
    if r.returncode:
        log("اللوحة", f"ما كدرت أغير بوست {mode}: {(r.stderr or r.stdout).strip()[-300:]}"); sys.exit(1)

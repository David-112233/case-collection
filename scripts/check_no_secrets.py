"""Pre-commit guard: refuse to commit anything that looks like a credential. Prints file names only, never values.

Used by .githooks/pre-commit. Allowed: *.env.example templates, files under tests/, and obviously synthetic test values.
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Exactly these four files may carry real keys (user decision 2026-12-08: private repo, keys rotated weekly).
ALLOWED_KEY_FILES = {"scripts/.env", "scripts/.env.qwen", "scripts/.env.deepseek_v4_pro_0813", "scripts/.env.kimi_k3"}
SYNTHETIC = re.compile(r"^(synthetic|SYNTHETIC|fixture|test|placeholder|<)", re.I)
KEY_ASSIGN = re.compile(r"LLM_API_KEY\s*=\s*['\"]?([^\s'\"]+)")
PATTERNS = [re.compile(p) for p in (r"sk-[A-Za-z0-9]{20,}", r"ghp_[A-Za-z0-9]{30,}", r"AKIA[0-9A-Z]{16}", r"-----BEGIN (RSA |OPENSSH |EC )?PRIVATE KEY-----")]


def staged_files() -> list[str]:
    out = subprocess.run(["git", "diff", "--cached", "--name-only", "--diff-filter=ACM"], cwd=ROOT, capture_output=True, text=True).stdout
    return [line for line in out.splitlines() if line]


def main() -> int:
    bad = []
    for rel in staged_files():
        if rel in ALLOWED_KEY_FILES:
            continue
        p = Path(rel)
        name = p.name
        if re.search(r"(^|/)\.env($|\.)", rel) and not name.endswith(".example"):
            bad.append((rel, "credential file name (.env*) must never be committed"))
            continue
        if name.endswith(".example") or "tests" in p.parts or p.suffix in {".png", ".jpg", ".pdf", ".zip"}:
            continue
        text = subprocess.run(["git", "show", f":{rel}"], cwd=ROOT, capture_output=True).stdout.decode("utf-8", "ignore")
        for m in KEY_ASSIGN.finditer(text):
            if not SYNTHETIC.match(m.group(1)):
                bad.append((rel, "non-empty LLM_API_KEY value"))
                break
        else:
            if any(pat.search(text) for pat in PATTERNS) and "base64," not in text[:200000]:
                bad.append((rel, "credential-like string"))
    for rel, why in bad:
        print(f"BLOCKED {rel}: {why}")
    if bad:
        print("Commit refused. Remove the secret, rotate it if it was ever pushed, and tell the user.")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())

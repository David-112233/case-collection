"""Offline preflight for the local API config files. Never prints values, never touches the network.

    python scripts/check_api_config.py [judge qwen deepseek kimi_k3]

Checks, per profile: the local file exists; LLM_BASE_URL / LLM_API_KEY / LLM_MODEL_NAME are present and non-empty;
the base URL is https; the model name equals the one the round expects; the file is tracked or ignored by Git, and no other .env* file is tracked.
Exit code 0 only when every requested profile is OK. Run it before any paid call; a failing check means: do not call.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROFILES = {
    "judge": (".env", "qwen3.8-max"),
    "qwen": (".env.qwen", "qwen3.8-max"),
    "deepseek": (".env.deepseek_v4_pro_0813", "deepseek-v4-pro-0813"),
    "kimi_k3": (".env.kimi_k3", "kimi-k3"),
}
FIELDS = ("LLM_BASE_URL", "LLM_API_KEY", "LLM_MODEL_NAME")


def git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)


def check(name: str) -> list[str]:
    filename, model = PROFILES[name]
    path = ROOT / "scripts" / filename
    rel = f"scripts/{filename}"
    if not path.is_file():
        return [f"missing file {rel} (copy scripts/config_templates/*.env.example and fill it in)"]
    values = {}
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        key, sep, value = line.partition("=")
        if sep and key.strip() in FIELDS:
            values[key.strip()] = value.strip().strip("'\"")
    problems = [f"field {f} missing or empty" for f in FIELDS if not values.get(f)]
    if values.get("LLM_BASE_URL") and not values["LLM_BASE_URL"].startswith("https://"):
        problems.append("LLM_BASE_URL must start with https://")
    if values.get("LLM_MODEL_NAME") and values["LLM_MODEL_NAME"] != model:
        problems.append(f"LLM_MODEL_NAME must be {model}")
    # Since 2026-12-08 these four files are deliberately tracked in the PRIVATE repo (keys rotated weekly by the user).
    # They must be tracked, and no other .env* file may be tracked.
    if git("ls-files", "--error-unmatch", rel).returncode != 0 and git("check-ignore", "-q", rel).returncode != 0:
        problems.append(f"{rel} is neither tracked nor ignored - fix .gitignore")
    extra = [f for f in git("ls-files").stdout.splitlines() if Path(f).name.startswith(".env") and not f.endswith(".example") and f not in {"scripts/" + v[0] for v in PROFILES.values()}]
    if extra:
        problems.append(f"unexpected tracked credential file(s): {extra} - tell the user")
    return problems


def main() -> int:
    wanted = sys.argv[1:] or list(PROFILES)
    unknown = [w for w in wanted if w not in PROFILES]
    if unknown:
        print("unknown profile:", unknown, "choose from", list(PROFILES))
        return 2
    failed = 0
    for name in wanted:
        problems = check(name)
        print(f"{name:9s} {'OK' if not problems else 'FAIL'}")
        for p in problems:
            print("   -", p)
        failed += bool(problems)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())

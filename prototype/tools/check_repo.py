"""Checks the rules of CONTRIBUTING.md that a machine can check.

Run: python3 prototype/tools/check_repo.py
It looks at what is in git or about to enter it, says every problem and ends with 1 if there is any.
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ZONE_LIMIT, FILE_LIMIT = 16_000_000, 20_000_000
#: What never goes in, and why.
NEVER = [
    (r"\.blend\d*$", "los .blend se crean con los scripts de art/src"),
    (r"^(archivo|design/referencias|art/previews)/", "esa carpeta no es pública"),
    (r"(^|/)\.env(?!\.example$)", "puede tener claves"),
]
#: Folders of somebody's computer, in texts and inside pictures and models.
PERSONAL = re.compile(rb"/(?:Users|home)/[A-Za-z][\w.-]+|[A-Z]:\\Users\\\w+")
LINK = re.compile(r"\]\((?!https?:|#|mailto:)([^)#\s]+)")


def files():
    """Every file in git, and the new ones that git does not ignore."""
    listed = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], cwd=ROOT, capture_output=True, check=True).stdout
    return sorted({name for name in listed.decode().split("\0") if name and (ROOT / name).is_file()})


def problems(names):
    credits = (ROOT / "CREDITS.md").read_text(encoding="utf-8")
    for name in names:
        path = ROOT / name
        data = path.read_bytes()
        for pattern, reason in NEVER:
            if re.search(pattern, name):
                yield f"{name}: no puede entrar, {reason}"
        limit = ZONE_LIMIT if name.startswith("prototype/public/level/") else FILE_LIMIT
        if len(data) > limit:
            yield f"{name}: pesa {len(data) / 1e6:.1f} MB y el límite es {limit / 1e6:.0f}"
        found = PERSONAL.search(data)
        if found:
            yield f"{name}: guarda una ruta de un computador, {found[0].decode(errors='replace')}"
        if name.startswith("art/sound/originals/"):
            number = re.match(r"\d+", path.name)
            if not number or number[0] not in credits:
                yield f"{name}: falta en CREDITS.md"
        if name.endswith(".md"):
            for link in LINK.findall(data.decode("utf-8")):
                # The photos of design/06 stay in the author's computer.
                if not (path.parent / link).exists() and "referencias/" not in link:
                    yield f"{name}: el enlace {link} no abre"


if __name__ == "__main__":
    names = files()
    wrong = list(problems(names))
    print("\n".join(wrong) if wrong else f"Todo en orden: {len(names)} archivos.")
    sys.exit(bool(wrong))

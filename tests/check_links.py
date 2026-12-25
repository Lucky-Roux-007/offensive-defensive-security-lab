"""Check relative Markdown file and image targets without network access."""
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

root = Path(__file__).resolve().parents[1]
errors = []
count = 0
for page in root.rglob("*.md"):
    if any(part.startswith(".") for part in page.relative_to(root).parts):
        continue
    fenced = False
    for number, line in enumerate(page.read_text().splitlines(), 1):
        if line.lstrip().startswith("```"):
            fenced = not fenced
        if fenced:
            continue
        for target in re.findall(r"\]\(([^)\s]+)", line):
            url = urlsplit(target)
            if url.scheme or url.netloc or not url.path:
                continue
            count += 1
            path = (page.parent / unquote(url.path)).resolve()
            if not path.is_relative_to(root) or not path.exists():
                errors.append(f"{page.relative_to(root)}:{number} missing {target}")
if errors:
    raise SystemExit("\n".join(errors))
print(f"Checked {count} local Markdown references")

from .subtitleline import Subtitleline
from .ass import default_head
import re


TIME_PATTERN = re.compile(r"(\d{2}):(\d{2}):(\d{2})[,.](\d{3})\s*-->\s*(\d{2}):(\d{2}):(\d{2})[,.](\d{3})")


def _load(path: str, replace_list: list[tuple[str, str]] | None = None) -> tuple[list[str], list[Subtitleline]]:
    lines = []
    with open(path, "r", encoding="utf-8-sig") as f:
        content = f.read()

    content = content.replace("\r\n", "\n").strip()
    blocks = re.split(r"\n\s*\n", content)

    for block in blocks:
        rows = block.split("\n")
        if len(rows) < 2:
            continue

        for i, row in enumerate(rows[:2]):
            m = TIME_PATTERN.search(row)
            if m:
                g = m.groups()
                text = "\\N".join(rows[i + 1:]).strip()

                text = re.sub(r"\{.*?\}", "", text.strip())
                text = re.sub(r"[ ]*\\N[ ]*", r"\\N", text.strip())
                text = re.sub(r"[ ][ ]+", " ", text.strip())

                if replace_list:
                    for pattern, repl in replace_list:
                        text = re.sub(pattern, repl, text)

                if text.strip().replace("\\N", "") == "":
                    break
                
                lines.append(
                    Subtitleline(
                        f"{g[0]}:{g[1]}:{g[2]}.{g[3][:2]}",
                        f"{g[4]}:{g[5]}:{g[6]}.{g[7][:2]}",
                        "Default",
                        "",
                        text
                    )
                )
                break

    return default_head(), lines


def load_subs(path: str, replace_list: list[tuple[str, str]] | None = None, merge: bool = True) -> tuple[list[str], list[Subtitleline]]:
    head, rawlines = _load(path, replace_list)
        
    # MERGE
    if not merge:
        return head, rawlines
    
    lines = []       
    merged_line = Subtitleline(name="MERGED")
    for line in rawlines:
        lines.append(line)
        if re.search(r"[A-Za-z0-9,]$", line.text) is not None:
            if merged_line.start is None:
                merged_line.start = line.start
                merged_line.style = line.style
                merged_line.text  = line.text
            else:
                if line.text.startswith("-"):
                    if merged_line.end is not None:
                        lines.append(merged_line)
                    merged_line = Subtitleline(name="MERGED")
                    continue
                merged_line.end   = line.end
                merged_line.text += " " + line.text
        elif merged_line.start is not None:
            if line.text.startswith("-"):
                if merged_line.end is not None:
                    lines.append(merged_line)
                merged_line = Subtitleline(name="MERGED")
                continue
            merged_line.end   = line.end
            merged_line.text += " " + line.text
            lines.append(merged_line)
            merged_line = Subtitleline(name="MERGED")
    return head, lines
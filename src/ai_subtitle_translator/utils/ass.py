from .subtitleline import Subtitleline
import re, os


def default_head(width: int = 1920, height: int = 1080) -> list[str]:
    return [
        "[Script Info]",
        "ScriptType: v4.00+",
        "WrapStyle: 0",
        f"PlayResX: {width}",
        f"PlayResY: {height}",
        "ScaledBorderAndShadow: yes",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        "Style: Default,Verdana,56,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,4,0,2,10,10,40,1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"
    ]


def _load(path: str, replace_list: list[tuple[str, str]] | None = None) -> tuple[list[str], list[Subtitleline]]:
    head = []
    lines = []
    with open(path, "r", encoding="utf-8-sig") as f:
        for l in f:
            if not (l.startswith("Dialogue:") or l.startswith("Comment:")):
                head.append(l.strip())
                continue
            if l.startswith("Comment:"):
                continue
            tmp = l.split(",", maxsplit=9)
            if ("\\an8" in tmp[-1]) or ("\\a6" in tmp[-1]):
                tmp[3] += "Top"
            tmp[-1] = re.sub(r"\{.*?\}", "", tmp[-1].strip()).replace("\\n", "").replace("\\h", " ")
            tmp[-1] = re.sub(r"[ ]*\\N[ ]*", r"\\N", tmp[-1].strip())
            tmp[-1] = re.sub(r"[ ][ ]+", " ", tmp[-1].strip())

            if replace_list:
                for pattern, repl in replace_list:
                    tmp[-1] = re.sub(pattern, repl, tmp[-1])

            if tmp[-1].strip().replace("\\N", "") == "":
                continue
            lines.append(Subtitleline(tmp[1], tmp[2], tmp[3], tmp[4], tmp[-1]))
    return head, lines


def save(path: str, head: list[str], lines: list[Subtitleline]):
    dirname = os.path.dirname(path)
    if (not os.path.exists(dirname)) and (dirname not in ["..", ".", ""]):
        os.makedirs(dirname)
    with open(path, "w", encoding="utf-8-sig") as f:
        f.write("\n".join(head) + "\n")
        for line in lines:
            f.write(line.to_string())


def load_subs(path: str, filter_map: dict[str, list[str]] | None = None, style_map: dict[str, str] | None = None, replace_list: list[tuple[str, str]] | None = None, merge: bool = True) -> tuple[list[str], list[Subtitleline]]:
    head, rawlines = _load(path, replace_list)

    if filter_map is None:
        filter_map = {}
    if style_map is None:
        style_map = {}

    # FILTER
    filtered_lines = []
    for line in rawlines:
        if "style_blocklist" in filter_map:
            found = False
            for style in filter_map["style_blocklist"]:
                if line.style.startswith(style):
                    found = True
                    break
            if found:
                continue
        if "name_blocklist" in filter_map:
            found = False
            for name in filter_map["name_blocklist"]:
                if line.name.startswith(name):
                    found = True
                    break
            if found:
                continue
        if "style_allowlist" in filter_map:
            if len(filter_map["style_allowlist"]) > 0:
                found = False
                for style in filter_map["style_allowlist"]:
                    if line.style.startswith(style):
                        found = True
                        break
                if not found:
                    continue
        if "name_allowlist" in filter_map:
            if len(filter_map["name_allowlist"]) > 0:
                found = False
                for name in filter_map["name_allowlist"]:
                    if line.name.startswith(name):
                        found = True
                        break
                if not found:
                    continue
        if line.style in style_map:
            line.style = style_map[line.style]
        line.name = ""
        filtered_lines.append(line)

    # MERGE
    if not merge:
        return head, filtered_lines
    
    lines = []       
    merged_line = Subtitleline(name="MERGED")
    for line in filtered_lines:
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
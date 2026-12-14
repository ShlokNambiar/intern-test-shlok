"""Load the course guide and split it into citable sentence units."""
import re
from pathlib import Path

GUIDE_PATH = Path(__file__).with_name("course_guide.md")


def load_text() -> str:
    return GUIDE_PATH.read_text(encoding="utf-8")


def load_sections() -> dict[str, str]:
    """Return {'§1': 'text', ...}."""
    sections, current = {}, None
    for line in load_text().splitlines():
        m = re.match(r"##\s+(§\d+)\s+(.*)", line)
        if m:
            current = m.group(1)
            sections[current] = ""
        elif current and line.strip():
            sections[current] += line.strip() + " "
    return {k: v.strip() for k, v in sections.items()}


def sentence_units() -> list[tuple[str, str]]:
    """(section, sentence) pairs. Module list in §2 is kept as one unit per module."""
    units = []
    for sec, text in load_sections().items():
        parts = re.split(r"(?<=[.!?])\s+(?=[A-Z])", text)
        units.extend((sec, p.strip()) for p in parts if p.strip())
    return units


def load_titles() -> dict[str, str]:
    """{'§1': 'Course overview', ...}"""
    return {m.group(1): m.group(2).strip()
            for m in re.finditer(r"^##\s+(§\d+)\s+(.*)$", load_text(), re.M)}

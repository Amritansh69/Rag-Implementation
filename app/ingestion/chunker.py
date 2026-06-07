import re

# ── Internal chunking constants ─────────────────────────────────────────────
# These are intentionally NOT exposed as API/UI parameters.
# Tuned for networking documentation: 180-word windows with 35-word overlap.
_MAX_WORDS: int = 180
_OVERLAP_WORDS: int = 35


def split_markdown_sections(text: str) -> list[tuple[str, str]]:
    sections: list[tuple[str, str]] = []
    current_title = "Overview"
    current_lines: list[str] = []

    for line in text.splitlines():
        heading = re.match(r"^(#{1,6})\s+(.+)$", line)
        if heading and current_lines:
            sections.append((current_title, "\n".join(current_lines).strip()))
            current_title = heading.group(2).strip()
            current_lines = [line]
        elif heading:
            current_title = heading.group(2).strip()
            current_lines = [line]
        else:
            current_lines.append(line)

    if current_lines:
        sections.append((current_title, "\n".join(current_lines).strip()))
    return [(title, body) for title, body in sections if body]


def chunk_text(text: str) -> list[dict]:
    """Split *text* into overlapping word-window chunks, grouped by section.

    Chunking strategy is fixed internally (_MAX_WORDS / _OVERLAP_WORDS) and is
    not exposed as a parameter — callers should not tune chunk size at runtime.
    """
    chunks: list[dict] = []
    for section, body in split_markdown_sections(text):
        words = body.split()
        if not words:
            continue
        start = 0
        while start < len(words):
            end = min(start + _MAX_WORDS, len(words))
            chunk = " ".join(words[start:end])
            chunks.append({"text": chunk, "section": section})
            if end == len(words):
                break
            start = max(0, end - _OVERLAP_WORDS)
    return chunks

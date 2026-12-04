"""Text helpers shared across layers."""

_MD_CHARS = str.maketrans({"_": r"\_", "*": r"\*", "`": r"\`", "[": r"\["})


def esc(text: str | None) -> str:
    """Escape legacy-Markdown control characters in dynamic content."""
    if not text:
        return ""
    return text.translate(_MD_CHARS)

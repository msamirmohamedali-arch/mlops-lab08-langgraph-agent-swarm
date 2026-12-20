"""Example implementation returned by the Developer and approved by QA."""


def reverse_text(text: str) -> str:
    """Return text with its characters in reverse order."""
    return text[::-1]


if __name__ == "__main__":
    assert reverse_text("abc") == "cba"
    assert reverse_text("") == ""
    assert reverse_text("a b") == "b a"
    print("All reverse_text example assertions passed.")

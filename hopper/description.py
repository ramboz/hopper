"""What a pull request says: the worker's last message, so that nothing in it hides, loads, closes or orders something on GitHub."""

import re

# After each of these goes a space: GitHub, release-please or Git would take it, with what follows, for more than words.
# One pattern after the other: what one match takes, the same pattern doesn't look at again.
ACTIVE = [re.compile(pattern) for pattern in (
    r"<(?=[^\W\d_]|[/!?])|&(?=#[0-9]|#[xX][0-9a-fA-F]|[a-zA-Z][a-zA-Z0-9]*;)|!(?=\[)|\](?=[(:])|#(?=[0-9])"  # tags, entities, links, issues
    r"|(?i:GH-|/issues/|/pull/|/discussions/)(?=[0-9])|\[(?=(?i:skip ci|ci skip|no ci|skip actions|actions skip)\])|BEGIN_|END_",
    r"(?:(?<=\w)-\w+|(?<=[A-Z]) [A-Z]+)(?=:| #)",  # a trailer
    r"(?:\A|\n[ \t]*\n)[ \t]*[a-z]+(?:\([^()\n]*\))?!?(?=:)")]  # a conventional commit


def hidden(text):
    """Without a path of this computer, and nobody called."""
    url = r"""(https?://(?:(?!/(?:Users|private/(?:tmp|var))/)[^\s'"`)?#])*)"""  # it stays, up to where a path is hidden even in a URL
    before = r"(?:((?:(?<![\w./-])|(?<=\\[nt]))--?[a-zA-Z][a-zA-Z\d-]*)|(?<=\\[nt])|(?<![\w.])|(?=/(?:Users|private/(?:tmp|var))/))"
    top = r"(?:/(?:Users|home|root|srv|mnt|tmp|var|opt|private|Volumes|usr/local)|(?<!/)~(?:[a-zA-Z][\w.-]*)?)(?=/)"
    part = r"""(?:/(?:\\ |[^\s/.:,;'"`)])+ (?=[^\W_][\w.-]*/)|\\ |[^\s'"`)])"""  # a folder with a space in its name, or one more sign
    path = rf"""{before}(?:(?<=(?P<quote>['"`]))|){top}(?:(?:(?!(?P=quote)).)*(?=(?P=quote))|{part}*)"""
    return re.sub(f"{url}|{path}", lambda m: m[1] or f"{m[2] or ''}(a path)", text).replace("@", "(at)")


def readable(text):
    """Without what nobody can see, and with plain white space."""
    text = re.sub(r"\r\n?", "\n", text)
    text = "".join(c if c in "\n\t" or c.isprintable() else " " * c.isspace() for c in text)
    return re.sub(r"(?m)^[ \t]+$", "", text).strip()  # a line of white space is an empty one


def harmless(text):
    """`readable` text, as it may stand in a pull request and in a commit."""
    text = hidden(text)
    for pattern in ACTIVE:
        text = pattern.sub(r"\g<0> ", text)
    return text


def beginning(text):
    """What stands under the first heading of a slice or a decision that has something under it."""
    text = re.sub(r"\A---\n.*?\n---[ \t]*\n", "", text.replace("\r\n", "\n"), flags=re.S)
    found, under, fence = [], False, None
    for line in text.split("\n"):
        if not fence and re.match(r"#{1,6}(\s|$)", line):
            if "".join(found).strip():
                break
            found, under = [], True
            continue
        if mark := re.match(r" {0,3}(```+|~~~+)", line):
            fence = (None if mark[1].startswith(fence) else fence) if fence else mark[1]
        if under:
            found.append(line)
    return "\n".join(found).strip("\n")

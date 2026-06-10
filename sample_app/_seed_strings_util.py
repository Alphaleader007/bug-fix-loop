"""Pristine BUGGY baseline of strings_util.py.

The harness copies this over `strings_util.py` at the start of every run, so the
demo always begins from the same known-buggy state and is repeatable. Do not
"fix" this file — it is the bug the harness is meant to find.
"""


def truncate(text, max_len, ellipsis="..."):
    """Shorten `text` so it fits within `max_len` characters.

    Contract:
      * The returned string is NEVER longer than `max_len`.
      * If `text` already fits, it is returned unchanged.
      * If `text` is cut, the result ends with `ellipsis` to signal truncation.
    """
    if max_len < 0:
        raise ValueError("max_len must be >= 0")

    if len(text) <= max_len:
        return text

    # BUG: ellipsis is appended to a `max_len`-length slice, so the result is
    # `max_len + len(ellipsis)` chars long — longer than the promised limit.
    return text[:max_len] + ellipsis

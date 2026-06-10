"""String helpers used by the (imaginary) product UI.

This file is rewritten by the bugfix-loop FIX stage.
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

    return text[: max(0, max_len - len(ellipsis))] + ellipsis

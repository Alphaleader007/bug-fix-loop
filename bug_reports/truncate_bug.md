# Bug: `truncate()` returns strings longer than the requested limit

**Component:** `sample_app/strings_util.py` → `truncate`

**Severity:** Medium — breaks layout in fixed-width UI cells.

## What happens

We call `truncate(text, max_len)` to make text fit inside a fixed-width
column. The docstring promises the result is *never longer than `max_len`*,
but it comes back too long whenever the text is actually cut.

## Steps to reproduce

```python
from sample_app.strings_util import truncate

truncate("hello world", 8)
```

## Expected

A string of length **<= 8**, e.g. `"hello..."` (5 chars of text + `"..."`).

## Actual

`"hello wo..."` — that's **11 characters**, longer than the limit of 8. The
ellipsis is being added *on top of* a full-length slice instead of leaving
room for it.

## Notes

The fix must keep the existing behavior intact: short strings pass through
unchanged, and a truncated result must still end with `"..."` so users can
tell the text was cut.

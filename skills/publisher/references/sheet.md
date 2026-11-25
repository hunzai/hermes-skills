# Sheet: one markdown list → one A4 PDF

No cover, no chapter opener: a title, an optional line under it, numbered items with ruled answer lines.
`sheet.py` needs only the standard library plus `pandoc` and `tectonic`.

```markdown
# Why is the sky blue? — questions
Name: ____________   Date: ____________

1. What does **scattering** (die Streuung) mean?
<!-- lines: 2 -->

2. Explain why the sky looks blue at midday.
```

- `# Title` first; plain lines before the first item print small under it.
- Numbered items `1.` …; inline bold and italics are kept.
- `<!-- lines: N -->` after an item sets its answer lines (default 3). `--answers` draws none.
- `--one-page` exits 1 if the PDF runs onto a second page: fewer lines or fewer questions.

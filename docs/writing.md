# Writing a page

How a Markdown page of this repository links to other files and cites outside sources. The pages are read in Obsidian, except the root `README.md`, which is read on GitHub. Each paragraph or list item is one line, as [[AGENTS|the root AGENTS.md]] says under "Line breaks".

## Links

- Link to another note (a Markdown file) with a wikilink: its path from the repository root, without `.md`, and descriptive text: `[[docs/domain/domain|domain]]`. Inside a table, escape the pipe: `[[docs/domain/domain\|domain]]`. The one exception is the root `README.md`, read on GitHub, which links to notes with Markdown links: `[the framing](docs/product/framing.md)`.
- Link to a file that isn't a note (JSON, YAML, code) with a Markdown link, its path relative to the linking page: `[bundle.json](../../data/cases/ap-minimal-fy25/1/bundle.json)`. Obsidian resolves wikilinks only to file types it knows.
- Use descriptive link text. Don't paste bare URLs into prose.

## Citations and references

- Cite an outside source with an Obsidian block link, author and year in parentheses after the sentence: `([[#^cheng-2025|Cheng et al. 2025]])`; several are separated by semicolons. Block IDs are `author-year` or `org-year-topic`, in lowercase letters, numbers and hyphens; add letters to the year for one author's several sources in a year (`2025a`, `2025b`).
- Put the references under `## References` at the end of the page, sorted by author, one bullet each, with the block ID at the end: `- Author (year). [Title](url). arXiv:id. ^label`. Every source named is cited, and every reference is cited at least once.
- Don't use Markdown footnotes (`[^label]`), `<sup>`, `<a id="...">` anchors or `[n](#ref-n)` links: they don't render in Obsidian.

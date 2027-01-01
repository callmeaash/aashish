---
title: "Sample post: how a post is written"
date: 2027-01-01
summary: A sample that shows every building block a post can use. It is marked as a draft, so it shows in the preview on your computer and is never published.
tags: [sample]
draft: true
---

The first paragraph of a post is shown a little larger. Use it to say in one or two sentences what the post is about.

After that, write normally. A post is one Markdown file in the `blog` folder. **Bold text** marks what matters, and a [link](https://example.com) looks like this.

## Sections

A line that starts with `##` begins a section. Sections are listed on the right under "On this page" when a post has two or more of them.

- A list item
- Another list item

## A pipeline diagram

A block named `flow` draws boxes with arrows. Steps are split by `>`, a `*` marks the important step, and text in brackets is shown small. Lines after the first become the caption.

```flow
Source (files) > *Clean (checks) > Warehouse (tables) > Dashboard
Every step is one box.
```

## Code

Name the language after the three backticks. Anything after the language becomes the title of the block.

```python load.py
def load(rows):
    # keep only rows that passed the checks
    good = [row for row in rows if row["ok"]]
    return len(good)
```

```sql
select parcel_id, count(*) as copies
from parcels
group by parcel_id
having count(*) > 1;
```

## Tables and quotes

| Layer  | What it holds       |
|--------|---------------------|
| bronze | data as it arrived  |
| silver | cleaned, one shape  |
| gold   | ready for teams     |

> A quote or a remark that should stand out.

Pictures go in `static/img` and are added with `![what it shows](/static/img/name.png)`.

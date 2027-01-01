# aashishbogati.com.np

My blog and portfolio. Plain files, built by one Python script.

## Write a post

Add a file to `blog/`, named `2027-01-31-short-name.md`:

```
---
title: The title
date: 2027-01-31
summary: One sentence shown in the list of posts.
tags: [aws, s3]
---

The first paragraph is shown a little larger.

## A section
...
```

Keep the summary to one sentence of about 100 to 150 characters; the list cuts longer ones off. The first tag is the main topic. Add `draft: true` to keep a post out of the published site.
Inside a post:

- A pipeline diagram: a block that opens with three backticks and `flow`. Steps are split by `>`, a `*` marks the important step, text in brackets is shown small, and lines after the first become the caption. Example line: `S3 (raw/) > *EventBridge (rule) > Glue job (clean)`
- Code: three backticks and the language. Text after the language becomes the title of the block, as in `python load.py`.
- Pictures: put the file in `static/img` and write `![what it shows](/static/img/name.png)`.
- `##` starts a section. Sections are listed under "On this page".

## See it

```
.venv\Scripts\python build.py serve
```

Open http://127.0.0.1:8400. The page rebuilds when a file changes, and drafts are shown.

## Folders

| Folder | What is in it |
|---|---|
| `blog/` | The posts, one Markdown file each |
| `projects/` | One Markdown file per project page, named like its repository (`weather-streaming.md`) |
| `data/` | Name and links (`site.yaml`), the About page (`about.yaml`), projects (`projects.yaml`) |
| `templates/` | The HTML of each kind of page |
| `static/` | Styles, fonts, script, pictures (`img/`), the resume PDF |
| `build.py` | Builds everything into `_site/` |

## Set up on a new computer

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

## Publish

Cloudflare builds and publishes the site on every push to `main`.

| Setting in Cloudflare | Value |
|---|---|
| Build command | `pip install -r requirements.txt && python build.py` |
| Deploy command | `npx wrangler deploy` |

`wrangler.jsonc` tells Cloudflare to serve the `_site` folder. The Python version comes from `.python-version`.

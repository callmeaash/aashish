A learning hub for data engineers, built around practice: you run real SQL, investigate incidents, and design platforms, all in the browser.

## What is in it

- **Lessons.** 234 topics, each written at three levels: beginner, intermediate and advanced.
- **SQL practice.** Questions that run your SQL against real tables and check the answer.
- **Incidents and cases.** Broken pipelines, wrong data and alarms to investigate.
- **AWS playground.** Draw a design from AWS services and see its monthly bill and what breaks when traffic grows.

## How it is put together

```flow
Lessons and cases (files) > *Lineage app (FastAPI) > DuckDB (runs your SQL) > SQLite (your progress)
The content is plain files; the app reads them when it starts.
```

- **Content as files.** Lessons, incidents and projects are Markdown and YAML files, so adding one needs no change to the code.
- **DuckDB as the sandbox.** Every SQL answer runs in DuckDB, which is what lets practice work without a database server.
- **SQLite for accounts and progress.**

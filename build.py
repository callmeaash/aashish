"""Builds the site into _site/.

python build.py          build for publishing (drafts left out)
python build.py serve    build with drafts, open http://127.0.0.1:8400, rebuild on every change
"""
import datetime as dt
import email.utils
import html
import json
import re
import shutil
import sys
import threading
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import markdown
import yaml
from jinja2 import Environment, FileSystemLoader
from markupsafe import Markup
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import TextLexer, get_lexer_by_name
from pygments.util import ClassNotFound

ROOT = Path(__file__).parent
OUT = ROOT / "_site"
FENCE = re.compile(r"^```([\w+#-]*)[ \t]*([^\n]*)\n(.*?)^```[ \t]*$", re.S | re.M)
MENU = [("blog", "blog", "/"), ("topics", "topics", "/topics/"), ("projects", "projects", "/projects/"), ("about", "about", "/about/")]


class Problem(Exception):
    pass


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", str(text).lower()).strip("-")


def flow(body):
    """First line: steps split by '>', '*' marks the important one, '(...)' is small text. Other lines: caption."""
    lines = [line.strip() for line in body.strip().splitlines() if line.strip()]
    steps = []
    for step in lines[0].split(">"):
        step = step.strip()
        hot = step.startswith("*")
        found = re.match(r"^(.*?)\s*(?:\((.*)\))?$", step.lstrip("* "))
        small = f"<small>{html.escape(found.group(2))}</small>" if found.group(2) else ""
        steps.append(f'<div class="box{" hot" if hot else ""}">{html.escape(found.group(1))}{small}</div>')
    caption = f'<p class="cap">{html.escape(" ".join(lines[1:]))}</p>' if lines[1:] else ""
    return f'<div class="flow">{"<div class=\"arr\"></div>".join(steps)}</div>{caption}'


def code(lang, title, body):
    try:
        lexer = get_lexer_by_name(lang) if lang else TextLexer()
    except ClassNotFound:
        lexer = TextLexer()
    inner = highlight(body, lexer, HtmlFormatter(nowrap=True)).rstrip("\n")
    bar = f'<div class="bar"><span>{html.escape(title)}</span><span>{html.escape(lang)}</span></div>' if title or lang else ""
    return f'<div class="code">{bar}<pre>{inner}</pre></div>'


def render(text):
    """Markdown to HTML. Returns the HTML and the list of sections for 'On this page'."""
    blocks = []

    def keep(found):
        lang, title, body = found.groups()
        blocks.append(flow(body) if lang == "flow" else code(lang, title.strip(), body))
        return f"\n\nXBLOCK{len(blocks) - 1}X\n\n"

    md = markdown.Markdown(extensions=["tables", "toc", "attr_list", "sane_lists"])
    out = md.convert(FENCE.sub(keep, text))
    for i, block in enumerate(blocks):
        out = out.replace(f"<p>XBLOCK{i}X</p>", block)
    out = out.replace("<table>", '<div class="pane scroll"><table class="t">').replace("</table>", "</table></div>")
    sections = [(t["id"], t["name"]) for t in md.toc_tokens if t["level"] == 2]
    if len(md.toc_tokens) == 1 and md.toc_tokens[0]["level"] == 1:
        sections = [(t["id"], t["name"]) for t in md.toc_tokens[0]["children"]]
    return out, sections


def read_post(path, colours):
    raw = path.read_text(encoding="utf-8-sig")
    found = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)$", raw, re.S)
    if not found:
        raise Problem(f"{path.name}: the file must start with a block between two '---' lines (title, date, summary, tags)")
    try:
        head = yaml.safe_load(found.group(1)) or {}
    except yaml.YAMLError as error:
        raise Problem(f"{path.name}: the block at the top is not valid: {error}")
    for key in ("title", "date", "summary"):
        if not head.get(key):
            raise Problem(f"{path.name}: '{key}' is missing in the block at the top")
    if not isinstance(head["date"], dt.date):
        raise Problem(f"{path.name}: write the date as 2027-01-31")
    tags = head.get("tags") or []
    if isinstance(tags, str):
        tags = [t.strip() for t in tags.split(",")]
    body, sections = render(found.group(2))
    words = len(re.findall(r"\w+", re.sub(r"<[^>]+>", " ", body)))
    name = slug(head.get("slug") or re.sub(r"^\d{4}-\d{2}-\d{2}-", "", path.stem))
    return {
        "title": str(head["title"]), "date": head["date"], "summary": str(head["summary"]), "draft": bool(head.get("draft")),
        "tags": [{"name": str(t).lower(), "url": f"/topics/{slug(t)}/", "colour": colours.get(str(t).lower())} for t in tags],
        "slug": name, "url": f"/blog/{name}/", "body": Markup(body), "sections": sections, "minutes": max(1, round(words / 200)),
    }


def load(drafts):
    site = yaml.safe_load((ROOT / "data" / "site.yaml").read_text(encoding="utf-8"))
    colours = site.get("topics") or {}
    posts = [read_post(p, colours) for p in sorted((ROOT / "blog").glob("*.md"))]
    posts = sorted((p for p in posts if drafts or not p["draft"]), key=lambda p: (p["date"], p["slug"]), reverse=True)
    seen = set()
    for p in posts:
        if p["slug"] in seen:
            raise Problem(f"two posts have the same address: {p['slug']}")
        seen.add(p["slug"])
    for older, newer in zip(posts[1:], posts):
        older["newer"], newer["older"] = newer, older
    topics = {}
    for p in posts:
        for t in p["tags"]:
            topics.setdefault(t["name"], {**t, "posts": []})["posts"].append(p)
    topics = sorted(topics.values(), key=lambda t: (-len(t["posts"]), t["name"]))
    projects = yaml.safe_load((ROOT / "data" / "projects.yaml").read_text(encoding="utf-8"))
    for pr in projects:
        pr["repo"] = str(pr.get("code", "")).rstrip("/").split("/")[-1] or slug(pr["title"])
        readme = ROOT / "projects" / f"{pr['repo']}.md"
        pr["url"] = f"/projects/{pr['repo']}/" if readme.exists() else ""
        pr["body"], pr["sections"] = render(readme.read_text(encoding="utf-8-sig")) if readme.exists() else ("", [])
        pr["body"] = Markup(pr["body"])
        pr["posts"] = next((len(t["posts"]) for t in topics if t["name"] == str(pr.get("tag", "")).lower()), 0)
    about = yaml.safe_load((ROOT / "data" / "about.yaml").read_text(encoding="utf-8"))
    return site, posts, topics, projects, about


def months(posts):
    out = []
    for p in posts:
        label = p["date"].strftime("%B %Y")
        if not out or out[-1][0] != label:
            out.append((label, []))
        out[-1][1].append(p)
    return out


def feed(site, posts):
    items = "".join(
        f"<item><title>{html.escape(p['title'])}</title><link>{site['url']}{p['url']}</link><guid>{site['url']}{p['url']}</guid>"
        f"<pubDate>{email.utils.format_datetime(dt.datetime.combine(p['date'], dt.time(6), dt.timezone.utc))}</pubDate>"
        f"<description>{html.escape(p['summary'])}</description></item>" for p in posts[:30])
    return (f'<?xml version="1.0" encoding="utf-8"?><rss version="2.0"><channel><title>{html.escape(site["name"])}</title>'
            f'<link>{site["url"]}/</link><description>{html.escape(site["intro"])}</description>{items}</channel></rss>')


def build(drafts=False):
    site, posts, topics, projects, about = load(drafts)
    env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=True, trim_blocks=True, lstrip_blocks=True)
    env.filters["day"] = lambda d: d.strftime("%b %d")
    env.filters["weekday"] = lambda d: d.strftime("%a")
    env.filters["long"] = lambda d: d.strftime("%b %d, %Y")
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(ROOT / "static", OUT / "static")
    shared = {"site": site, "menu": MENU, "topics": topics, "total": len(posts), "year": dt.date.today().year}

    def page(address, template, **context):
        target = OUT / address.strip("/") / "index.html" if not address.endswith(".html") else OUT / address.strip("/")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(env.get_template(template).render(**shared, address=address, **context), encoding="utf-8")

    page("/", "home.html", nav="blog", months=months(posts[:site.get("home_posts", 12)]), shown=min(len(posts), site.get("home_posts", 12)))
    page("/topics/", "topics.html", nav="topics", months=months(posts), most=max((len(t["posts"]) for t in topics), default=1))
    for t in topics:
        page(t["url"], "topic.html", nav="topics", topic=t, months=months(t["posts"]))
    for p in posts:
        page(p["url"], "post.html", nav="blog", post=p)
    page("/projects/", "projects.html", nav="projects", projects=projects)
    for pr in projects:
        if pr["url"]:
            page(pr["url"], "project.html", nav="projects", project=pr)
    page("/about/", "about.html", nav="about", about=about, latest=posts[:3])
    page("/404.html", "missing.html", nav="")
    (OUT / "feed.xml").write_text(feed(site, posts), encoding="utf-8")
    (OUT / "search.json").write_text(json.dumps([{"t": p["title"], "s": p["summary"], "u": p["url"], "d": p["date"].strftime("%b %d, %Y"), "k": " ".join(t["name"] for t in p["tags"])} for p in posts]), encoding="utf-8")
    addresses = ["/", "/topics/", "/projects/", "/about/"] + [p["url"] for p in posts] + [t["url"] for t in topics] + [pr["url"] for pr in projects if pr["url"]]
    (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="utf-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(f"<url><loc>{site['url']}{a}</loc></url>" for a in addresses) + "</urlset>", encoding="utf-8")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {site['url']}/sitemap.xml\n", encoding="utf-8")
    return len(posts)


def stamp():
    return max((f.stat().st_mtime for d in ("blog", "projects", "data", "templates", "static") for f in (ROOT / d).rglob("*") if f.is_file()), default=0)


def serve(port=8400):
    def again():
        last = stamp()
        while True:
            time.sleep(1)
            now = stamp()
            if now != last:
                last = now
                try:
                    print(f"rebuilt, {build(drafts=True)} posts")
                except Exception as error:
                    print(f"not rebuilt: {error}")

    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def send_error(self, code, message=None, explain=None):
            if code == 404 and (OUT / "404.html").exists():
                body = (OUT / "404.html").read_bytes()
                self.send_response(404)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            else:
                super().send_error(code, message, explain)

    print(f"{build(drafts=True)} posts. Open http://127.0.0.1:{port}  (Ctrl+C stops it)")
    threading.Thread(target=again, daemon=True).start()
    ThreadingHTTPServer(("127.0.0.1", port), partial(Quiet, directory=str(OUT))).serve_forever()


if __name__ == "__main__":
    try:
        if sys.argv[1:2] == ["serve"]:
            serve()
        else:
            print(f"built {build()} posts into {OUT}")
    except Problem as error:
        sys.exit(f"Could not build: {error}")
    except KeyboardInterrupt:
        pass

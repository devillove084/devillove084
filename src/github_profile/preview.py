"""Build a local HTML preview with GitHub-style spacing."""

import re

from .validator import links

CSS = """
html{color-scheme:light dark}
:root{--fg:#1f2328;--bg:#fff;--border:#d1d9e0;--link:#0969da}
@media(prefers-color-scheme:dark){
  :root{--fg:#f0f6fc;--bg:#0d1117;--border:#3d444d;--link:#4493f8}
}
html[data-theme=light]{color-scheme:light;--fg:#1f2328;--bg:#fff;--border:#d1d9e0;--link:#0969da}
html[data-theme=dark]{color-scheme:dark;--fg:#f0f6fc;--bg:#0d1117;--border:#3d444d;--link:#4493f8}
body{margin:0;color:var(--fg);background:var(--bg);font:16px/1.5 system-ui,sans-serif}
article{box-sizing:border-box;max-width:850px;margin:24px auto;padding:28px 42px;border:1px solid var(--border);border-radius:6px}
h1,h2{margin:24px 0 16px;padding-bottom:.3em;border-bottom:1px solid var(--border);line-height:1.25}
h1{font-size:2em;margin-top:0}h2{font-size:1.5em}
p,ul{margin:0 0 16px}ul{padding-left:2em}li+li{margin-top:.36em}
a{color:var(--link);text-decoration:none}a:hover{text-decoration:underline}
img{max-width:100%;height:auto;vertical-align:middle}
sub{font-size:75%;line-height:1.4;vertical-align:baseline}
@media(max-width:600px){article{margin:0;padding:20px 16px;border:0}}
"""


def preview(root, cache, theme):
    try:
        from markdown_it import MarkdownIt
    except ImportError:
        raise ValueError("Install the preview extra with uv run --extra preview profile preview.") from None
    readme = (root / "README.md").read_text()
    links(readme, root, {})
    if theme == "dark":
        readme = re.sub(
            r'(<source media="\(prefers-color-scheme: dark\)" srcset="([^"]+)">\s*<img src=")[^"]+',
            r"\g<1>\g<2>", readme,
        )
    if theme != "auto":
        readme = "\n".join(line for line in readme.splitlines() if '<source media="(prefers-color-scheme:' not in line)
    markdown = MarkdownIt("commonmark", {"html": True})
    tokens = markdown.parse(readme)
    for index, token in enumerate(tokens):
        if token.type == "heading_open":
            slug = "-".join(re.findall(r"[\w-]+", tokens[index + 1].content.lower()))
            token.attrSet("id", slug)
    article = markdown.renderer.render(tokens, markdown.options, {})
    cache.mkdir(parents=True, exist_ok=True)
    path = cache / "preview.html"
    # The asset base otherwise makes fragment links open the repository directory.
    article = article.replace(' href="#', f' href="{path.resolve().as_uri()}#')
    path.write_text(f"""<!doctype html>
<html lang="en" data-theme="{theme}">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<base href="../"><title>Huanbing · Profile preview</title><style>{CSS}</style></head>
<body><article>{article}</article></body></html>
""")
    return path

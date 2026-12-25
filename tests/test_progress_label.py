from html.parser import HTMLParser
from pathlib import Path

INDEX_HTML = Path(__file__).resolve().parents[1] / "web" / "index.html"


class _ProgressCollector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.progress_tags = []

    def handle_starttag(self, tag, attrs):
        if tag == "progress":
            self.progress_tags.append(dict(attrs))


def test_job_progress_bar_has_accessible_name():
    parser = _ProgressCollector()
    parser.feed(INDEX_HTML.read_text(encoding="utf-8"))
    tag = next(attrs for attrs in parser.progress_tags if attrs.get("id") == "progress")
    name = (tag.get("aria-label") or "").strip()
    assert name, "job progress bar has no accessible name"

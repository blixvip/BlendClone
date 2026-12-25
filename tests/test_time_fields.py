from html.parser import HTMLParser
from pathlib import Path

INDEX_HTML = Path(__file__).resolve().parents[1] / "web" / "index.html"


class _Inputs(HTMLParser):
    def __init__(self):
        super().__init__()
        self.inputs = {}

    def handle_starttag(self, tag, attrs):
        if tag == "input":
            attrs = dict(attrs)
            if "id" in attrs:
                self.inputs[attrs["id"]] = attrs


def test_start_and_length_share_step():
    parser = _Inputs()
    parser.feed(INDEX_HTML.read_text(encoding="utf-8"))
    start = parser.inputs["start"].get("step")
    duration = parser.inputs["duration"].get("step")
    assert start == duration, f"start step {start!r} != duration step {duration!r}"

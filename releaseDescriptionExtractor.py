import html
import json
import urllib.request
from html.parser import HTMLParser

HEADINGS = {"h1", "h2", "h3", "h4", "h5", "h6", "heading"}

class AppStreamParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.stack, self.heading = [], [], None

    def _open(self, *tags):
        return any(emitted in tags for _, emitted in self.stack)

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag in HEADINGS:
            self.heading = []
        elif self.heading is None and tag in ("ul", "ol", "li", "p", "em", "code"):
            emitted = {
                "ul": None if self._open("ul", "ol") else "ul",
                "ol": None if self._open("ul", "ol") else "ol",
                "li": "li" if self._open("ul", "ol") and not self._open("p", "li") else None,
                "p": "p" if not self._open("ul", "ol", "p", "li") else None,
                "em": "em" if self._open("p", "li") and not self._open("em", "code") else None,
                "code": "code" if self._open("p", "li") and not self._open("em", "code") else None,
            }[tag]
            self.stack.append((tag, emitted))
            if emitted:
                self.out.append(f"<{emitted}>")

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in HEADINGS and self.heading is not None:
            text = " ".join("".join(self.heading).split())
            if text:
                el = "heading" if len(text) <= 80 else "p"
                self.out.append(f"<{el}>{html.escape(text, quote=False)}</{el}>")
            self.heading = None
            return
        for idx in range(len(self.stack) - 1, -1, -1):
            if self.stack[idx][0] == tag:
                while len(self.stack) > idx:
                    if emitted := self.stack.pop()[1]:
                        self.out.append(f"</{emitted}>")
                break

    def handle_data(self, data):
        if self.heading is not None:
            self.heading.append(data)
        elif not data.strip() or self._open("p", "li"):
            self.out.append(html.escape(data, quote=False))
        else:
            el = "li" if self._open("ul", "ol") else "p"
            self.out.append(f"<{el}>{html.escape(data.strip(), quote=False)}</{el}>")

    def close(self):
        super().close()
        while self.stack:
            if emitted := self.stack.pop()[1]:
                self.out.append(f"</{emitted}>")

with urllib.request.urlopen("https://data.services.jetbrains.com/products/releases?code=IIU&type=release&latest=true") as response:
    raw = json.load(response)["IIU"][0]["whatsnew"]

parser = AppStreamParser()
parser.feed(raw)
parser.close()
print("".join(parser.out).strip())

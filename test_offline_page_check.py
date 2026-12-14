import tempfile
from pathlib import Path
import unittest
from offline_page_check import scan


class OfflineCheckTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.page = self.root / 'index.html'

    def check(self, markup):
        self.page.write_text(markup, encoding='utf-8')
        return [(kind, url) for _, _, kind, url in scan(self.page, self.root)]

    def test_inline_and_local_assets(self):
        (self.root / '图.svg').touch()
        self.assertEqual(self.check(
            '<img src="%E5%9B%BE.svg"><svg><use href="#wheel"/></svg>'
            '<img src="data:image/png;base64,A"><a href="https://example.org">Link</a>'
        ), [])

    def test_remote_missing_and_site_root(self):
        self.assertEqual(self.check(
            '<script src="https://example.org/app.js"></script>'
            '<img src="/images/a.png"><video poster="poster.jpg"></video>'
        ), [('external', 'https://example.org/app.js'),
             ('site-root path', '/images/a.png'), ('missing', 'poster.jpg')])

    def test_css_nested_import_and_cycle(self):
        (self.root / 'main.css').write_text('@import "more.css";')
        (self.root / 'more.css').write_text(
            '@import url(main.css); /* url(fake.png) */ body{background:url(//cdn.example/a.png)}'
        )
        self.assertEqual(self.check('<link rel="stylesheet" href="main.css">'),
                         [('external', '//cdn.example/a.png')])

    def test_cannot_inspect_outside_project(self):
        self.assertEqual(self.check('<link rel="stylesheet" href="../private.css">'),
                         [('outside project', '../private.css')])

    def test_inline_css_refs(self):
        self.assertEqual(self.check('<div style="background:url(foo.png)"></div>'),
                         [('missing', 'foo.png')])


if __name__ == '__main__':
    unittest.main()

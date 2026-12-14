#!/usr/bin/env python3
"""List references that prevent an HTML page from being a portable offline file."""
import argparse
from html.parser import HTMLParser
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit

URL_ATTRS = {
    'audio': {'src'}, 'embed': {'src'}, 'iframe': {'src'},
    'image': {'href', 'xlink:href'}, 'img': {'src'}, 'input': {'src'},
    'object': {'data'}, 'script': {'src'}, 'source': {'src'}, 'track': {'src'},
    'use': {'href', 'xlink:href'}, 'video': {'src', 'poster'},
}
LINK_RELS = {'stylesheet', 'icon', 'preload', 'modulepreload', 'manifest',
             'apple-touch-icon', 'mask-icon'}
CSS_URL = re.compile(r'''url\(\s*(?:"([^"]*)"|'([^']*)'|([^)]*?))\s*\)''', re.I)
CSS_IMPORT = re.compile(r'''@import\s*(?:"([^"]*)"|'([^']*)'|url\(\s*(?:"([^"]*)"|'([^']*)'|([^)]*?))\s*\))''', re.I)


def css_references(css):
    css = re.sub(r'/\*.*?\*/', '', css, flags=re.S)
    imports = list(CSS_IMPORT.finditer(css))
    for match in imports:
        yield next(x for x in match.groups() if x is not None), True
    for match in CSS_URL.finditer(css):
        if not any(i.start() <= match.start() < i.end() for i in imports):
            yield next(x for x in match.groups() if x is not None), False


class Document(HTMLParser):
    def __init__(self, report):
        super().__init__(convert_charrefs=True)
        self.report = report
        self.in_style = False

    def styles(self, value):
        for url, stylesheet in css_references(value):
            self.report(url, self.getpos()[0], stylesheet)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        keys = URL_ATTRS.get(tag, set())
        if tag == 'link' and set((a.get('rel') or '').lower().split()) & LINK_RELS:
            keys = {'href'}
        for key in sorted(keys):
            if a.get(key):
                css = tag == 'link' and 'stylesheet' in (a.get('rel') or '').lower().split()
                self.report(a[key], self.getpos()[0], css)
        if a.get('style'):
            self.styles(a['style'])
        self.in_style = self.in_style or tag == 'style'

    def handle_endtag(self, tag):
        if tag == 'style':
            self.in_style = False

    def handle_data(self, value):
        if self.in_style:
            self.styles(value)


def scan(page, root):
    page, root = page.resolve(), root.resolve()
    if not page.is_relative_to(root):
        raise ValueError('HTML file must be inside --root')
    visited = set()
    findings = []

    def check(path, line, url, stylesheet):
        url = url.strip()
        if not url or url.startswith('#'):
            return
        try:
            parts = urlsplit(url)
        except ValueError:
            kind = 'invalid URL'
        else:
            if parts.scheme in {'data', 'blob'}:
                return
            if parts.scheme in {'http', 'https'} or parts.netloc:
                kind = 'external'
            elif parts.scheme:
                kind = 'nonportable URL'
            elif parts.path.startswith('/'):
                kind = 'site-root path'
            elif not parts.path:
                return
            else:
                target = (path.parent / unquote(parts.path)).resolve()
                if not target.is_relative_to(root):
                    kind = 'outside project'
                elif not target.is_file():
                    kind = 'missing'
                else:
                    if stylesheet and target not in visited:
                        visited.add(target)
                        for ref, imported in css_references(target.read_text(encoding='utf-8-sig')):
                            check(target, None, ref, imported)
                    return
        findings.append((str(path.relative_to(root)), line, kind, url))

    parser = Document(lambda value, line, css: check(page, line, value, css))
    parser.feed(page.read_text(encoding='utf-8-sig'))
    parser.close()
    return findings


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('page', type=Path, help='HTML file, encoded as UTF-8')
    parser.add_argument('--root', type=Path, help='project directory (default: HTML directory)')
    args = parser.parse_args(argv)
    try:
        findings = scan(args.page, args.root or args.page.parent)
    except (OSError, ValueError) as exc:
        print(f'Error: {exc}', file=sys.stderr)
        return 2
    for path, line, kind, url in findings:
        print(f'{path}{":" + str(line) if line else ""}: [{kind}] {url}')
    if not findings:
        print('No offline blockers found in the static references checked.')
    return int(bool(findings))


if __name__ == '__main__':
    raise SystemExit(main())

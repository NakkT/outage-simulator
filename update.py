"""Turns a page fresh from the simulator into this site's index.html and data.json.

    python update.py path/to/generated.html

The simulator writes one file with the results and a script inside it. This keeps the
page, moves the results into data.json, and lets simulator.py draw them instead.
"""

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Only the site's own files may run. 'wasm-unsafe-eval' lets Python (MicroPython) start.
POLICY = ('<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; '
          "script-src 'self' 'wasm-unsafe-eval'; connect-src 'self'; "
          "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; "
          'img-src \'self\'; base-uri \'none\'; form-action \'none\'">')
LOADER = '<script type="module" src="boot.js" data-py="data.json simulator.py" data-main="simulator"></script>'


def result(script, name):
    found = re.search(r"^const %s = (.*);$" % name, script, re.M)
    return found.group(1) if found else "null"


def main(path):
    page = Path(path).read_text(encoding="utf-8")
    scripts = re.findall(r"<script>(.*?)</script>", page, re.S)
    if len(scripts) != 1 or "const DATA = " not in scripts[0]:
        sys.exit("Expected a page from the simulator, with one <script> that starts with its results.")
    data = '{"results":%s,\n"security":%s}\n' % (result(scripts[0], "DATA"), result(scripts[0], "SECURITY"))
    page = re.sub(r"<script>.*?</script>", lambda _: LOADER, page, flags=re.S)
    page = re.sub(r'<meta http-equiv="Content-Security-Policy"[^>]*>\n?', "", page)
    page = page.replace('<meta charset="utf-8">', '<meta charset="utf-8">\n' + POLICY, 1)
    if POLICY not in page:
        sys.exit('Could not find <meta charset="utf-8"> to put the security rule after.')
    (HERE / "data.json").write_text(data, encoding="utf-8", newline="\n")
    (HERE / "index.html").write_text(page, encoding="utf-8", newline="\n")
    print("Updated index.html and data.json")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])

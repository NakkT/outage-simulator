"""How the Outage Resilience Simulator is built, explained in plain words.

    python how_its_built.py

Each step names the files it talks about. The script stops if one has gone
missing, so the explanation can't quietly fall out of date.
"""

import sys
import textwrap
from pathlib import Path

HERE = Path(__file__).resolve().parent

IDEA = """
A walkthrough showing how adding layers of protection takes a service from
71.9% to 99.89% of requests served during the same stress test.
"""

# (what this step is, the files that do it, how it works)
STEPS = [
    ('The report',
     ['index.html'],
     "The text of the six steps, the architecture and the password test. A security rule at the top lets only the site's own script run."),
    ('The charts',
     ['simulator.py', 'data.json'],
     'The results are kept in data.json, and simulator.py draws the tables, bars, line charts and tooltips from them.'),
    ('Python in the browser',
     ['boot.js', 'vendor/micropython/micropython.wasm'],
     'Browsers only run JavaScript by themselves, so the page carries MicroPython, a small Python. boot.js starts it and hands it the files above.'),
    ('Where the numbers come from',
     ['index.html', 'update.py'],
     'A Python package called resilience simulates the servers, zones, load balancers and failures and generates this page, which update.py turns into this site. The package is not in this repository.'),
]


def main():
    print("How the Outage Resilience Simulator is built")
    print()
    print(textwrap.fill(" ".join(IDEA.split()), 78))
    for number, (title, files, explanation) in enumerate(STEPS, 1):
        missing = [f for f in files if not (HERE / f).exists()]
        if missing:
            sys.exit(f"This explanation is out of date. Missing: {', '.join(missing)}")
        print(f"\n{number}. {title}")
        print(f"   Files: {', '.join(files)}")
        print(textwrap.fill(explanation, 78, initial_indent="   ", subsequent_indent="   "))


if __name__ == "__main__":
    main()

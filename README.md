# LearneQuant

[![Checks](https://github.com/clmpnn/LearneQuant/actions/workflows/checks.yml/badge.svg)](https://github.com/clmpnn/LearneQuant/actions/workflows/checks.yml)

A free website that teaches quantitative finance: how trading ideas are built, tested
and doubted. No account is needed, and it works offline.

**Open it:** https://clmpnn.github.io/LearneQuant/

![The Forge after a run: return, volatility and worst loss of a trading rule, a warning not to believe it too soon, and charts of its value, its losses and its position.](screenshots/forge.png)

## What it does

- 342 lessons in 50 stages. Every lesson is open from the start.
- A practice trainer that creates new problems
- A glossary with 227 terms, and calculators
- The Forge: type a trading rule and see how it would have done, with costs included and
  nine kinds of charts. It warns you when a good result is probably luck.
- The Forge exports the rule as a Python script that gives the same numbers
- Your progress is saved in your own browser. There is no server.

## How it is built

- Plain JavaScript, HTML and CSS, with no framework and no build step
- A typed rule is never run as code. The Forge splits it into pieces, builds a tree of
  operations and calculates that tree
- A service worker keeps a copy, so it opens without internet
- GitHub compares the site with the exported Python for 24 strategies on every push

If you have two minutes, these show the project best:

- [The comparison with the exported Python](tools/test_export.py)
- [What that comparison found](docs/ENGINEERING.md#the-forge-and-its-python)
- [How the site is built and measured](docs/ENGINEERING.md)

## Run it on your machine

    git clone https://github.com/clmpnn/LearneQuant.git
    cd LearneQuant
    python -m http.server 8000

Then open http://localhost:8000.

## Known limits

- The whole course is one page, so it uses a lot of memory on phones.
- The site is for learning. It is not financial advice.

## Sources

The lessons were written with the text of 24 textbooks at hand, among them those by John
Hull, Marcos López de Prado and Yves Hilpisch. The books are in copyright, and their text
is not in this repository.

## License

Code: MIT, see [LICENSE](LICENSE). Lessons: CC BY 4.0, see
[LICENSE-CONTENT.md](LICENSE-CONTENT.md). Neither covers the textbooks.

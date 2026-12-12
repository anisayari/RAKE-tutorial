# RAKE
---

A Python implementation of the Rapid Automatic Keyword Extraction (RAKE) algorithm as described in: Rose, S., Engel, D., Cramer, N., & Cowley, W. (2010). Automatic Keyword Extraction from Individual Documents. In M. W. Berry & J. Kogan (Eds.), Text Mining: Theory and Applications: John Wiley & Sons.

The source code is released under the MIT License.

## Installing rake

To install rake as a package, run:

`python -m pip install .`

Run `python -m unittest discover -s tests` for offline checks. The French and Spanish examples run from the project root using `python rake_french.py` and `python rake_spanish.py`. Stop lists are UTF-8 files. A line beginning with `#` is a comment.

## Example use

```python
from pathlib import Path
from nlp_rake import rake

stoppath = Path(rake.__file__).parent / "data/stoplists/SmartStoplist.txt"

rake_object = rake.Rake(stoppath, 5, 3, 4)

text = Path("data/docs/fao_test/w2167e.txt").read_text(encoding="iso-8859-1")

keywords = rake_object.run(text)

# 3. print results
print("Keywords:", keywords)
```

## Evaluate and tune keyword extraction

Pair each document with a reference file in the same directory. For example,
place the text in `sample.txt` and one reference keyword or phrase per line
in `sample.key`. A tab can introduce optional metadata after the phrase.
The reader accepts UTF-8 (including a BOM) and falls back to Latin-1 for the
original examples. It combines duplicate reference phrases, case differences,
equivalent Unicode accents and repeated spaces. Each document needs at least
one reference phrase.

```sh
python evaluate_rake.py path/to/documents 10
python optimize_rake.py path/to/documents 10
```

The positive integer is the maximum number of phrases per document. Precision
uses the number of returned phrases and recall uses the number of distinct
references. A document with no predictions scores zero. Both commands average
each document's F1 score with equal weight. The optimizer compares unrounded
scores and retains the first combination on ties. For each of 15 length
settings it ranks each document once and applies the six frequency thresholds
before truncating to the requested number of phrases.

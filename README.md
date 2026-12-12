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

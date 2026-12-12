__author__ = 'a_medelyan'
from pathlib import Path
from unicodedata import normalize


class TestDoc:
    """A document and its reference keywords for evaluation."""

    __test__ = False

    def __init__(self, name):
        self.name = name
        self.text = ''
        self.keywords = []


def _read_text(path):
    try:
        return path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        # The original FAO examples use Latin-1.
        return path.read_text(encoding="iso-8859-1")


def read_data(input_dir):
    """Load .txt/.key pairs deterministically, ignoring unrelated entries."""
    directory = Path(input_dir)
    if not directory.is_dir():
        raise ValueError(f"Expected a document directory: {directory}")

    test_set = {}
    for path in sorted(directory.glob("*.txt")):
        if not path.is_file():
            continue
        reference = path.with_suffix(".key")
        if not reference.is_file():
            raise ValueError(f"Missing reference file: {reference.name}")
        doc = TestDoc(path.stem)
        doc.text = _read_text(path)
        keys = (
            " ".join(normalize("NFC", line.split("\t", 1)[0]).lower().split())
            for line in _read_text(reference).splitlines()
        )
        doc.keywords = list(dict.fromkeys(key for key in keys if key))
        if not doc.keywords:
            raise ValueError(f"No reference keywords in {reference.name}")
        test_set[doc.name] = doc
    if not test_set:
        raise ValueError(f"No .txt documents found in {directory}")
    return test_set

"""Evaluate ranked RAKE phrases against paired documents and references."""
__author__ = 'a_medelyan'

import argparse
from pathlib import Path

if __package__:
    from . import rake, test_data
else:
    import rake
    import test_data


STOPLIST = Path(rake.__file__).parent / "data/stoplists/SmartStoplist.txt"


def read_cli(argv=None):
    parser = argparse.ArgumentParser(description="Score the top RAKE phrases per document.")
    parser.add_argument("input_dir", type=Path, help="directory with .txt and .key pairs")
    parser.add_argument("top", type=int, help="maximum number of phrases per document")
    args = parser.parse_args(argv)
    if args.top < 1:
        parser.error("top must be a positive integer")
    try:
        return test_data.read_data(args.input_dir), args.top
    except (OSError, ValueError) as error:
        parser.error(str(error))


def measure(predicted, reference):
    """Return hits, precision, recall and F1, with no guesses scoring zero."""
    predicted = set(predicted)
    hits = len(predicted.intersection(reference))
    precision = hits / len(predicted) if predicted else 0.0
    recall = hits / len(reference) if reference else 0.0
    f1 = 2 * hits / (len(predicted) + len(reference)) if hits else 0.0
    return hits, precision, recall, f1


def main(argv=None):
    documents, top = read_cli(argv)
    extractor = rake.Rake(STOPLIST, 5, 3, 4)
    results = []
    for doc in documents.values():
        keywords = extractor.run(doc.text)[:top]
        result = measure((phrase for phrase, _ in keywords), doc.keywords)
        results.append(result[1:])
        print("document", doc.name)
        print(len(doc.keywords), "manual keywords:", doc.keywords)
        print("RAKE keywords:", keywords)
        print("correct:", result[0], "out of", len(doc.keywords))

    precision, recall, f1 = (round(sum(column) * 100 / len(results), 2) for column in zip(*results))
    print("Precision", precision, "Recall", recall, "F-Measure", f1)


if __name__ == "__main__":
    main()

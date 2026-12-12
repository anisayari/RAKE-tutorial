"""Select RAKE parameters using the same scoring rule as evaluate_rake."""
__author__ = 'a_medelyan'

from itertools import islice, product

if __package__:
    from . import rake
    from .evaluate_rake import STOPLIST, measure, read_cli
else:
    import rake
    from evaluate_rake import STOPLIST, measure, read_cli


def search(documents, top):
    frequencies = range(1, 7)
    for length, words in product(range(3, 8), range(3, 6)):
        extractor = rake.Rake(STOPLIST, length, words)
        totals = dict.fromkeys(frequencies, 0.0)
        for doc in documents.values():
            # The frequency threshold only filters the final ranked list.
            # Score the text once for all six thresholds, before taking top K.
            ranked = extractor.run_with_counts(doc.text)
            for freq in frequencies:
                phrases = (phrase for phrase, _, count in ranked if count >= freq)
                totals[freq] += measure(islice(phrases, top), doc.keywords)[3]
        for freq in frequencies:
            yield (length, words, freq), totals[freq] * 100 / len(documents)


def main(argv=None):
    documents, top = read_cli(argv)
    results = list(search(documents, top))
    for params, score in results:
        print(*params, "\t", round(score, 2))

    # Compare unrounded scores. Ties, including all-zero grids, keep the first row.
    (length, words, frequency), best_score = max(results, key=lambda row: row[1])
    print("\nBest result at", round(best_score, 2))
    print("with\tmin_char_length", length)
    print("\tmax_words_length", words)
    print("\tmin_keyword_frequency", frequency)


if __name__ == "__main__":
    main()

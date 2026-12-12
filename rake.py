# Implementation of RAKE - Rapid Automatic Keyword Extraction algorithm
# as described in:
# Rose, S., D. Engel, N. Cramer, and W. Cowley (2010).
# Automatic keyword extraction from individual documents.
# In M. W. Berry and J. Kogan (Eds.), Text Mining: Applications and Theory.unknown: John Wiley and Sons, Ltd.
#
# NOTE: The original code (from https://github.com/aneesha/RAKE)
# has been extended by a_medelyan (zelandiya)
# with a set of heuristics to decide whether a phrase is an acceptable candidate
# as well as the ability to set frequency and phrase length parameters
# important when dealing with longer documents
#
# NOTE 2: The code published by a_medelyan (https://github.com/zelandiya/RAKE-tutorial)
# has been additionally extended by Marco Pegoraro to implement the adjoined candidate
# feature described in section 1.2.3 of the original paper. Note that this creates the
# need to modify the metric for the candidate score, because the adjoined candidates
# have a very high score (because of the nature of the original score metric)

from __future__ import absolute_import
from __future__ import print_function
import re
import operator
from unicodedata import normalize
from collections import Counter

debug = False
test = False


def is_number(s):
    try:
        float(s) if '.' in s else int(s)
        return True
    except ValueError:
        return False


def load_stop_words(stop_word_file):
    """
    Utility function to load stop words from a file and return as a list of words
    @param stop_word_file Path and file name of a file containing stop words.
    @return list A list of stop words.
    """
    with open(stop_word_file, encoding="utf-8-sig") as source:
        return [normalize("NFC", word).lower() for line in source if not line.lstrip().startswith("#")
                for word in line.split()]


def separate_words(text, min_word_return_size):
    """
    Utility function to return a list of all words that are have a length greater than a specified number of characters.
    @param text The text that must be split in to words.
    @param min_word_return_size The minimum no of characters a word must have to be included.
    """
    splitter = re.compile(r'[^\w+/-]', re.UNICODE)
    words = []
    for single_word in splitter.split(normalize("NFC", text)):
        current_word = single_word.strip().lower()
        # leave numbers in phrase, but don't count as words, since they tend to invalidate scores of their phrases
        if len(current_word) > min_word_return_size and current_word != '' and not is_number(current_word):
            words.append(current_word)
    return words


def split_sentences(text):
    """
    Utility function to return a list of sentences.
    @param text The text that must be split in to sentences.
    """
    sentence_delimiters = re.compile(u'[\\[\\]\n.!?,;:\t\\-\\"\\(\\)\\\'\u2019\u2013]')
    sentences = sentence_delimiters.split(normalize("NFC", text))
    return sentences


def build_stop_word_regex(stop_word_list):
    words = sorted({normalize("NFC", word) for word in stop_word_list if word}, key=len, reverse=True)
    if not words:
        return re.compile(r'(?!)')
    alternatives = '|'.join(re.escape(word) for word in words)
    return re.compile(r'(?<!\w)(?:' + alternatives + r')(?!\w)', re.IGNORECASE)


#
# Function that extracts the adjoined candidates from a list of sentences and filters them by frequency
#
def extract_adjoined_candidates(sentence_list, stoplist, min_keywords, max_keywords, min_freq):
    if max_keywords < 2:
        return []
    adjoined_candidates = []
    for s in sentence_list:
        # Extracts the candidates from each single sentence and adds them to the list
        adjoined_candidates += adjoined_candidates_from_sentence(s, stoplist, min_keywords, max_keywords)
    # Filters the candidates and returns them
    return filter_adjoined_candidates(adjoined_candidates, min_freq)


# return adjoined_candidates

#
# Function that extracts the adjoined candidates from a single sentence
#
def adjoined_candidates_from_sentence(s, stoplist, min_keywords, max_keywords):
    """Join consecutive content words with at least one intervening stop word."""
    tokens = s.lower().split()
    positions = [i for i, token in enumerate(tokens) if token not in stoplist]
    candidates = []
    # Count only content words. The span length tells us whether a stop
    # word is present, without repeatedly walking every intermediate token.
    for size in range(max(2, min_keywords), min(max_keywords, len(positions)) + 1):
        for i in range(len(positions) - size + 1):
            start = positions[i]
            end = positions[i + size - 1] + 1
            if end - start > size:
                candidates.append(" ".join(tokens[start:end]))
    return candidates


#
# Function that filters the adjoined candidates to keep only those that appears with a certain frequency
#
def filter_adjoined_candidates(candidates, min_freq):
    # Creates a dictionary where the key is the candidate and the value is the frequency of the candidate
    candidates_freq = Counter(candidates)
    filtered_candidates = []
    # Uses the dictionary to filter the candidates
    for candidate in candidates:
        freq = candidates_freq[candidate]
        if freq >= min_freq:
            filtered_candidates.append(candidate)
    return filtered_candidates


def generate_candidate_keywords(sentence_list, stopword_pattern, stop_word_list, min_char_length=1, max_words_length=5,
                                min_words_length_adj=1, max_words_length_adj=1, min_phrase_freq_adj=2):
    phrase_list = []
    for s in sentence_list:
        tmp = re.sub(stopword_pattern, '|', s.strip())
        phrases = tmp.split("|")
        for phrase in phrases:
            phrase = " ".join(phrase.lower().split())
            if phrase != "" and is_acceptable(phrase, min_char_length, max_words_length):
                phrase_list.append(phrase)
    phrase_list += extract_adjoined_candidates(sentence_list, stop_word_list, min_words_length_adj,
                                               max_words_length_adj, min_phrase_freq_adj)
    return phrase_list


def is_acceptable(phrase, min_char_length, max_words_length):
    # a phrase must have a min length in characters
    if len(phrase) < min_char_length:
        return 0

    # a phrase must have a max number of words
    words = phrase.split()
    if len(words) > max_words_length:
        return 0

    digits = 0
    alpha = 0
    for i in range(0, len(phrase)):
        if phrase[i].isdigit():
            digits += 1
        elif phrase[i].isalpha():
            alpha += 1

    # a phrase must have at least one alpha character
    if alpha == 0:
        return 0

    # a phrase must have more alpha than digits characters
    if digits > alpha:
        return 0
    return 1


def _word_scores_from_counts(counts):
    word_frequency = Counter()
    word_degree = Counter()
    for phrase, occurrences in counts.items():
        words = separate_words(phrase, 0)
        # RAKE degree includes one for the word itself per occurrence.
        degree = len(words) * occurrences
        for word in words:
            word_frequency[word] += occurrences
            word_degree[word] += degree
    return {word: word_degree[word] / float(freq) for word, freq in word_frequency.items()}


def calculate_word_scores(phraseList):
    return _word_scores_from_counts(Counter(phraseList))


def _score_phrases(counts, word_score, min_frequency):
    scores = {}
    for phrase, occurrences in counts.items():
        if occurrences >= min_frequency:
            # Keep the original accumulation order even on Python 3.12+,
            # where sum() uses a different algorithm for floats.
            score = 0
            for word in separate_words(phrase, 0):
                score += word_score[word]
            scores[phrase] = score
    return scores


def generate_candidate_keyword_scores(phrase_list, word_score, min_keyword_frequency=1):
    return _score_phrases(Counter(phrase_list), word_score, min_keyword_frequency)


class Rake(object):
    def __init__(self, stop_words_path, min_char_length=1, max_words_length=5, min_keyword_frequency=1,
                 min_words_length_adj=1, max_words_length_adj=1, min_phrase_freq_adj=2):
        self.__stop_words_path = stop_words_path
        self.__stop_words_list = frozenset(load_stop_words(stop_words_path))
        self.__stop_words_pattern = build_stop_word_regex(self.__stop_words_list)
        self.__min_char_length = min_char_length
        self.__max_words_length = max_words_length
        self.__min_keyword_frequency = min_keyword_frequency
        self.__min_words_length_adj = min_words_length_adj
        self.__max_words_length_adj = max_words_length_adj
        self.__min_phrase_freq_adj = min_phrase_freq_adj

    def run(self, text):
        return [(phrase, score) for phrase, score, _ in self.run_with_counts(text)]

    def run_with_counts(self, text):
        """Return ranked (phrase, score, occurrences) for frequency sweeps."""
        sentence_list = split_sentences(text)

        phrase_list = generate_candidate_keywords(sentence_list, self.__stop_words_pattern, self.__stop_words_list,
                                                  self.__min_char_length, self.__max_words_length,
                                                  self.__min_words_length_adj, self.__max_words_length_adj,
                                                  self.__min_phrase_freq_adj)

        counts = Counter(phrase_list)
        scores = _score_phrases(counts, _word_scores_from_counts(counts), self.__min_keyword_frequency)
        ranked = sorted(scores.items(), key=operator.itemgetter(1), reverse=True)
        return [(phrase, score, counts[phrase]) for phrase, score in ranked]


if test and __name__ == '__main__':
    text = "Compatibility of systems of linear constraints over the set of natural numbers. Criteria of compatibility of a system of linear Diophantine equations, strict inequations, and nonstrict inequations are considered. Upper bounds for components of a minimal set of solutions and algorithms of construction of minimal generating sets of solutions for all types of systems are given. These criteria and the corresponding algorithms for constructing a minimal supporting set of solutions can be used in solving all the considered types of systems and systems of mixed types."

    # Split text into sentences
    sentenceList = split_sentences(text)
    # stoppath = "FoxStoplist.txt" #Fox stoplist contains "numbers", so it will not find "natural numbers" like in Table 1.1
    stoppath = "data/stoplists/SmartStoplist.txt"  # SMART stoplist misses some of the lower-scoring keywords in Figure 1.5, which means that the top 1/3 cuts off one of the 4.0 score words in Table 1.1
    stopwordpattern = build_stop_word_regex(load_stop_words(stoppath))

    # generate candidate keywords
    phraseList = generate_candidate_keywords(sentenceList, stopwordpattern, load_stop_words(stoppath))

    # calculate individual word scores
    wordscores = calculate_word_scores(phraseList)

    # generate candidate keyword scores
    keywordcandidates = generate_candidate_keyword_scores(phraseList, wordscores)
    if debug: print(keywordcandidates)

    sortedKeywords = sorted(keywordcandidates.items(), key=operator.itemgetter(1), reverse=True)
    if debug: print(sortedKeywords)

    totalKeywords = len(sortedKeywords)
    if debug: print(totalKeywords)
    print(sortedKeywords[0:(totalKeywords // 3)])

    rake = Rake("data/stoplists/SmartStoplist.txt")
    keywords = rake.run(text)
    print(keywords)

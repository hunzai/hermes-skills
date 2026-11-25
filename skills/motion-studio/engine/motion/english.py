"""English words kept in English inside a translation (Urdu first).

Urdu speakers say bitcoin, dollar, bank, computer in English. Respelled in Urdu script the voice reads them by Urdu
rules (بٹ کوائن -> "butt coin"), so they must stay in Latin letters. data/english-words.json lists, per language, the
English words and their known Urdu-script spellings; the glossary's `english` list is what a film keeps in English.
"""
import os
import re

from .film import load_json

WORDS = load_json(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'english-words.json')) or {}
_NATIVE = {'ur': '\u0600-\u06FF'}                     # the language's own script (regex class)
_ENDING = '(?:وں|یں|ز|س|ی|ے|و)?'                    # Urdu plural/oblique endings on a respelled English word


def langs():
    return [k for k in WORDS if not k.startswith('_')]


def in_source(word, text):
    """the English word (any case, plural or possessive) occurs in an English sentence"""
    case = 0 if word[:1].isupper() and len(word) > 3 else re.I                      # month names: "May" the month, not "may"
    return re.search(r'(?<![\w])' + re.escape(word) + r"(?:s|es|'s|’s)?(?![\w])", text, case) is not None


def seed(narrations):
    """english words of the built-in lists that the film's English text uses"""
    found = set()
    for lang in langs():
        for w in WORDS[lang]:
            if any(in_source(w, n) for n in narrations):
                found.add(w)
    return sorted(found, key=str.lower)


def problems(lang, source, target, keep_english):
    """errors for one sentence: an `english` word of the source missing in Latin letters, or an English word respelled in the target script"""
    if lang not in _NATIVE:
        return []
    errs, nat, respelled = [], _NATIVE[lang], set()
    for w, spellings in WORDS.get(lang, {}).items():
        for sp in spellings:
            if re.search(r'(?<![' + nat + '])' + re.escape(sp) + _ENDING + r'(?![' + nat + '])', target):
                errs.append('"%s" is the English word "%s" in %s script — write "%s" in Latin letters (the voice mispronounces respelled English)' % (sp, w, lang, w))
                respelled.add(w)
                break
    for w in keep_english:
        if w not in respelled and in_source(w, source) and not re.search(r'(?<![A-Za-z])' + re.escape(w), target, re.I):
            errs.append('"%s" must stay in English, in Latin letters' % w)
    return errs


def strip(text, words):
    """text without the kept English words/names (for the 'mostly Latin letters' estimate)"""
    for w in sorted(words, key=len, reverse=True):
        text = re.sub(re.escape(w), ' ', text, flags=re.I)
    return text

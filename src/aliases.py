import re


def is_cyrillic(s):
    return any('\u0400' <= c <= '\u04FF' for c in s)


def is_hard_consonant(c):
    return c in 'вкгзсптбмнфх'


def generate_aliases(name):
    aliases = set()
    lower = name.lower()
    aliases.add(lower)

    if is_cyrillic(lower):
        _generate_russian(lower, aliases)
    else:
        _generate_english(lower, aliases)

    return [a for a in aliases if a != lower]


def _generate_russian(word, aliases):
    chars = list(word)
    if not chars or len(chars) <= 2:
        return

    n = len(chars)
    suffix2 = word[-2:] if n >= 2 else ""
    suffix1 = word[-1:] if n >= 1 else ""
    stem2 = word[:-2] if n >= 2 else ""
    stem1 = word[:-1] if n >= 1 else ""

    handled = False

    if suffix2 == "ка":
        handled = True
        aliases.add(stem2 + "ки")
        aliases.add(stem2 + "ку")
        aliases.add(stem2 + "кой")
        aliases.add(stem2 + "ке")
        aliases.add(stem2 + "ками")
    elif suffix2 in ("га", "на", "ла", "ва"):
        handled = True
        aliases.add(stem1 + "и")
        aliases.add(stem1 + "у")
        aliases.add(stem1 + "ой")
        aliases.add(stem1 + "е")
        aliases.add(stem1 + "ами")
    elif suffix2 == "ая":
        handled = True
        aliases.add(stem2 + "ой")
        aliases.add(stem2 + "ую")

    if not handled:
        if suffix1 == "о":
            aliases.add(stem1 + "а")
            aliases.add(stem1 + "ом")
            aliases.add(stem1 + "е")
        elif suffix1 == "й":
            aliases.add(stem1 + "я")
            aliases.add(stem1 + "ем")
            aliases.add(stem1 + "е")
        elif suffix1 == "ь":
            aliases.add(stem1 + "и")
            aliases.add(stem1 + "ю")
            aliases.add(stem1 + "ями")
        elif suffix1 == "а":
            aliases.add(stem1 + "ы")
            aliases.add(stem1 + "у")
            aliases.add(stem1 + "ой")
            aliases.add(stem1 + "е")
            aliases.add(stem1 + "ами")
        elif suffix1 == "я":
            aliases.add(stem1 + "и")
            aliases.add(stem1 + "ю")
            aliases.add(stem1 + "ей")
            aliases.add(stem1 + "е")
            aliases.add(stem1 + "ями")
        elif len(suffix1) == 1 and is_hard_consonant(suffix1):
            aliases.add(word + "а")
            aliases.add(word + "ом")
            aliases.add(word + "е")
            aliases.add(word + "ов")

    if n >= 3 and word[-3:] in ("ого", "его"):
        stem3 = word[:-3]
        aliases.add(stem3 + "ого")
        aliases.add(stem3 + "ому")
        aliases.add(stem3 + "ом")


def _generate_english(word, aliases):
    if word.endswith(("s", "sh", "ch", "x", "z", "o")):
        aliases.add(word + "es")
    else:
        aliases.add(word + "s")

    if word.endswith('y') and not word.endswith(("ay", "ey", "oy", "uy")):
        aliases.add(word[:-1] + "ies")

    if word.endswith("fe"):
        aliases.add(word[:-2] + "ves")

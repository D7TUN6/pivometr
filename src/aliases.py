

def is_cyrillic(s):
    return any('\u0400' <= c <= '\u04FF' for c in s)


def is_hard_consonant(c):
    return c in 'вкгзсптбмнфхлржшчщц'


def generate_aliases(name):
    aliases = set()
    lower = name.lower()
    aliases.add(lower)

    if is_cyrillic(lower):
        _generate_russian(lower, aliases)
    else:
        _generate_english(lower, aliases)

    return [a for a in aliases if a != lower]


_PUNCT = "!\"#$%&'()*+,./:;<=>?@[\\]^_`{|}~«»…"


def split_words(text):
    """Нижний регистр + отбрасывание висячей пунктуации, по словам."""
    words = []
    for chunk in text.lower().replace("-", " ").split():
        chunk = chunk.strip(_PUNCT)
        if chunk:
            words.append(chunk)
    return words


def word_forms(word):
    """Само слово + все сгенерированные формы (склонения/мн. число)."""
    word = word.lower()
    forms = {word}
    forms.update(generate_aliases(word))
    return forms


def match_name(query, candidates):
    """Ищет каноническое название напитка среди кандидатов по словам.

    Сравнивает запрос слово за словом: каждое слово запроса должно
    совпасть с исходной формой слова кандидата или с её алиасом.
    Поэтому запросы из нескольких слов работают независимо от того,
    какое именно слово было склонено ("болотной водички" ->
    "болотная водичка", "соуни метала" -> "соуни метал").
    """
    query_words = split_words(query)
    if not query_words:
        return None

    for candidate in candidates:
        candidate_words = split_words(candidate)
        if len(candidate_words) != len(query_words):
            continue
        if all(q in word_forms(c) for q, c in zip(query_words, candidate_words)):
            return candidate
    return None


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
            aliases.add(stem1 + "и")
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

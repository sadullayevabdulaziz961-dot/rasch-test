from decimal import Decimal, InvalidOperation

TEST_WEIGHTS = {
    **{i: Decimal("1") for i in range(1, 11)},
    **{i: Decimal("1.5") for i in range(11, 21)},
    **{i: Decimal("2") for i in range(21, 36)},
    **{i: Decimal("4") for i in range(36, 41)},
}


def norm_num(value):
    # Accept decimal comma/dot and ignore whitespace, including NBSP.
    raw = "".join(str(value if value is not None else "").split()).replace(chr(160), "")
    raw = raw.replace(",", ".")
    if not raw:
        return ""
    try:
        number = Decimal(raw)
        if not number.is_finite():
            return ""
        if number == 0:
            return "0"
        normalized = format(number.normalize(), "f")
        return normalized.rstrip("0").rstrip(".") if "." in normalized else normalized
    except (InvalidOperation, ValueError):
        return ""


def validate_key(key):
    if not isinstance(key, dict):
        raise ValueError("Kalit JSON obyekt bo‘lishi kerak.")
    required = {str(i) for i in range(1, 44)}
    missing = sorted(required - set(key), key=int)
    if missing:
        raise ValueError("Kalit yetishmaydi: " + ", ".join(missing))

    normalized = dict(key)
    for q in range(1, 33):
        value = str(normalized[str(q)]).strip().upper()
        if value not in {"A", "B", "C", "D"}:
            raise ValueError(f"{q}-savol javobi A, B, C yoki D bo‘lishi kerak.")
        normalized[str(q)] = value

    for q in range(33, 36):
        value = str(normalized[str(q)]).strip().upper()
        if value not in {"A", "B", "C", "D", "E", "F"}:
            raise ValueError(f"{q}-savol javobi A-F oralig‘ida bo‘lishi kerak.")
        normalized[str(q)] = value

    for q in range(36, 41):
        value = norm_num(normalized[str(q)])
        if not value:
            raise ValueError(f"{q}-savol kaliti haqiqiy son bo‘lishi kerak.")
        normalized[str(q)] = value

    for q, count in ((41, 3), (42, 4), (43, 3)):
        values = normalized[str(q)]
        if not isinstance(values, list) or len(values) != count:
            raise ValueError(f"{q}-savolda aynan {count} ta yozma band bo‘lishi kerak.")
        values = [norm_num(value) for value in values]
        if any(not value for value in values):
            raise ValueError(f"{q}-savolning barcha bandlari sonli javob bo‘lishi kerak.")
        normalized[str(q)] = values
    return normalized


def score(answers, key):
    key = validate_key(key)
    test_score = Decimal("0")
    correct = []

    for q in range(1, 41):
        got = str(answers.get(str(q), "")).strip().upper()
        expected = key[str(q)]
        is_correct = norm_num(got) == expected if 36 <= q <= 40 else got == expected
        if is_correct:
            correct.append(q)
            test_score += TEST_WEIGHTS[q]

    written_score = Decimal("0")
    written_correct = {}
    for q in (41, 42, 43):
        values = answers.get(str(q), [])
        if not isinstance(values, list):
            values = []
        expected_values = key[str(q)]
        flags = []
        correct_count = 0
        for index, expected in enumerate(expected_values):
            got = values[index] if index < len(values) else ""
            is_correct = norm_num(got) == expected
            flags.append(is_correct)
            if is_correct:
                correct_count += 1
                correct.append(f"{q}{chr(97 + index)}")
                if q == 41:
                    written_score += Decimal("10")
                elif q == 42:
                    written_score += Decimal("8.75")
        if q == 43:
            written_score += Decimal("10") * Decimal(correct_count) / Decimal("3")
        written_correct[str(q)] = flags

    final = (test_score + written_score) / Decimal("2")
    return {
        "test": test_score,
        "written": written_score,
        "final": final,
        "correct": correct,
        "written_correct": written_correct,
    }

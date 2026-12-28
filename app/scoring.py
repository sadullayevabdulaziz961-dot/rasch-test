from decimal import Decimal, InvalidOperation
import re

TEST_WEIGHTS = {**{i: Decimal('1') for i in range(1,11)}, **{i: Decimal('1.5') for i in range(11,21)}, **{i: Decimal('2') for i in range(21,36)}, **{i: Decimal('4') for i in range(36,41)}}
WRITTEN_WEIGHTS = {41: [Decimal('10')]*3, 42: [Decimal('8.75')]*4, 43: [Decimal(10)/Decimal(3)]*3}

def norm_num(value):
    s = str(value or '').strip().replace(' ', '').replace('\u00a0','').replace(',', '.')
    if not s: return ''
    try:
        n = Decimal(s)
        if not n.is_finite(): return ''
        out = format(n.normalize(), 'f')
        return out.rstrip('0').rstrip('.') if '.' in out else out
    except InvalidOperation:
        return ''

def score(answers, key):
    test_score = Decimal('0')
    correct = []
    for q in range(1, 41):
        got = str(answers.get(str(q), '')).strip().upper()
        expected = key[str(q)]
        ok = norm_num(got) == norm_num(expected) if 36 <= q <= 40 else got == str(expected).strip().upper()
        if ok:
            correct.append(q)
            test_score += TEST_WEIGHTS[q]
    written_score = Decimal('0')
    written_correct = {}
    for q in (41,42,43):
        vals = answers.get(str(q), [])
        exp = key[str(q)]
        flags=[]
        for i, expected in enumerate(exp):
            got = vals[i] if i < len(vals) else ''
            ok = norm_num(got) == norm_num(expected)
            flags.append(ok)
            if ok: written_score += WRITTEN_WEIGHTS[q][i]
        written_correct[str(q)] = flags
    final = (test_score + written_score) / Decimal('2')
    return {'test':test_score, 'written':written_score, 'final':final, 'correct':correct, 'written_correct':written_correct}

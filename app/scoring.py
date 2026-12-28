from decimal import Decimal, InvalidOperation
import re

TEST_WEIGHTS = {**{i: Decimal('1') for i in range(1,11)}, **{i: Decimal('1.5') for i in range(11,21)}, **{i: Decimal('2') for i in range(21,36)}, **{i: Decimal('4') for i in range(36,41)}}
WRITTEN_WEIGHTS = {41: [Decimal('10')]*3, 42: [Decimal('8.75')]*4, 43: [Decimal(10)/Decimal(3)]*3}

def norm_num(value):
    s = str(value if value is not None else '').strip().replace(' ', '').replace(chr(160),'').replace(',', '.')
    if not s: return ''
    try:
        n = Decimal(s)
        if not n.is_finite(): return ''
        out = format(n.normalize(), 'f')
        return out.rstrip('0').rstrip('.') if '.' in out else out
    except InvalidOperation:
        return ''

def validate_key(key):
    if not isinstance(key, dict):
        raise ValueError('Kalit JSON obyekt bo‘lishi kerak.')
    required = {str(i) for i in range(1,44)}
    missing = sorted(required - set(key), key=lambda x:int(x))
    if missing:
        raise ValueError('Kalit yetishmaydi: ' + ', '.join(missing))
    for q in range(1,33):
        v = str(key[str(q)]).strip().upper()
        if v not in {'A','B','C','D'}:
            raise ValueError(f'{q}-savol javobi A, B, C yoki D bo‘lishi kerak.')
        key[str(q)] = v
    for q in range(33,36):
        v = str(key[str(q)]).strip().upper()
        if v not in {'A','B','C','D','E','F'}:
            raise ValueError(f'{q}-savol javobi A-F oralig‘ida bo‘lishi kerak.')
        key[str(q)] = v
    for q in range(36,41):
        if not norm_num(key[str(q)]):
            raise ValueError(f'{q}-savol kaliti haqiqiy son bo‘lishi kerak.')
        key[str(q)] = norm_num(key[str(q)])
    for q,n in ((41,3),(42,4),(43,3)):
        vals=key[str(q)]
        if not isinstance(vals,list) or len(vals)!=n:
            raise ValueError(f'{q}-savolda aynan {n} ta yozma band bo‘lishi kerak.')
        if any(not norm_num(v) for v in vals):
            raise ValueError(f'{q}-savolning barcha bandlari sonli javob bo‘lishi kerak.')
        key[str(q)] = [norm_num(v) for v in vals]
    return key

def score(answers, key):
    key = validate_key(dict(key))
    test_score = Decimal('0')
    correct = []
    for q in range(1, 41):
        got = str(answers.get(str(q), '')).strip().upper()
        expected = key[str(q)]
        ok = norm_num(got) == expected if 36 <= q <= 40 else got == expected
        if ok:
            correct.append(q)
            test_score += TEST_WEIGHTS[q]
    written_score = Decimal('0')
    written_correct = {}
    for q in (41,42,43):
        vals = answers.get(str(q), [])
        if not isinstance(vals, list): vals=[]
        exp = key[str(q)]
        flags=[]
        q43_correct = 0
        for i, expected in enumerate(exp):
            got = vals[i] if i < len(vals) else ''
            ok = norm_num(got) == expected
            flags.append(ok)
            if ok:
                if q == 43: q43_correct += 1
                else: written_score += WRITTEN_WEIGHTS[q][i]
        if q == 43: written_score += Decimal('10') * Decimal(q43_correct) / Decimal('3')
        written_correct[str(q)] = flags
    final = (test_score + written_score) / Decimal('2')
    return {'test':test_score, 'written':written_score, 'final':final, 'correct':correct, 'written_correct':written_correct}

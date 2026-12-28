from decimal import Decimal
import pytest
from app.scoring import score, norm_num, validate_key

def sample_key():
    k={str(i):'A' for i in range(1,33)}
    k.update({str(i):'F' for i in range(33,36)})
    k.update({str(i):'0.5' for i in range(36,41)})
    k.update({'41':['2880','25','2240'],'42':['300','100','12.5','8'],'43':['918','6750','1755']})
    return k

def test_numeric_normalization():
    assert norm_num('0,500') == '0.5'
    assert norm_num(' 12.0 ') == '12'
    assert norm_num('NaN') == ''

def test_maximum_score_is_75():
    k=sample_key()
    a={str(i):k[str(i)] for i in range(1,41)}
    a.update({'41':k['41'][:],'42':k['42'][:],'43':k['43'][:]})
    r=score(a,k)
    assert r['test']==Decimal('75')
    assert r['written']==Decimal('75')
    assert r['final']==Decimal('75')

def test_missing_written_answer_gets_zero_for_subpart():
    k=sample_key()
    a={str(i):k[str(i)] for i in range(1,41)}
    a.update({'41':['2880','','2240'],'42':k['42'][:],'43':k['43'][:]})
    r=score(a,k)
    assert r['written']==Decimal('65')

def test_wrong_numeric_is_not_accepted():
    k=sample_key()
    k['36']='abc'
    with pytest.raises(ValueError):
        validate_key(k)

def test_incomplete_key_rejected():
    k=sample_key()
    del k['43']
    with pytest.raises(ValueError):
        validate_key(k)

def test_whitespace_and_negative_zero_normalization():
    assert norm_num(" 1\t2.000 ") == "12"
    assert norm_num("-0,000") == "0"


def test_all_blank_answers_score_zero():
    key = sample_key()
    result = score({}, key)
    assert result["test"] == Decimal("0")
    assert result["written"] == Decimal("0")
    assert result["final"] == Decimal("0")
    assert result["correct"] == []


def test_decimal_comma_and_dot_are_equivalent():
    key = sample_key()
    answers = {"36": "0,500", "37": "0.5"}
    result = score(answers, key)
    assert result["correct"] == [36, 37]


def test_partial_credit_for_q43():
    key = sample_key()
    answers = {"43": ["918", "", "1755"]}
    result = score(answers, key)
    assert result["written"] == Decimal("20") / Decimal("3")

def test_written_subparts_are_in_correct_item_feedback():
    key = sample_key()
    result = score({"41": ["2880", "", "2240"], "43": ["918", "6750", ""]}, key)
    assert result["correct"] == ["41a", "41c", "43a", "43b"]
    assert len(result["correct"]) == 4


def test_maximum_correct_item_count_includes_written_parts():
    key = sample_key()
    answers = {str(i): key[str(i)] for i in range(1, 41)}
    answers.update({"41": key["41"][:], "42": key["42"][:], "43": key["43"][:]})
    result = score(answers, key)
    assert len(result["correct"]) == 50

"""Cohort-calibrated dichotomous Rasch scoring for the biology mock test.

The 40 multiple-choice/numeric items and 10 written-response subitems form
one 50-item dichotomous Rasch scale. Each response is 0/1. Written subitems
retain their agreed section weights when expected scores are converted.
"""
from __future__ import annotations

import math
from decimal import Decimal, ROUND_HALF_UP

from app.scoring import norm_num, validate_key

TEST_MAX = 90.0
WRITTEN_MAX = 75.0
TEST_ITEMS = 40
WRITTEN_WEIGHTS = (
    [10.0] * 3
    + [8.75] * 4
    + [(10.0 / 3.0)] * 3
)
THETA_PRIOR_SD = 3.0
ITEM_PRIOR_SD = 2.5


def _logistic(value: float) -> float:
    if value >= 0:
        z = math.exp(-min(value, 40.0))
        return 1.0 / (1.0 + z)
    z = math.exp(max(value, -40.0))
    return z / (1.0 + z)


def _validate_matrix(responses: list[list[int]]) -> tuple[int, int]:
    if not responses:
        raise ValueError("Rasch kalibrlashi uchun kamida bitta javob kerak.")
    item_count = len(responses[0])
    if item_count == 0 or any(len(row) != item_count for row in responses):
        raise ValueError("Javoblar matritsasi bir xil uzunlikda bo‘lishi kerak.")
    if any(value not in (0, 1) for row in responses for value in row):
        raise ValueError("Rasch modeli javoblari faqat 0 yoki 1 bo‘lishi kerak.")
    return len(responses), item_count


def fit_rasch(
    responses: list[list[int]],
    max_iter: int = 250,
    tolerance: float = 1e-7,
) -> dict:
    """Estimate item difficulties and person abilities with regularized JML."""
    person_count, item_count = _validate_matrix(responses)
    theta_var = THETA_PRIOR_SD ** 2
    item_var = ITEM_PRIOR_SD ** 2

    item_totals = [sum(row[j] for row in responses) for j in range(item_count)]
    difficulties = [
        math.log((person_count - total + 0.5) / (total + 0.5))
        for total in item_totals
    ]
    abilities = []
    for row in responses:
        total = sum(row)
        abilities.append(math.log((total + 0.5) / (item_count - total + 0.5)))

    iterations = 0
    converged = False
    for iterations in range(1, max_iter + 1):
        largest_change = 0.0

        for n, row in enumerate(responses):
            gradient = -abilities[n] / theta_var
            information = 1.0 / theta_var
            for j, observed in enumerate(row):
                probability = _logistic(abilities[n] - difficulties[j])
                gradient += observed - probability
                information += probability * (1.0 - probability)
            step = gradient / information
            updated = max(-8.0, min(8.0, abilities[n] + step))
            largest_change = max(largest_change, abs(updated - abilities[n]))
            abilities[n] = updated

        for j in range(item_count):
            gradient = -difficulties[j] / item_var
            information = 1.0 / item_var
            for n, row in enumerate(responses):
                probability = _logistic(abilities[n] - difficulties[j])
                gradient += probability - row[j]
                information += probability * (1.0 - probability)
            step = gradient / information
            updated = max(-8.0, min(8.0, difficulties[j] + step))
            largest_change = max(largest_change, abs(updated - difficulties[j]))
            difficulties[j] = updated

        if largest_change < tolerance:
            converged = True
            break

    return {
        "abilities": abilities,
        "difficulties": difficulties,
        "iterations": iterations,
        "converged": converged,
        "respondents": person_count,
        "items": item_count,
    }


def _expected_score(theta: float, difficulties: list[float], weights: list[float]) -> float:
    return sum(
        weight * _logistic(theta - difficulty)
        for difficulty, weight in zip(difficulties, weights)
    )


def _binary_responses(answers: dict, key: dict) -> tuple[list[int], list[int], list[str], dict]:
    test = []
    written = []
    correct = []
    written_correct = {}

    for question in range(1, 41):
        received = str(answers.get(str(question), "")).strip().upper()
        expected = key[str(question)]
        is_correct = norm_num(received) == expected if question >= 36 else received == expected
        test.append(1 if is_correct else 0)
        if is_correct:
            correct.append(question)

    for question in (41, 42, 43):
        received_values = answers.get(str(question), [])
        if not isinstance(received_values, list):
            received_values = []
        flags = []
        expected_values = key[str(question)]
        for index, expected in enumerate(expected_values):
            received = received_values[index] if index < len(received_values) else ""
            is_correct = norm_num(received) == expected
            written.append(1 if is_correct else 0)
            flags.append(is_correct)
            if is_correct:
                correct.append(f"{question}{chr(97 + index)}")
        written_correct[str(question)] = flags

    return test, written, correct, written_correct


def score_rasch_cohort(submissions: list[dict], answer_key: dict) -> tuple[dict, dict]:
    """Score a cohort on one 50-item dichotomous Rasch scale."""
    key = validate_key(answer_key)
    if not submissions:
        raise ValueError("Baholash uchun topshirilgan javoblar topilmadi.")

    extracted = []
    response_matrix = []
    for row in submissions:
        answers = row.get("answers") or {}
        test, written, correct, written_correct = _binary_responses(answers, key)
        extracted.append((row["user_id"], correct, written_correct))
        response_matrix.append(test + written)

    fitted = fit_rasch(response_matrix)
    test_difficulties = fitted["difficulties"][:TEST_ITEMS]
    written_difficulties = fitted["difficulties"][TEST_ITEMS:]
    results = {}

    for index, (uid, correct, written_correct) in enumerate(extracted):
        theta = fitted["abilities"][index]
        test_score = (
            _expected_score(theta, test_difficulties, [1.0] * TEST_ITEMS)
            * TEST_MAX / TEST_ITEMS
        )
        written_score = _expected_score(theta, written_difficulties, WRITTEN_WEIGHTS)
        test_score = max(0.0, min(TEST_MAX, test_score))
        written_score = max(0.0, min(WRITTEN_MAX, written_score))
        final_score = (test_score + written_score) / 2.0

        def rounded(value: float) -> str:
            return str(Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))

        results[uid] = {
            "test": rounded(test_score),
            "written": rounded(written_score),
            "final": rounded(final_score),
            "correct": correct,
            "written_correct": written_correct,
            "scoring_method": "rasch_jml_map",
        }

    diagnostics = {
        "respondents": len(submissions),
        "items": fitted["items"],
        "iterations": fitted["iterations"],
        "converged": fitted["converged"],
        "method": "regularized_joint_maximum_likelihood_and_person_MAP",
        "test_difficulties": test_difficulties,
        "written_difficulties": written_difficulties,
    }
    return results, diagnostics

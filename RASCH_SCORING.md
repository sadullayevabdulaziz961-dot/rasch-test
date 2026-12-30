# Rasch scoring v1

This branch introduces a cohort-calibrated, dichotomous Rasch scorer. It is intentionally isolated from the currently deployed branch.

## Response units

There are 50 binary response units:

- Questions 1–40: one 0/1 response per question.
- Question 41: three 0/1 subparts.
- Question 42: four 0/1 subparts.
- Question 43: three 0/1 subparts.

A blank or incorrect answer is 0. A correct answer is 1. The written section does not award partial credit within a subpart.

## Model

All 50 response units share one person ability parameter:

    P(X_ni = 1 | theta_n, b_i) = logistic(theta_n - b_i)
    logistic(z) = 1 / (1 + exp(-z))

The scorer estimates person abilities and item difficulties using an alternating, regularized joint maximum-likelihood procedure. Gaussian regularization keeps estimates finite for perfect and zero-score response patterns. The item difficulty parameters are estimated from the cohort for the test being exported; they are not BMBA-supplied calibration parameters.

## Section score conversion

For the test section:

    T_n = (90 / 40) * sum(i=1..40) logistic(theta_n - b_i)

For written subparts, the weights sum to 75:

- Three Q41 subparts: 10 points each.
- Four Q42 subparts: 8.75 points each.
- Three Q43 subparts: 10/3 points each.

    Y_n = sum(j=1..10) weight_j * logistic(theta_n - b_j)

Final score:

    S_n = (T_n + Y_n) / 2

The maximum section scores are 90 and 75; the maximum final score is 82.5.

## Workflow

1. Submissions are stored as usual while the test is active.
2. The admin closes the test with /finish CODE.
3. The admin runs /export CODE. The bot loads all submitted answers, calibrates the 50-item Rasch model for that cohort, writes the resulting scores to the database, then builds the ranking PDF.
4. Export is refused while the test is active so calibration cannot run against an incomplete response cohort.

## Limitations

- This is not an exact reproduction of BMBA's proprietary calibration or score-conversion procedure. Exact replication would require official item parameters and the official conversion table or calibration data.
- Cohort-based calibration quality depends on cohort size, ability spread, item fit, and the Rasch model assumptions. Very small or unrepresentative cohorts can produce unstable item difficulties.
- The model assumes the 50 binary response units measure one dominant underlying ability. This should be evaluated with real response data.
- The regularized JML/MAP implementation is a practical first version and should be validated against independent reference calculations before production use.

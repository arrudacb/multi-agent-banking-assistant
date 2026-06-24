import pytest

from src.tools.score import calculate_score


@pytest.mark.unit
def test_score_formula_high_income():
    score = calculate_score(
        renda_mensal=10000,
        tipo_emprego="formal",
        despesas=2000,
        num_dependentes=0,
        tem_dividas=False,
    )
    assert 600 <= score <= 700


@pytest.mark.unit
def test_score_formula_unemployed_with_debts():
    score = calculate_score(
        renda_mensal=1000,
        tipo_emprego="desempregado",
        despesas=800,
        num_dependentes=3,
        tem_dividas=True,
    )
    assert 0 <= score <= 200


@pytest.mark.unit
def test_score_clamped_to_range():
    score = calculate_score(
        renda_mensal=100000,
        tipo_emprego="formal",
        despesas=100,
        num_dependentes=0,
        tem_dividas=False,
    )
    assert score == 1000

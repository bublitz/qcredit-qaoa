import math
import sys
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from qcredit_model import (  # noqa: E402
    BASE_POLICY,
    DEFAULT_CUSTOMERS,
    best_feasible_portfolio,
    enumerate_portfolios,
    evaluate_portfolio,
    run_sensitivity_analysis,
)


def test_exact_enumeration_covers_all_64_portfolios():
    portfolios = enumerate_portfolios()
    assert len(portfolios) == 2 ** len(DEFAULT_CUSTOMERS) == 64
    assert len({p.bitstring for p in portfolios}) == 64
    costs = [p.original_cost for p in portfolios]
    assert costs == sorted(costs)


def test_best_feasible_portfolio_matches_notebook_and_readme_reference():
    best = best_feasible_portfolio()
    assert best.bitstring == "011100"
    assert best.total_credit == 9000.0
    assert best.expected_return == 2550.0
    assert best.expected_risk == 1090.0
    assert math.isclose(best.net_value, 2114.0)
    assert best.feasible is True
    assert best.budget_violation == 0.0
    assert best.risk_violation == 0.0
    assert math.isclose(best.original_cost, -2114.0)


def test_infeasible_portfolio_applies_quadratic_penalties():
    # Selecting all 6 customers violates both budget (17200 > 9500) and risk (2080 > 1250)
    ev = evaluate_portfolio([1, 1, 1, 1, 1, 1])
    assert ev.feasible is False
    assert ev.budget_violation == 17200.0 - BASE_POLICY.budget_limit
    assert ev.risk_violation == 2080.0 - BASE_POLICY.risk_limit
    assert ev.original_cost > -ev.net_value


def test_cost_normalization_and_input_validation():
    ev = evaluate_portfolio([0, 1, 1, 1, 0, 0], normalize_cost=True, normalization_scale=1000.0)
    assert math.isclose(ev.cost, -2.114)

    with pytest.raises(ValueError, match="Expected 6"):
        evaluate_portfolio([1, 0, 1])

    with pytest.raises(ValueError, match="binary"):
        evaluate_portfolio([0, 1, 2, 0, 0, 0])

    with pytest.raises(ValueError, match="strictly positive"):
        evaluate_portfolio([0, 1, 1, 1, 0, 0], normalize_cost=True, normalization_scale=0.0)


def test_sensitivity_scenarios_reflect_risk_appetite():
    results = run_sensitivity_analysis()
    assert set(results.keys()) == {"conservative", "base", "aggressive"}
    assert results["aggressive"].net_value > results["base"].net_value
    assert results["base"].net_value > results["conservative"].net_value

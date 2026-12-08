"""Pure classical reference model for QCredit (QAOA credit-portfolio optimization).

Mirrors the exact formulation from `QCredit_QAOA.ipynb` so the business objective,
constraint penalties, exact enumeration, and sensitivity scenarios can be tested
and reused independently of Jupyter/Colab.
"""

from __future__ import annotations

from dataclasses import dataclass
import itertools
from typing import Dict, List, Sequence, Tuple


@dataclass(frozen=True)
class Customer:
    id: str
    credit_limit: float
    expected_return: float
    expected_risk: float
    segment: str


@dataclass(frozen=True)
class CreditPolicy:
    budget_limit: float
    risk_limit: float
    risk_aversion_weight: float
    budget_penalty_weight: float
    risk_penalty_weight: float


@dataclass(frozen=True)
class PortfolioEvaluation:
    bitstring: str
    total_credit: float
    expected_return: float
    expected_risk: float
    net_value: float
    budget_violation: float
    risk_violation: float
    feasible: bool
    cost: float
    original_cost: float


DEFAULT_CUSTOMERS: Tuple[Customer, ...] = (
    Customer("C1", 3500.0, 980.0, 420.0, "A"),
    Customer("C2", 2200.0, 610.0, 260.0, "B"),
    Customer("C3", 5000.0, 1420.0, 620.0, "A"),
    Customer("C4", 1800.0, 520.0, 210.0, "C"),
    Customer("C5", 3100.0, 870.0, 390.0, "B"),
    Customer("C6", 1600.0, 430.0, 180.0, "C"),
)

BASE_POLICY = CreditPolicy(
    budget_limit=9500.0,
    risk_limit=1250.0,
    risk_aversion_weight=0.40,
    budget_penalty_weight=0.020,
    risk_penalty_weight=0.120,
)

POLICY_SCENARIOS: Dict[str, CreditPolicy] = {
    "conservative": CreditPolicy(
        budget_limit=8500.0,
        risk_limit=950.0,
        risk_aversion_weight=0.80,
        budget_penalty_weight=0.030,
        risk_penalty_weight=0.200,
    ),
    "base": BASE_POLICY,
    "aggressive": CreditPolicy(
        budget_limit=11000.0,
        risk_limit=1600.0,
        risk_aversion_weight=0.15,
        budget_penalty_weight=0.010,
        risk_penalty_weight=0.060,
    ),
}


def evaluate_portfolio(
    decisions: Sequence[int],
    customers: Sequence[Customer] = DEFAULT_CUSTOMERS,
    policy: CreditPolicy = BASE_POLICY,
    *,
    normalize_cost: bool = False,
    normalization_scale: float = 1.0,
) -> PortfolioEvaluation:
    """Evaluate a binary portfolio selection vector against return, risk, and penalties."""
    if len(decisions) != len(customers):
        raise ValueError(
            f"Expected {len(customers)} binary decisions, got {len(decisions)}"
        )
    if any(d not in (0, 1) for d in decisions):
        raise ValueError("All portfolio decisions must be binary (0 or 1)")
    if normalize_cost and normalization_scale <= 0.0:
        raise ValueError("normalization_scale must be strictly positive")

    total_credit = sum(c.credit_limit for d, c in zip(decisions, customers) if d == 1)
    expected_return = sum(c.expected_return for d, c in zip(decisions, customers) if d == 1)
    expected_risk = sum(c.expected_risk for d, c in zip(decisions, customers) if d == 1)
    net_value = expected_return - policy.risk_aversion_weight * expected_risk

    budget_violation = max(0.0, total_credit - policy.budget_limit)
    risk_violation = max(0.0, expected_risk - policy.risk_limit)

    original_cost = (
        -net_value
        + policy.budget_penalty_weight * (budget_violation**2)
        + policy.risk_penalty_weight * (risk_violation**2)
    )
    cost = original_cost / normalization_scale if normalize_cost else original_cost

    return PortfolioEvaluation(
        bitstring="".join(str(d) for d in decisions),
        total_credit=float(total_credit),
        expected_return=float(expected_return),
        expected_risk=float(expected_risk),
        net_value=float(net_value),
        budget_violation=float(budget_violation),
        risk_violation=float(risk_violation),
        feasible=(budget_violation == 0.0 and risk_violation == 0.0),
        cost=float(cost),
        original_cost=float(original_cost),
    )


def enumerate_portfolios(
    customers: Sequence[Customer] = DEFAULT_CUSTOMERS,
    policy: CreditPolicy = BASE_POLICY,
) -> List[PortfolioEvaluation]:
    """Exhaustively evaluate all 2^n portfolios ordered by ascending cost."""
    evaluations = [
        evaluate_portfolio(bits, customers=customers, policy=policy)
        for bits in itertools.product((0, 1), repeat=len(customers))
    ]
    evaluations.sort(key=lambda ev: (ev.original_cost, ev.bitstring))
    return evaluations


def best_feasible_portfolio(
    customers: Sequence[Customer] = DEFAULT_CUSTOMERS,
    policy: CreditPolicy = BASE_POLICY,
) -> PortfolioEvaluation:
    """Return the minimum-cost feasible portfolio from exact enumeration."""
    for ev in enumerate_portfolios(customers=customers, policy=policy):
        if ev.feasible:
            return ev
    raise ValueError("No feasible portfolio exists under the provided policy")


def run_sensitivity_analysis(
    customers: Sequence[Customer] = DEFAULT_CUSTOMERS,
    scenarios: Dict[str, CreditPolicy] | None = None,
) -> Dict[str, PortfolioEvaluation]:
    """Return the lowest-cost portfolio for each credit-policy scenario."""
    active_scenarios = scenarios if scenarios is not None else POLICY_SCENARIOS
    return {
        name: enumerate_portfolios(customers=customers, policy=policy)[0]
        for name, policy in active_scenarios.items()
    }

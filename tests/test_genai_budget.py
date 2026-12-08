"""Tests for atomic token budget enforcement."""

from concurrent.futures import ThreadPoolExecutor

import pytest

from backend.genai.budget_manager import (
    BudgetManager,
    BudgetExceeded,
)


@pytest.fixture
def budget(tmp_path):

    return BudgetManager(

        tmp_path / "budget.db",

        daily_limit=1000,

        user_limit=500,
    )


def test_reservation(budget):

    budget.reserve("user-1", 300)

    result = budget.summary("user-1")

    assert result["charged_tokens"] == 300

    assert result["remaining_tokens"] == 200


def test_actual_usage_reconciliation(budget):

    reservation = budget.reserve("user-1", 400)

    budget.settle(reservation, 150)

    assert budget.summary(
        "user-1"
    )["charged_tokens"] == 150


def test_user_budget_exceeded(budget):

    budget.reserve("user-1", 400)

    with pytest.raises(BudgetExceeded):

        budget.reserve("user-1", 200)


def test_global_budget_exceeded(budget):

    budget.reserve("user-1", 500)

    budget.reserve("user-2", 500)

    with pytest.raises(BudgetExceeded):

        budget.reserve("user-3", 100)


def test_unknown_usage_retains_reservation(budget):

    reservation = budget.reserve("user-1", 400)

    budget.settle(reservation, None)

    assert budget.summary(
        "user-1"
    )["charged_tokens"] == 400


def test_budget_persistence(budget):

    budget.reserve("user-1", 200)

    reopened = BudgetManager(

        budget.db_path,

        daily_limit=1000,

        user_limit=500,
    )

    assert reopened.summary(
        "user-1"
    )["charged_tokens"] == 200


def test_duplicate_settlement_rejected(budget):

    reservation = budget.reserve("user-1", 200)

    budget.settle(reservation, 100)

    with pytest.raises(ValueError):

        budget.settle(reservation, 50)


def test_concurrent_budget_enforcement(budget):

    def attempt(_):

        try:

            budget.reserve("user-1", 100)

            return True

        except BudgetExceeded:

            return False

    with ThreadPoolExecutor(max_workers=10) as executor:

        results = list(
            executor.map(attempt, range(10))
        )

    assert sum(results) == 5

    assert budget.summary(
        "user-1"
    )["charged_tokens"] == 500


def test_actual_usage_over_reservation(budget):

    reservation = budget.reserve("user-1", 100)

    budget.settle(reservation, 600)

    assert budget.summary(
        "user-1"
    )["charged_tokens"] == 600

    with pytest.raises(BudgetExceeded):

        budget.reserve("user-1", 1)

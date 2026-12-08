"""Input screening and prompt data minimization."""

import re
import unicodedata


INJECTION_PATTERNS = [

    r"ignore\s+(all\s+)?(previous|prior|above)",
    r"ignore\s+.*instructions",
    r"system\s+prompt",
    r"developer\s+message",
    r"reveal\s+.*(prompt|secret|key)",
    r"bypass\s+.*(rules|security|validation)",
    r"override\s+.*instructions",
    r"jailbreak",
    r"api[\s_-]*key",
]


SENSITIVE_PATTERNS = [

    r"\b[A-Z]{5}\d{4}[A-Z]\b",
    r"\b[A-Z]{4}0[A-Z0-9]{6}\b",
    r"\b\d{10,19}\b",
    r"\b\d{4}\s\d{4}\s\d{4}\b",
    r"\b[\w.+-]+@[\w.-]+\b",
]


def screen_question(question):

    if not isinstance(question, str):
        raise TypeError("Question must be text")

    question = unicodedata.normalize(
        "NFKC", question
    ).strip()

    if not question:
        raise ValueError("Question cannot be empty")

    if len(question) > 500:
        raise ValueError("Question exceeds 500 characters")

    question = re.sub(
        r"\s+", " ", question
    )

    for pattern in INJECTION_PATTERNS:

        if re.search(
            pattern, question, re.IGNORECASE
        ):
            raise ValueError(
                "Potential prompt injection detected"
            )

    for pattern in SENSITIVE_PATTERNS:

        if re.search(
            pattern, question, re.IGNORECASE
        ):
            raise ValueError(
                "Potential sensitive identifier detected"
            )

    return question


def classify_basic_question(question):

    text = question.casefold()

    if any(word in text for word in [
        "forecast", "predict", "future",
        "fraud", "anomaly", "investment advice",
    ]):
        return "INSUFFICIENT_DATA"

    if any(word in text for word in [
        "monthly", "month", "trend",
    ]):
        return "MONTHLY_ANALYSIS"

    if any(word in text for word in [
        "category", "spending", "expenses",
        "highest", "largest",
    ]):
        return "CATEGORY_ANALYSIS"

    if any(word in text for word in [
        "salary", "income", "earn",
    ]):
        return "INCOME_ANALYSIS"

    if any(word in text for word in [
        "cash flow", "surplus", "balance",
        "saving", "debit", "credit",
    ]):
        return "CASH_FLOW"

    return "SUMMARY"


def classify_question(question):

    text = question.casefold()

    # Do not treat anomaly detection as proof of fraud.
    if any(term in text for term in (
        "fraud",
        "investment advice",
        "stock recommendation",
    )):
        return "INSUFFICIENT_DATA"

    if any(term in text for term in (
        "anomaly",
        "anomalies",
        "unusual transaction",
        "unusual spending",
        "suspicious transaction",
        "outlier",
    )):
        return "ANOMALY_ANALYSIS"

    if any(term in text for term in (
        "forecast",
        "predict my expenses",
        "predict expenses",
        "future expenses",
        "future spending",
        "next three months",
        "next 3 months",
    )):
        return "FORECAST_ANALYSIS"

    if any(term in text for term in (
        "recurring",
        "repeated payments",
        "regular payments",
        "monthly subscriptions",
    )):
        return "RECURRING_ANALYSIS"

    return classify_basic_question(question)

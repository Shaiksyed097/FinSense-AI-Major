"""Centralized REST API communication for FinSense AI."""

import requests

from frontend.config import (
    API_BASE_URL,
    API_TIMEOUT,
    UPLOAD_TIMEOUT,
    AI_TIMEOUT,
)


class APIError(Exception):

    def __init__(
        self,
        message,
        status_code=None,
        request_id=None,
    ):

        super().__init__(message)

        self.status_code = status_code

        self.request_id = request_id


class APIClient:

    def __init__(self, token=None):

        self.base_url = API_BASE_URL

        self.token = token

    def request(
        self,
        method,
        path,
        *,
        timeout=API_TIMEOUT,
        **kwargs,
    ):

        headers = {
            "Accept": "application/json"
        }

        if self.token:

            headers["Authorization"] = (
                f"Bearer {self.token}"
            )

        try:

            response = requests.request(
                method,
                f"{self.base_url}{path}",
                headers=headers,
                timeout=timeout,
                allow_redirects=False,
                **kwargs,
            )

        except requests.Timeout:

            raise APIError(
                "The server took too long to respond."
            ) from None

        except requests.ConnectionError:

            raise APIError(
                "Cannot connect to the FinSense backend."
            ) from None

        except requests.RequestException:

            raise APIError(
                "Unable to complete the API request."
            ) from None

        try:

            payload = response.json()

        except ValueError:

            raise APIError(
                "The server returned an invalid response.",
                response.status_code,
                response.headers.get("X-Request-ID"),
            ) from None

        if not 200 <= response.status_code < 300:

            message = "The request could not be completed."

            if isinstance(payload, dict):

                error = payload.get("error")

                if isinstance(error, dict):

                    message = error.get(
                        "message", message
                    )

                elif isinstance(
                    payload.get("detail"), str
                ):

                    message = payload["detail"]

            raise APIError(
                message,
                response.status_code,
                response.headers.get("X-Request-ID"),
            )

        return payload

    # System endpoints

    def health(self):

        return self.request("GET", "/health")

    def categories(self):

        return self.request("GET", "/categories")

    def models(self):

        return self.request("GET", "/models")

    # Authentication

    def register(self, email, full_name, password):

        return self.request(
            "POST",
            "/auth/register",
            json={
                "email": email,
                "full_name": full_name,
                "password": password,
            },
        )

    def login(self, email, password):

        return self.request(
            "POST",
            "/auth/login",
            json={
                "email": email,
                "password": password,
            },
        )

    def me(self):

        return self.request("GET", "/auth/me")

    # Accounts

    def accounts(self):

        return self.request("GET", "/accounts")

    def create_account(
        self,
        name,
        account_type="SAVINGS",
    ):

        return self.request(
            "POST",
            "/accounts",
            json={
                "name": name,
                "account_type": account_type,
                "currency": "INR",
            },
        )

    def account(self, account_id):

        return self.request(
            "GET",
            f"/accounts/{account_id}",
        )

    def deactivate_account(self, account_id):

        return self.request(
            "PATCH",
            f"/accounts/{account_id}/deactivate",
        )

    # Statements

    def statements(self, account_id):

        return self.request(
            "GET",
            f"/accounts/{account_id}/statements",
        )

    def upload_statement(
        self,
        account_id,
        filename,
        content,
        mode="svm",
    ):

        return self.request(
            "POST",
            f"/accounts/{account_id}/statements",
            files={
                "file": (
                    filename,
                    content,
                    "application/octet-stream",
                )
            },
            data={"mode": mode},
            timeout=UPLOAD_TIMEOUT,
        )

    # Transactions

    def transactions(
        self,
        account_id,
        offset=0,
        limit=50,
        category=None,
        classification_status=None,
    ):

        params = {
            "offset": offset,
            "limit": limit,
        }

        if category:

            params["category"] = category

        if classification_status:

            params["classification_status"] = (
                classification_status
            )

        return self.request(
            "GET",
            f"/accounts/{account_id}/transactions",
            params=params,
        )

    def transaction(self, transaction_id):

        return self.request(
            "GET",
            f"/transactions/{transaction_id}",
        )

    def review_transaction(
        self,
        transaction_id,
        category,
        reason,
    ):

        return self.request(
            "PATCH",
            f"/transactions/{transaction_id}/review",
            json={
                "category": category,
                "reason": reason,
            },
        )

    def review_history(self, transaction_id):

        return self.request(
            "GET",
            f"/transactions/{transaction_id}/reviews",
        )

    # Centralized spelling correction

    def spellcheck(
        self,
        text,
        mode="financial",
        allow_external=False,
    ):

        return self.request(
            "POST",
            "/nlp/spellcheck",
            json={
                "text": text,
                "mode": mode,
                "allow_external": allow_external,
            },
            timeout=AI_TIMEOUT,
        )

    # NLP laboratory

    def preprocess(self, text, payment_note=None):

        return self.request(
            "POST",
            "/nlp/preprocess",
            json={
                "transaction_text": text,
                "payment_note": payment_note,
            },
        )

    def predict(self, text, mode="svm", payment_note=None):

        return self.request(
            "POST",
            "/nlp/predict",
            json={
                "transaction_text": text,
                "payment_note": payment_note,
                "mode": mode,
            },
            timeout=AI_TIMEOUT,
        )

    def explain(self, text, top_k=10, payment_note=None):

        return self.request(
            "POST",
            "/nlp/explain",
            json={
                "transaction_text": text,
                "payment_note": payment_note,
                "top_k": top_k,
            },
        )

    # Financial intelligence

    def summary(
        self,
        account_id,
        start_date=None,
        end_date=None,
    ):

        params = {}

        if start_date:

            params["start_date"] = str(start_date)

        if end_date:

            params["end_date"] = str(end_date)

        return self.request(
            "GET",
            f"/accounts/{account_id}/analytics/summary",
            params=params,
        )

    def anomalies(self, account_id, recent_months=3):

        return self.request(
            "GET",
            f"/accounts/{account_id}/analytics/anomalies",
            params={"recent_months": recent_months},
            timeout=AI_TIMEOUT,
        )

    def recurring(self, account_id):

        return self.request(
            "GET",
            f"/accounts/{account_id}/analytics/recurring",
        )

    def forecast(self, account_id, horizon=3):

        return self.request(
            "GET",
            f"/accounts/{account_id}/analytics/forecast",
            params={"horizon": horizon},
        )

    # Generative AI

    def assistant(
        self,
        account_id,
        question,
        allow_external=False,
    ):

        return self.request(
            "POST",
            f"/accounts/{account_id}/assistant",
            json={
                "question": question,
                "allow_external": allow_external,
            },
            timeout=AI_TIMEOUT,
        )

    def usage(self):

        return self.request(
            "GET",
            "/assistant/usage",
        )

    # Administration

    def admin_usage(self):

        return self.request("GET", "/admin/usage")

    def admin_budget(self):

        return self.request("GET", "/admin/budget")

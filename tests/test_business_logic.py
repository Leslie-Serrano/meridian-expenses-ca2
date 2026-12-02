import sqlite3

import pytest


def authenticate_staff(client):
    """Prepare an authenticated staff session."""

    import secrets

    csrf_token = secrets.token_hex(32)

    with client.session_transaction() as session:
        session["uid"] = 1
        session["name"] = "Jane Doe"
        session["role"] = "staff"
        session["csrf_token"] = csrf_token

    return csrf_token


def count_claims():
    """Count claims in the isolated test database."""

    import app as meridian

    with sqlite3.connect(meridian.DB) as connection:
        return connection.execute(
            "SELECT COUNT(*) FROM claims"
        ).fetchone()[0]


@pytest.mark.parametrize(
    "amount",
    ["0", "-50", "100001", "abc", "NaN", "inf"]
)
def test_invalid_expense_amount_is_rejected(client, amount):
    """CWE-20: Reject invalid expense amounts."""

    csrf_token = authenticate_staff(client)

    before = count_claims()

    response = client.post(
        "/claim/new",
        data={
            "merchant": "Security Test Merchant",
            "amount": amount,
            "note": "Automated validation test",
            "csrf_token": csrf_token
        }
    )

    after = count_claims()

    assert response.status_code == 400
    assert after == before


@pytest.mark.parametrize(
    "amount",
    ["25.50", "100000"]
)
def test_valid_expense_amount_is_accepted(client, amount):
    """Verify that legitimate expense amounts are accepted."""

    csrf_token = authenticate_staff(client)

    before = count_claims()

    response = client.post(
        "/claim/new",
        data={
            "merchant": "Security Test Merchant",
            "amount": amount,
            "note": "Automated validation test",
            "csrf_token": csrf_token
        }
    )

    after = count_claims()

    assert response.status_code == 302
    assert after == before + 1
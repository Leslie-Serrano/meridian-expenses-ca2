def authenticate_user(client, user_id, name, role):
    """Configure an authenticated test session."""
    with client.session_transaction() as session:
        session["uid"] = user_id
        session["name"] = name
        session["role"] = role


def test_staff_cannot_access_another_users_claim(client):
    """CWE-639: Prevent horizontal privilege escalation."""

    authenticate_user(client, 1, "Jane Doe", "staff")

    # Verify that the user can access their own claim
    own_claim = client.get("/claim/1")

    assert own_claim.status_code == 200
    assert b"Dublin Coach" in own_claim.data

    # Verify that another user's claim is protected
    other_claim = client.get("/claim/3")

    assert other_claim.status_code == 404
    assert b"Tesco" not in other_claim.data
    assert b"Team lunch" not in other_claim.data


def test_staff_cannot_export_expenses(client):
    """CWE-862: Prevent unauthorised financial exports."""

    authenticate_user(client, 1, "Jane Doe", "staff")

    response = client.get("/export?month=2026-09")

    assert response.status_code == 403
    assert b"Tesco" not in response.data
    assert b"Team lunch" not in response.data
    assert "attachment" not in response.headers.get(
        "Content-Disposition", ""
    )


def test_finance_can_export_expenses(client):
    """Verify that authorised financial access remains functional."""

    authenticate_user(client, 3, "Ada Chen", "finance")

    response = client.get("/export?month=2026-09")

    assert response.status_code == 200
    assert response.mimetype == "text/csv"
    assert b"Tesco" in response.data
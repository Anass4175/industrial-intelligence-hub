"""Integration test for the configured PostgreSQL connection."""

from src.database import check_database_connection


def test_database_connection_uses_iih_app_on_iih() -> None:
    """The configured application credentials connect to the IIH database."""
    database_info = check_database_connection()

    assert database_info["current_user"] == "iih_app"
    assert database_info["current_database"] == "iih"

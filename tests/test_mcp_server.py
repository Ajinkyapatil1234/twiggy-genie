import pytest

from app.mcp import server


def test_mcp_get_menu_caps_limit_at_eight(monkeypatch):
    captured = {}

    class FakeDB:
        def close(self):
            pass

    def fake_get_restaurant_menu(**kwargs):
        captured.update(kwargs)
        return {"total_dishes": 25, "returned_dishes": 8, "dishes": []}

    monkeypatch.setattr(server, "get_mcp_user", lambda: None)
    monkeypatch.setattr(server, "SessionLocal", FakeDB)
    monkeypatch.setattr(
        server,
        "get_restaurant_menu",
        fake_get_restaurant_menu,
    )

    result = server.get_menu(
        restaurant_id="RTEST",
        limit=25,
    )

    assert captured["limit"] == 8
    assert result["returned_dishes"] == 8


def test_mcp_get_menu_rejects_zero_limit(monkeypatch):
    class FakeDB:
        def close(self):
            pass

    def fake_get_restaurant_menu(**kwargs):
        raise ValueError("Menu limit must be greater than zero.")

    monkeypatch.setattr(server, "get_mcp_user", lambda: None)
    monkeypatch.setattr(server, "SessionLocal", FakeDB)
    monkeypatch.setattr(
        server,
        "get_restaurant_menu",
        fake_get_restaurant_menu,
    )

    with pytest.raises(ValueError, match="Menu limit must be greater than zero"):
        server.get_menu(
            restaurant_id="RTEST",
            limit=0,
        )

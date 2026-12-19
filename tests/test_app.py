from src.app.main import app


def test_dashboard_loads():
    client = app.server.test_client()

    page = client.get("/")
    layout = client.get("/_dash-layout")

    assert page.status_code == 200
    assert layout.status_code == 200
    assert "MarketPulse" in layout.get_data(as_text=True)

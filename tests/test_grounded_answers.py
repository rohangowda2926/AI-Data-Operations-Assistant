"""Behavioral checks for evidence, abstention and API boundaries."""

from fastapi.testclient import TestClient

from app import main

client = TestClient(main.app)
CSV = ("order_id,date,product,quantity,unit_price\n"
       "A1,2026-10-01,Pen,2,10.00\n"
       "A2,2026-10-02,Notebook,1,50.00\n"
       "A3,2026-10-02,Pen,1,10.00\n")


def ask(question, csv=CSV):
    return client.post("/ask", json={"csv": csv, "question": question})


def test_grounded_total_and_top_product():
    total = ask("What is the total revenue?").json()
    assert total["status"] == "answered"
    assert total["answer"] == "Total revenue is 80.00."
    assert total["evidence"] == [{"path": "kpis.total_revenue", "value": "80.00"}]

    top = ask("Which is the top product?").json()
    assert top["intent"] == "top_product"
    assert "Notebook (50.00)" in top["answer"]
    assert top["evidence"][0]["value"] == "Notebook"


def test_abstains_for_unavailable_or_ambiguous_information():
    for question in ("Why did revenue fall?", "What is the profit margin?",
                     "How many orders and what is total revenue?"):
        result = ask(question).json()
        assert result["status"] == "abstained"
        assert result["answer"] is None
        assert result["evidence"] == []


def test_generic_csv_cannot_answer_sales_questions():
    result = ask("What is total revenue?", "name,age\nAda,29\n").json()
    assert result["status"] == "abstained"
    assert "recognized sales" in result["limitation"]


def test_flags_do_not_claim_fraud():
    result = ask("Show anomaly flags").json()
    assert result["intent"] == "flags"
    assert "do not prove fraud" in result["limitation"]


def test_input_limits_and_auth(monkeypatch):
    assert ask(" ").status_code == 422
    assert client.post("/ask", content=b"{", headers={"Content-Type": "application/json"}).status_code == 422
    assert client.post("/ask", json={"question": "total revenue"}).status_code == 422
    assert client.post("/ask", content="bad", headers={"Content-Type": "text/plain"}).status_code == 415
    monkeypatch.setattr(main, "MAX_BYTES", 10)
    assert ask("What is total revenue?").status_code == 413
    monkeypatch.setattr(main, "MAX_BYTES", 10485760)
    monkeypatch.setattr(main, "API_KEY", "secret")
    assert ask("What is total revenue?").status_code == 401
    assert client.post("/ask", json={"csv": CSV, "question": "total revenue"},
                       headers={"X-API-Key": "secret"}).status_code == 200

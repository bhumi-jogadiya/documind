import pytest

FAKE_ANSWER = "This is a fake answer."
NOT_FOUND_ANSWER = "I could not find this information in the document."


@pytest.fixture(autouse=True)
def fake_gemini(monkeypatch):
    monkeypatch.setattr(
        "app.routers.chat.generate_answer",
        lambda question, chunks, history=None: FAKE_ANSWER,
    )


def start_session(client, headers, document_id):
    response = client.post("/chat/sessions", json={"document_id": document_id}, headers=headers)
    assert response.status_code == 201
    return response.json()["session_id"]


def ask(client, headers, session_id, question):
    return client.post(
        f"/chat/sessions/{session_id}/ask", json={"question": question}, headers=headers
    )


def test_ask_returns_answer_with_sources_and_saves_history(client, create_user, upload_document):
    headers = create_user("alice@example.com")
    doc_id = upload_document(headers).json()["document_id"]
    session_id = start_session(client, headers, doc_id)

    response = ask(client, headers, session_id, "What is Python?")
    assert response.status_code == 200
    data = response.json()
    assert data["answer"] == FAKE_ANSWER
    assert len(data["sources"]) >= 1

    messages = client.get(f"/chat/sessions/{session_id}/messages", headers=headers).json()
    assert [m["role"] for m in messages] == ["user", "assistant"]
    assert messages[0]["message"] == "What is Python?"


def test_unrelated_question_skips_ai_and_says_not_found(client, create_user, upload_document):
    headers = create_user("alice@example.com")
    doc_id = upload_document(headers).json()["document_id"]
    session_id = start_session(client, headers, doc_id)

    data = ask(client, headers, session_id, "zebra giraffe").json()
    assert data["answer"] == NOT_FOUND_ANSWER
    assert data["sources"] == []


def test_export_returns_downloadable_markdown(client, create_user, upload_document):
    headers = create_user("alice@example.com")
    doc_id = upload_document(headers).json()["document_id"]
    session_id = start_session(client, headers, doc_id)
    ask(client, headers, session_id, "What is Python?")

    response = client.get(
        f"/chat/sessions/{session_id}/export", params={"format": "md"}, headers=headers
    )
    assert response.status_code == 200
    assert "attachment" in response.headers["content-disposition"]
    assert "What is Python?" in response.text


def test_other_user_cannot_use_a_session_or_document(client, create_user, upload_document):
    owner = create_user("owner@example.com")
    other = create_user("other@example.com")
    doc_id = upload_document(owner).json()["document_id"]
    session_id = start_session(client, owner, doc_id)

    assert client.get(f"/chat/sessions/{session_id}/messages", headers=other).status_code == 404
    assert ask(client, other, session_id, "What is Python?").status_code == 404
    response = client.post("/chat/sessions", json={"document_id": doc_id}, headers=other)
    assert response.status_code == 404
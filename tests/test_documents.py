def test_upload_text_file(client, create_user, upload_document):
    headers = create_user("alice@example.com")
    response = upload_document(headers)
    assert response.status_code == 201
    body = response.json()
    assert body["filename"] == "notes.txt"
    assert "file_path" not in body


def test_upload_requires_login(upload_document):
    assert upload_document({}).status_code == 401


def test_upload_rejects_wrong_file_type(client, create_user, upload_document):
    headers = create_user("alice@example.com")
    response = upload_document(headers, name="photo.jpg", content=b"123", content_type="image/jpeg")
    assert response.status_code == 400


def test_upload_rejects_fake_pdf(client, create_user, upload_document):
    headers = create_user("alice@example.com")
    response = upload_document(
        headers, name="fake.pdf", content=b"this is not a pdf", content_type="application/pdf"
    )
    assert response.status_code == 400


def test_upload_rejects_empty_file(client, create_user, upload_document):
    headers = create_user("alice@example.com")
    assert upload_document(headers, name="empty.txt", content=b"").status_code == 400


def test_get_document_returns_extracted_text(client, create_user, upload_document):
    headers = create_user("alice@example.com")
    doc_id = upload_document(headers).json()["document_id"]
    response = client.get(f"/documents/{doc_id}", headers=headers)
    assert response.status_code == 200
    assert "Python" in response.json()["extracted_text"]


def test_list_shows_only_own_documents(client, create_user, upload_document):
    alice = create_user("alice@example.com")
    bob = create_user("bob@example.com")
    upload_document(alice, name="alice.txt")

    alice_docs = client.get("/documents", headers=alice).json()
    assert [doc["filename"] for doc in alice_docs] == ["alice.txt"]
    assert client.get("/documents", headers=bob).json() == []


def test_other_user_cannot_access_document(client, create_user, upload_document):
    owner = create_user("owner@example.com")
    other = create_user("other@example.com")
    doc_id = upload_document(owner).json()["document_id"]

    assert client.get(f"/documents/{doc_id}", headers=owner).status_code == 200
    assert client.get(f"/documents/{doc_id}", headers=other).status_code == 404
    assert client.delete(f"/documents/{doc_id}", headers=other).status_code == 404
    search = client.get(f"/documents/{doc_id}/search", params={"q": "python"}, headers=other)
    assert search.status_code == 404


def test_delete_removes_row_and_file(client, create_user, upload_document, tmp_path):
    headers = create_user("alice@example.com")
    doc_id = upload_document(headers).json()["document_id"]
    assert len(list(tmp_path.iterdir())) == 1

    assert client.delete(f"/documents/{doc_id}", headers=headers).status_code == 204
    assert list(tmp_path.iterdir()) == []
    assert client.get(f"/documents/{doc_id}", headers=headers).status_code == 404


def test_search_finds_matching_chunk(client, create_user, upload_document):
    headers = create_user("alice@example.com")
    doc_id = upload_document(headers).json()["document_id"]

    response = client.get(f"/documents/{doc_id}/search", params={"q": "python"}, headers=headers)
    assert response.status_code == 200
    results = response.json()
    assert len(results) >= 1
    assert "Python" in results[0]["chunk_text"]


def test_search_returns_empty_for_unknown_word(client, create_user, upload_document):
    headers = create_user("alice@example.com")
    doc_id = upload_document(headers).json()["document_id"]

    response = client.get(f"/documents/{doc_id}/search", params={"q": "zebra"}, headers=headers)
    assert response.status_code == 200
    assert response.json() == []
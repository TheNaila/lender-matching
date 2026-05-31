from tests.conftest import make_application_payload


def test_health_endpoint(api_client):
    response = api_client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_application_create_and_underwriting_run(api_client):
    create_response = api_client.post("/applications", json=make_application_payload())
    assert create_response.status_code == 201
    application_id = create_response.json()["id"]

    run_response = api_client.post("/underwriting-runs", json={"application_id": application_id})

    assert run_response.status_code == 201
    run = run_response.json()
    assert run["status"] == "completed"
    assert len(run["match_results"]) > 0
    assert any(result["criterion_results"] for result in run["match_results"])


def test_application_crud_flow(api_client):
    payload = make_application_payload()
    create_response = api_client.post("/applications", json=payload)
    assert create_response.status_code == 201
    application = create_response.json()
    application_id = application["id"]

    list_response = api_client.get("/applications")
    assert list_response.status_code == 200
    assert any(item["id"] == application_id for item in list_response.json())

    get_response = api_client.get(f"/applications/{application_id}")
    assert get_response.status_code == 200
    assert get_response.json()["business"]["legal_name"] == payload["business"]["legal_name"]

    updated_payload = make_application_payload(status="review")
    updated_payload["business"]["legal_name"] = "Updated LLC"
    update_response = api_client.put(f"/applications/{application_id}", json=updated_payload)
    assert update_response.status_code == 200
    assert update_response.json()["business"]["legal_name"] == "Updated LLC"

    delete_response = api_client.delete(f"/applications/{application_id}")
    assert delete_response.status_code == 204
    assert api_client.get(f"/applications/{application_id}").status_code == 404


def test_missing_application_returns_404(api_client):
    response = api_client.get("/applications/missing-id")
    assert response.status_code == 404
    assert response.json()["detail"] == "Application not found"


def test_underwriting_run_for_missing_application_returns_404(api_client):
    response = api_client.post("/underwriting-runs", json={"application_id": "missing-id"})
    assert response.status_code == 404
    assert response.json()["detail"] == "Application not found"


def test_invalid_application_payload_returns_422(api_client):
    payload = make_application_payload()
    payload["business"]["state"] = "TEXAS"
    response = api_client.post("/applications", json=payload)
    assert response.status_code == 422


def test_lender_list_and_get_after_seed(api_client):
    list_response = api_client.get("/lenders")
    assert list_response.status_code == 200
    lenders = list_response.json()
    assert len(lenders) >= 5

    lender_id = lenders[0]["id"]
    get_response = api_client.get(f"/lenders/{lender_id}")
    assert get_response.status_code == 200
    assert get_response.json()["id"] == lender_id


def test_create_duplicate_lender_name_returns_409(api_client):
    lenders = api_client.get("/lenders").json()
    payload = {
        "name": lenders[0]["name"],
        "contact": {},
        "active": True,
        "version": "2025",
        "criteria": [],
        "programs": [],
    }
    response = api_client.post("/lenders", json=payload)
    assert response.status_code == 409
    assert response.json()["detail"] == "Lender name already exists"


def test_underwriting_results_endpoint_returns_match_details(api_client):
    application_id = api_client.post("/applications", json=make_application_payload()).json()["id"]
    run = api_client.post("/underwriting-runs", json={"application_id": application_id}).json()

    results_response = api_client.get(f"/underwriting-runs/{run['id']}/results")
    assert results_response.status_code == 200
    results = results_response.json()
    assert len(results) == len(run["match_results"])
    assert all("criterion_results" in result for result in results)

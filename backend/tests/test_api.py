"""核心 REST API 测试。"""

from fastapi.testclient import TestClient


def test_health(client: TestClient) -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_map_contains_fixed_layout_and_three_robots(client: TestClient) -> None:
    response = client.get("/api/map")
    assert response.status_code == 200
    data = response.json()
    assert (data["width"], data["height"]) == (20, 14)
    assert set(data["robot_initial_positions"]) == {"R1", "R2", "R3"}
    assert len(data["pickup_points"]) == 18
    assert data["dropoff_points"] == {
        "D1": {"x": 17, "y": 12},
        "D2": {"x": 2, "y": 1},
        "D3": {"x": 17, "y": 1},
    }
    for point in data["pickup_points"].values():
        x, y = point["x"], point["y"]
        neighbors = ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1))
        assert any(data["cells"][ny][nx] == "SHELF" for nx, ny in neighbors)
    assert data["cells"][0][0] == "WALL"


def test_create_valid_order(client: TestClient) -> None:
    response = client.post(
        "/api/orders",
        json={"pickup_code": "P18", "dropoff_code": "D3", "priority": 3},
    )
    assert response.status_code == 201
    assert response.json()["status"] == "WAITING"
    assert len(client.get("/api/orders").json()) == 1


def test_robot_snapshot_contains_task_progress(client: TestClient) -> None:
    client.post(
        "/api/orders",
        json={"pickup_code": "P1", "dropoff_code": "D1", "priority": 3},
    )
    snapshot = client.post("/api/simulation/start").json()
    client.post("/api/simulation/pause")
    robot = snapshot["robots"][0]
    assert "task_total_steps" in robot
    assert "task_completed_steps" in robot


def test_invalid_order_fields_return_422(client: TestClient) -> None:
    for payload in (
        {"pickup_code": "P99", "dropoff_code": "D1", "priority": 3},
        {"pickup_code": "P1", "dropoff_code": "D9", "priority": 3},
        {"pickup_code": "P1", "dropoff_code": "D1", "priority": 6},
    ):
        assert client.post("/api/orders", json=payload).status_code == 422


def test_simulation_control_state_changes(client: TestClient) -> None:
    assert client.post("/api/simulation/start").json()["simulation_status"] == "RUNNING"
    paused = client.post("/api/simulation/pause").json()
    assert paused["simulation_status"] == "PAUSED"
    stepped = client.post("/api/simulation/step").json()
    assert stepped["simulation_status"] == "PAUSED"
    assert stepped["tick"] == paused["tick"] + 1
    assert client.post("/api/simulation/resume").json()["simulation_status"] == "RUNNING"
    stopped = client.post("/api/simulation/stop").json()
    assert stopped["simulation_status"] == "STOPPED"
    assert client.post("/api/simulation/step").status_code == 409
    reset = client.post("/api/simulation/reset")
    assert reset.json()["simulation_status"] == "STOPPED"
    assert reset.json()["tick"] == 0


def test_speed_accepts_only_allowed_values(client: TestClient) -> None:
    assert client.put("/api/simulation/speed", json={"speed": 2}).status_code == 200
    assert client.put("/api/simulation/speed", json={"speed": 3}).status_code == 422


def test_save_creates_experiment_record(client: TestClient) -> None:
    saved = client.post("/api/simulation/save")
    assert saved.status_code == 201
    runs = client.get("/api/runs").json()
    assert len(runs) == 1
    assert runs[0]["id"] == saved.json()["id"]


def test_websocket_receives_initial_snapshot(client: TestClient) -> None:
    with client.websocket_connect("/ws/simulation") as websocket:
        message = websocket.receive_json()
        assert message["type"] == "simulation_state"
        assert [robot["code"] for robot in message["data"]["robots"]] == ["R1", "R2", "R3"]

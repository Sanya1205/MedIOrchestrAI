from app.ai import rl_engine
from tests.test_patient_pipeline import _setup_hospital, _create_patient


def test_encode_state_is_deterministic_and_bucketed():
    s1 = rl_engine.encode_state(waiting=0, critical=0, icu_available=1, icu_total=1,
                                 doctors_available=1, doctors_total=1, resources_nominal=True)
    assert s1 == "0-0-2-2-1"

    s2 = rl_engine.encode_state(waiting=5, critical=3, icu_available=0, icu_total=2,
                                 doctors_available=1, doctors_total=4, resources_nominal=False)
    assert s2 == "2-2-0-1-0"


def test_train_updates_q_table_and_returns_transitions():
    q_table: dict = {}
    result = rl_engine.train(q_table, episodes=5, steps_per_episode=10, seed=42)

    assert len(result["reward_history"]) == 5
    assert len(result["transitions"]) == 50  # 5 episodes * 10 steps
    assert len(q_table) > 0
    for row in q_table.values():
        assert set(row.keys()) == set(rl_engine.ACTIONS)


def test_training_is_reproducible_with_same_seed():
    q1: dict = {}
    q2: dict = {}
    r1 = rl_engine.train(q1, episodes=10, steps_per_episode=10, seed=7)
    r2 = rl_engine.train(q2, episodes=10, steps_per_episode=10, seed=7)
    assert r1["reward_history"] == r2["reward_history"]
    assert q1 == q2


def test_best_action_falls_back_to_heuristic_for_unseen_state():
    action, q_value = rl_engine.best_action({}, "0-2-0-0-0")  # critical patients, no ICU/doctors
    assert action == "ESCALATE"
    assert q_value == 0.0


def test_rl_policy_endpoint_starts_empty(client):
    headers = _setup_hospital(client)
    resp = client.get("/api/rl/policy", headers=headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["episodes_trained"] == 0
    assert body["states_learned"] == 0


def test_rl_train_endpoint_persists_transitions_and_updates_policy(client):
    headers = _setup_hospital(client)
    resp = client.post("/api/rl/train", headers=headers, json={"episodes": 5, "seed": 1})
    assert resp.status_code == 200
    body = resp.json()
    assert body["episodes_trained"] == 5
    assert body["total_transitions"] == 5 * 20  # default steps_per_episode
    assert body["states_learned"] > 0

    policy = client.get("/api/rl/policy", headers=headers).json()
    assert policy["episodes_trained"] == 5

    transitions = client.get("/api/rl/transitions?limit=10", headers=headers).json()
    assert len(transitions) == 10
    assert all("state" in t and "action" in t and "reward" in t for t in transitions)


def test_rl_train_forbidden_for_operations_manager(client):
    headers = _setup_hospital(client)
    hospital_code = client.get("/api/auth/me", headers=headers).json()["hospital_code"]
    join = client.post("/api/auth/join-hospital", json={
        "full_name": "Ops Manager", "email": "ops@rltest.com", "password": "SuperSecret123!",
        "hospital_code": hospital_code, "requested_role": "OPERATIONS_MANAGER",
    }).json()
    ops_headers = {"Authorization": f"Bearer {join['access_token']}"}

    resp = client.post("/api/rl/train", headers=ops_headers, json={"episodes": 5})
    assert resp.status_code == 403


def test_rl_recommend_reflects_real_hospital_state(client):
    headers = _setup_hospital(client)

    # No patients yet, one ICU bed/doctor, nominal resources -> low waiting/critical buckets.
    baseline = client.get("/api/rl/recommend", headers=headers).json()
    assert baseline["state_breakdown"]["waiting_bucket"] == 0
    assert baseline["state_breakdown"]["critical_bucket"] == 0
    assert "safety_note" in baseline
    assert baseline["applicable"] in (True, False)

    # Create + assess a critical patient who ends up ADMITTED (consumes the only ICU bed) -
    # then add a second critical patient who stays WAITING with nowhere to go.
    p1 = _create_patient(client, headers, spo2=85, heart_rate=135, emergency_status=True)
    client.post(f"/api/patients/{p1['id']}/assess", headers=headers)
    p2 = _create_patient(client, headers, spo2=84, heart_rate=138, emergency_status=True)
    client.post(f"/api/patients/{p2['id']}/assess", headers=headers)

    after = client.get("/api/rl/recommend", headers=headers).json()
    assert after["state_breakdown"]["waiting_bucket"] >= 1
    assert after["state_breakdown"]["critical_bucket"] >= 1
    assert after["state_breakdown"]["icu_bucket"] == 0  # the one ICU bed is now occupied


def test_rl_endpoints_are_tenant_scoped(client):
    headers_a = _setup_hospital(client)
    client.post("/api/rl/train", headers=headers_a, json={"episodes": 3, "seed": 1})

    reg_b = client.post("/api/auth/register-hospital", json={
        "admin_full_name": "Dr. B", "admin_email": "adminb@rltest.com",
        "admin_password": "SuperSecret123!", "hospital_name": "Other RL Hospital", "city": "Elsewhere",
    }).json()
    headers_b = {"Authorization": f"Bearer {reg_b['access_token']}"}

    policy_b = client.get("/api/rl/policy", headers=headers_b).json()
    assert policy_b["episodes_trained"] == 0  # hospital B has its own untrained policy

    transitions_b = client.get("/api/rl/transitions", headers=headers_b).json()
    assert transitions_b == []

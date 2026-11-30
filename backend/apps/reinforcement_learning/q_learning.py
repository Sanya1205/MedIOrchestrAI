import random

ACTIONS = [
    "PRIORITIZE_QUEUE",
    "CHOOSE_ALLOCATION_STRATEGY",
    "RESERVE_RESOURCE",
    "REASSIGN_CAPACITY",
    "ESCALATE",
]

ALPHA = 0.2       # learning rate
GAMMA = 0.9        # discount factor
EPSILON = 0.15     # exploration rate


def _bucket3(available: int, total: int) -> int:
    if total <= 0:
        return 0
    ratio = available / total
    if ratio <= 0:
        return 0
    if ratio < 0.5:
        return 1
    return 2


def encode_state(waiting: int, critical: int, icu_available: int, icu_total: int,
                 doctors_available: int, doctors_total: int, resources_nominal: bool) -> str:
    w = 0 if waiting == 0 else (1 if waiting <= 3 else 2)
    c = 0 if critical == 0 else (1 if critical == 1 else 2)
    i = _bucket3(icu_available, icu_total)
    d = _bucket3(doctors_available, doctors_total)
    r = 1 if resources_nominal else 0
    return f"{w}-{c}-{i}-{d}-{r}"


def decode_state(state: str) -> dict:
    w, c, i, d, r = (int(x) for x in state.split("-"))
    return {"waiting_bucket": w, "critical_bucket": c, "icu_bucket": i, "doctor_bucket": d, "resource_bucket": r}


def _q_row(q_table: dict, state: str) -> dict:
    if state not in q_table:
        q_table[state] = {a: 0.0 for a in ACTIONS}
    return q_table[state]


def best_action(q_table: dict, state: str) -> tuple[str, float]:
    row = q_table.get(state)
    if not row:
        w, c, i, d, r = (int(x) for x in state.split("-"))
        if c >= 1 and (i == 0 or d == 0):
            return "ESCALATE", 0.0
        if w >= 1:
            return "PRIORITIZE_QUEUE", 0.0
        return "CHOOSE_ALLOCATION_STRATEGY", 0.0
    action = max(row, key=row.get)
    return action, row[action]


def _synthetic_transition(state: str, action: str, rng: random.Random) -> tuple[str, float, dict]:
    w, c, i, d, r = (int(x) for x in state.split("-"))
    safety_intervention = False
    invalid_allocation = False
    conflict_resolved = False

    if action == "PRIORITIZE_QUEUE":
        if rng.random() < 0.7 and w > 0:
            w = max(0, w - 1)
        if rng.random() < 0.5 and c > 0:
            c = max(0, c - 1)
    elif action == "CHOOSE_ALLOCATION_STRATEGY":
        if rng.random() < 0.6 and w > 0:
            w = max(0, w - 1)
        if rng.random() < 0.4:
            conflict_resolved = True
    elif action == "RESERVE_RESOURCE":
        if rng.random() < 0.65 and r == 0:
            r = 1
        else:
            invalid_allocation = rng.random() < 0.15
    elif action == "REASSIGN_CAPACITY":
        if rng.random() < 0.5 and d < 2:
            d = min(2, d + 1)
        if rng.random() < 0.5 and i < 2:
            i = min(2, i + 1)
    elif action == "ESCALATE":
        if c >= 2 and rng.random() < 0.7:
            c = max(0, c - 1)
            i = min(2, i + 1) if rng.random() < 0.5 else i
        else:
            safety_intervention = rng.random() < 0.1

    if rng.random() < 0.2:
        w = min(2, w + 1)
    if rng.random() < 0.1 and c < 2:
        c = c + 1

    next_state = f"{w}-{c}-{i}-{d}-{r}"
    reward = 0.0
    prev_w, prev_c = int(state.split("-")[0]), int(state.split("-")[1])
    if w < prev_w:
        reward += 10
    if c < prev_c:
        reward += 8
    if conflict_resolved:
        reward += 5
    if r == 1:
        reward += 3
    if c >= 2:
        reward -= 15
    if invalid_allocation:
        reward -= 20
    if w >= 2 and prev_w >= 2:
        reward -= 10
    if safety_intervention:
        reward -= 25

    return next_state, reward, {"conflict_resolved": conflict_resolved, "invalid_allocation": invalid_allocation, "safety_intervention": safety_intervention}


def train_rl(q_table: dict, episodes: int = 50, steps_per_episode: int = 20, seed: int | None = 42) -> dict:
    rng = random.Random(seed)
    reward_history = []
    transitions = []
    all_states = [f"{w}-{c}-{i}-{d}-{r}" for w in range(3) for c in range(3) for i in range(3) for d in range(3) for r in range(2)]

    for ep in range(episodes):
        state = rng.choice(all_states)
        episode_reward = 0.0
        for step in range(steps_per_episode):
            row = _q_row(q_table, state)
            action = rng.choice(ACTIONS) if rng.random() < EPSILON else max(row, key=row.get)
            next_state, reward, meta = _synthetic_transition(state, action, rng)
            next_row = _q_row(q_table, next_state)
            best_next = max(next_row.values())
            row[action] += ALPHA * (reward + GAMMA * best_next - row[action])

            transitions.append({"episode": ep, "step": step, "state": state, "action": action, "reward": reward, "next_state": next_state})
            episode_reward += reward
            state = next_state

        reward_history.append(round(episode_reward, 2))

    return {"reward_history": reward_history, "transitions": transitions}

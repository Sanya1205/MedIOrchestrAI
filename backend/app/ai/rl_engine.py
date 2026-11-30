"""Phase 1 RL engine: tabular Q-learning over a small, honestly-labeled
synthetic training environment.

This is deliberately NOT wired to auto-execute anything. Its
recommendations are advisory; the two actions that map onto a real,
already-safety-checked execution path (PRIORITIZE_QUEUE and
CHOOSE_ALLOCATION_STRATEGY both resolve to calling the existing
POST /api/agents/optimize pipeline, which runs every proposal through the
Safety Engine exactly like a normal patient assessment) can be "applied"
from the UI. The other three actions are shown as guidance only, because
there is no existing safety-checked execution path for them yet - and
this project's own rules are explicit that a fabricated one is worse than
none.

State is a 5-tuple of small integer buckets, encoded as "w-c-i-d-r":
  w = waiting-patient bucket      (0: none, 1: 1-3, 2: 4+)
  c = critical(P1)-waiting bucket (0: none, 1: one, 2: two or more)
  i = ICU-bed availability bucket (0: none available, 1: some, 2: most/all)
  d = doctor availability bucket  (0: none available, 1: some, 2: most/all)
  r = resource nominal bucket     (0: something below threshold, 1: all nominal)

Actions:
  PRIORITIZE_QUEUE, CHOOSE_ALLOCATION_STRATEGY, RESERVE_RESOURCE,
  REASSIGN_CAPACITY, ESCALATE
"""
import random

ACTIONS = [
    "PRIORITIZE_QUEUE",
    "CHOOSE_ALLOCATION_STRATEGY",
    "RESERVE_RESOURCE",
    "REASSIGN_CAPACITY",
    "ESCALATE",
]

APPLIABLE_ACTIONS = {"PRIORITIZE_QUEUE", "CHOOSE_ALLOCATION_STRATEGY"}

ALPHA = 0.2       # learning rate
GAMMA = 0.9        # discount factor
EPSILON = 0.15     # exploration rate during training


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
        # Never-seen state: fall back to a transparent heuristic rather
        # than an arbitrary/untrained action, and report zero confidence.
        w, c, i, d, r = (int(x) for x in state.split("-"))
        if c >= 1 and (i == 0 or d == 0):
            return "ESCALATE", 0.0
        if w >= 1:
            return "PRIORITIZE_QUEUE", 0.0
        return "CHOOSE_ALLOCATION_STRATEGY", 0.0
    action = max(row, key=row.get)
    return action, row[action]


def _synthetic_transition(state: str, action: str, rng: random.Random) -> tuple[str, float, dict]:
    """A small, explicitly-synthetic environment step used only for
    training the Q-table offline. Every probability below is a fixed,
    documented constant - nothing here is dressed up as real hospital
    telemetry.
    """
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

    # Mild random drift so the environment isn't perfectly reversible.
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
        reward -= 15  # critical delay: 2+ P1 patients still waiting
    if invalid_allocation:
        reward -= 20
    if w >= 2 and prev_w >= 2:
        reward -= 10  # overload persists despite action
    if safety_intervention:
        reward -= 25

    meta = {
        "conflict_resolved": conflict_resolved,
        "invalid_allocation": invalid_allocation,
        "safety_intervention": safety_intervention,
    }
    return next_state, reward, meta


def train(q_table: dict, episodes: int, steps_per_episode: int = 20, seed: int | None = None) -> dict:
    """Runs `episodes` synthetic episodes of Q-learning, mutating q_table
    in place. Returns per-episode total reward and the full list of
    (episode, step, state, action, reward, next_state) transitions so the
    caller can persist them as real, inspectable rows - not a black box.
    """
    rng = random.Random(seed)
    reward_history: list[float] = []
    transitions: list[dict] = []

    all_states = [f"{w}-{c}-{i}-{d}-{r}" for w in range(3) for c in range(3)
                  for i in range(3) for d in range(3) for r in range(2)]

    for ep in range(episodes):
        state = rng.choice(all_states)
        episode_reward = 0.0
        for step in range(steps_per_episode):
            row = _q_row(q_table, state)
            if rng.random() < EPSILON:
                action = rng.choice(ACTIONS)
            else:
                action = max(row, key=row.get)

            next_state, reward, meta = _synthetic_transition(state, action, rng)
            next_row = _q_row(q_table, next_state)

            # Standard tabular Q-learning update.
            best_next = max(next_row.values())
            row[action] += ALPHA * (reward + GAMMA * best_next - row[action])

            transitions.append({
                "episode": ep, "step": step, "state": state, "action": action,
                "reward": reward, "next_state": next_state,
            })
            episode_reward += reward
            state = next_state

        reward_history.append(round(episode_reward, 2))

    return {"reward_history": reward_history, "transitions": transitions}

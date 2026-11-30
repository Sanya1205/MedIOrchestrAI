import uuid
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import RLPolicy, RLTransition, Patient, Bed, Doctor, Resource
from app.api.deps import get_auth_context, AuthContext, require_roles
from app.ai import rl_engine

router = APIRouter(prefix="/api/rl", tags=["rl"])


def _get_or_create_policy(db: Session, hospital_id) -> RLPolicy:
    policy = db.query(RLPolicy).filter(RLPolicy.hospital_id == hospital_id).first()
    if policy is None:
        policy = RLPolicy(hospital_id=hospital_id, q_table={}, episodes_trained=0, total_transitions=0, reward_history=[])
        db.add(policy)
        db.commit()
        db.refresh(policy)
    return policy


def _current_state(db: Session, hospital_id) -> str:
    waiting = db.query(Patient).filter(
        Patient.hospital_id == hospital_id, Patient.status.in_(["WAITING", "TRIAGED"])
    ).count()
    critical = db.query(Patient).filter(
        Patient.hospital_id == hospital_id, Patient.status.in_(["WAITING", "TRIAGED"]), Patient.priority == "P1"
    ).count()

    icu_total = db.query(Bed).filter(Bed.hospital_id == hospital_id, Bed.department == "ICU").count()
    icu_available = db.query(Bed).filter(
        Bed.hospital_id == hospital_id, Bed.department == "ICU", Bed.status == "AVAILABLE"
    ).count()

    doctors_total = db.query(Doctor).filter(Doctor.hospital_id == hospital_id).count()
    doctors_available = db.query(Doctor).filter(
        Doctor.hospital_id == hospital_id, Doctor.availability == "AVAILABLE"
    ).count()

    resources = db.query(Resource).filter(Resource.hospital_id == hospital_id).all()
    resources_nominal = all(r.status == "NOMINAL" for r in resources) if resources else True

    return rl_engine.encode_state(
        waiting, critical, icu_available, icu_total, doctors_available, doctors_total, resources_nominal
    )


@router.get("/policy")
def get_policy(db: Session = Depends(get_db), ctx: AuthContext = Depends(get_auth_context)):
    policy = _get_or_create_policy(db, ctx.hospital_id)
    return {
        "episodes_trained": policy.episodes_trained,
        "total_transitions": policy.total_transitions,
        "states_learned": len(policy.q_table),
        "reward_history": policy.reward_history[-50:],
        "updated_at": policy.updated_at.isoformat(),
    }


class TrainRequest(BaseModel):
    episodes: int = Field(default=50, ge=1, le=500)
    seed: int | None = None


@router.post("/train")
def train_policy(
    payload: TrainRequest,
    db: Session = Depends(get_db),
    ctx: AuthContext = Depends(require_roles("HOSPITAL_ADMIN", "RESEARCHER")),
):
    policy = _get_or_create_policy(db, ctx.hospital_id)

    # Mutating policy.q_table in place wouldn't be detected as a change by
    # SQLAlchemy's JSON column tracking, so train() operates on a plain
    # copy and we reassign the (new) object back onto the model below.
    q_table = dict(policy.q_table)
    result = rl_engine.train(q_table, payload.episodes, seed=payload.seed)
    policy.q_table = q_table

    for t in result["transitions"]:
        db.add(RLTransition(
            hospital_id=ctx.hospital_id, episode=policy.episodes_trained + t["episode"],
            step=t["step"], state=t["state"], action=t["action"],
            reward=t["reward"], next_state=t["next_state"],
        ))

    policy.episodes_trained += payload.episodes
    policy.total_transitions += len(result["transitions"])
    policy.reward_history = (policy.reward_history + result["reward_history"])[-200:]
    db.commit()

    return {
        "episodes_trained": policy.episodes_trained,
        "total_transitions": policy.total_transitions,
        "states_learned": len(policy.q_table),
        "reward_history_this_run": result["reward_history"],
    }


@router.get("/recommend")
def recommend(db: Session = Depends(get_db), ctx: AuthContext = Depends(get_auth_context)):
    policy = _get_or_create_policy(db, ctx.hospital_id)
    state = _current_state(db, ctx.hospital_id)
    action, q_value = rl_engine.best_action(policy.q_table, state)
    row = policy.q_table.get(state, {})

    visits = sum(
        1 for _ in db.query(RLTransition.id).filter(
            RLTransition.hospital_id == ctx.hospital_id, RLTransition.state == state
        ).limit(1000)
    )
    confidence = 0.0 if not row else round(min(0.95, 0.3 + min(visits, 20) * 0.03), 2)

    return {
        "state": state,
        "state_breakdown": rl_engine.decode_state(state),
        "recommended_action": action,
        "q_value": round(q_value, 2),
        "confidence": confidence,
        "all_q_values": {a: round(v, 2) for a, v in row.items()} if row else None,
        "applicable": action in rl_engine.APPLIABLE_ACTIONS,
        "safety_note": (
            "Recommendation only. PRIORITIZE_QUEUE and CHOOSE_ALLOCATION_STRATEGY route through "
            "POST /api/agents/optimize, which re-runs the full agent pipeline and Safety Engine "
            "before anything changes. The other actions have no automated execution path in this "
            "build and require manual action in Resources / Multi-Agent Center."
        ),
    }


@router.get("/transitions")
def list_transitions(limit: int = 50, db: Session = Depends(get_db), ctx: AuthContext = Depends(get_auth_context)):
    rows = (
        db.query(RLTransition)
        .filter(RLTransition.hospital_id == ctx.hospital_id)
        .order_by(RLTransition.created_at.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "episode": r.episode, "step": r.step, "state": r.state, "action": r.action,
            "reward": r.reward, "next_state": r.next_state, "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]

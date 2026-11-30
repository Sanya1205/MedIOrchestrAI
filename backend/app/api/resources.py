import uuid
from pydantic import BaseModel
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import Resource
from app.api.deps import get_auth_context, AuthContext, require_roles

router = APIRouter(prefix="/api/resources", tags=["resources"])


class ResourceOut(BaseModel):
    id: uuid.UUID
    resource_type: str
    total_quantity: int
    available_quantity: int
    critical_threshold: int
    status: str

    class Config:
        from_attributes = True


class ResourceCreate(BaseModel):
    resource_type: str
    total_quantity: int
    critical_threshold: int = 5


@router.get("", response_model=list[ResourceOut])
def list_resources(db: Session = Depends(get_db), ctx: AuthContext = Depends(get_auth_context)):
    return db.query(Resource).filter(Resource.hospital_id == ctx.hospital_id).all()


@router.post("", response_model=ResourceOut, status_code=201)
def create_resource(
    payload: ResourceCreate,
    db: Session = Depends(get_db),
    ctx: AuthContext = Depends(require_roles("HOSPITAL_ADMIN", "OPERATIONS_MANAGER")),
):
    resource = Resource(
        hospital_id=ctx.hospital_id,
        resource_type=payload.resource_type,
        total_quantity=payload.total_quantity,
        available_quantity=payload.total_quantity,
        critical_threshold=payload.critical_threshold,
        status="NOMINAL",
    )
    db.add(resource)
    db.commit()
    db.refresh(resource)
    return resource

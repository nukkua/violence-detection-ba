from uuid import UUID, uuid4
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import select, func
from app.db import get_db
from app.models.user import UserORM
from app.schemas.user import UserCreate, UserReplace, UserUpdate, User, UserList

router = APIRouter()

def to_schema(u: UserORM) -> User:
    return User(
        id=u.id,
        nombre=u.nombre,
        nacido_el=u.nacido_el,
        nacido_en=u.nacido_en,
        estado_civil=u.estado_civil,
        profesion=u.profesion,
        domicilio=u.domicilio,
        ci = u.ci,
        genero = u.genero,
        created_at=u.created_at,
        updated_at=u.updated_at,
    )

@router.post("", response_model=User, status_code=status.HTTP_201_CREATED, summary="Crear usuario")
def create_user(payload: UserCreate, db: Session = Depends(get_db)):
    obj = UserORM(
        id=uuid4(),
        nombre=payload.nombre,
        nacido_el=payload.nacido_el,
        nacido_en=payload.nacido_en,
        estado_civil=payload.estado_civil,
        profesion=payload.profesion,
        domicilio=payload.domicilio,
        ci = payload.ci,
        genero = payload.genero,
    )
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return to_schema(obj)

@router.get("/{user_id}", response_model=User, summary="Obtener usuario por ID")
def get_user(user_id: UUID, db: Session = Depends(get_db)):
    obj = db.get(UserORM, user_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    return to_schema(obj)

@router.get("", response_model=UserList, summary="Listar usuarios")
def list_users(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    total = db.scalar(select(func.count(UserORM.id))) or 0

    result = db.execute(
        select(UserORM)
        .order_by(UserORM.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    rows = result.scalars().all()

    items = [to_schema(r).model_dump() for r in rows]

    return {"total": total, "items": items}

@router.patch("/{user_id}", response_model=User, summary="Actualizar parcialmente un usuario (PATCH)")
def patch_user(user_id: UUID, payload: UserUpdate, db: Session = Depends(get_db)):
    obj = db.get(UserORM, user_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")

    data = payload.model_dump(exclude_unset=True)
    for field, value in data.items():
        setattr(obj, field, value)

    db.add(obj)
    db.commit()
    db.refresh(obj)
    return to_schema(obj)

@router.put("/{user_id}", response_model=User, summary="Reemplazar completamente un usuario (PUT)")
def put_user(user_id: UUID, payload: UserReplace, db: Session = Depends(get_db)):
    obj = db.get(UserORM, user_id)
    if not obj:
        # Semántica típica: crear si no existe en PUT
        obj = UserORM(
            id=user_id,
            nombre=payload.nombre,
            nacido_el=payload.nacido_el,
            nacido_en=payload.nacido_en,
            estado_civil=payload.estado_civil,
            profesion=payload.profesion,
            domicilio=payload.domicilio,
            ci = payload.ci,
            genero = payload.genero,
        )
        db.add(obj)
    else:
        obj.nombre = payload.nombre
        obj.nacido_el = payload.nacido_el
        obj.nacido_en = payload.nacido_en
        obj.estado_civil = payload.estado_civil
        obj.profesion = payload.profesion
        obj.domicilio = payload.domicilio
        obj.ci =  payload.ci
        obj.genero =  payload.genero
        db.add(obj)

    db.commit()
    db.refresh(obj)
    return to_schema(obj)

@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Eliminar usuario")
def delete_user(user_id: UUID, db: Session = Depends(get_db)):
    obj = db.get(UserORM, user_id)
    if not obj:
        # 204 idempotente aunque no exista (útil para clientes)
        return
    db.delete(obj)
    db.commit()
    return

#user_routers.py
from datetime import date
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlmodel import Session, select
from app import models, schemas
from app.db import get_db
from app.auth.auth import get_current_user, get_current_admin_user
from app.auth.permissions import get_optional_admin_or_anon
from app.auth.utils import get_role_enum, get_gender_id, get_role_id, convert_user_to_public
from typing import Annotated, Optional

router = APIRouter(prefix="/usuarios", tags=["usuarios"])


# Dependencias reutilizables
session_dep = Annotated[Session, Depends(get_db)]
user_dep = Annotated[models.User, Depends(get_current_user)]
admin_dep = Annotated[models.User, Depends(get_current_admin_user)]
user_or_no = Annotated[models.User, Depends(get_optional_admin_or_anon)]

USER_NO_FOUND = "No se encontro usuario"


def calculate_age(birth_date: Optional[date]) -> Optional[int]:
    if not birth_date:
        return None
    today = date.today()
    return today.year - birth_date.year - ((today.month, today.day) < (birth_date.month, birth_date.day))


@router.post("/Create_user", response_model=schemas.UserPublic, status_code=status.HTTP_201_CREATED)
def create_user(user: schemas.UserCreate, session: session_dep, current_user: user_or_no):
    
    try:
        # Verificar unicidad
        existing_user = session.exec(
            select(models.User).where(
                (models.User.email == user.email) |
                (models.User.name_user == user.name_user) |
                (models.User.cedula == user.cedula)
            )
        ).first()
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="El email, nombre de usuario o cédula ya están registrados"
            )
        
        # Validar especialización si es profesor
        # if user.role == models.Role.PROFESSOR and not user.specialization:
        #     raise HTTPException(
        #         status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        #         detail="Especialización requerida para profesores"
        #     )
        
        if user.role != models.Role.PROFESSOR and user.specialization not in (None,""):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Solo los profesores pueden tener especialización"
            )
        
        if user.role != models.Role.STUDENT and user.career not in (None,""):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Solo los estudiantes pueden tener carrera"
            )
        

        #Convertir enums en ID
        role_id = get_role_id(session, user.role)
        gender_id = get_gender_id(session, user.gender)


        hashed_password = models.pwd_context.hash(user.password)
        age = calculate_age(user.birth_date)

        db_user = models.User(
            **user.model_dump(exclude={"password", "role", "gender"}),
            hashed_password=hashed_password,
            age=age,
            role_id=role_id,
            gender_id=gender_id
        )
        session.add(db_user)
        session.commit()
        session.refresh(db_user)

        return convert_user_to_public(db_user)

    except HTTPException:
        raise
    except Exception as e:
        session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al crear usuario: {str(e)}"
        ) from e


@router.get("/Read_my_user", response_model=schemas.UserPublic)
async def read_users_me(current_user: user_dep):
    return convert_user_to_public(current_user)


@router.get("/read_user_id/{user_id}", response_model=schemas.UserPublic)
async def read_user(user_id: int, session: session_dep, current_user: user_dep):
    if get_role_enum(session, current_user.role_id) != models.Role.ADMIN and current_user.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permiso para ver este usuario"
        )
    user = session.get(models.User, user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=USER_NO_FOUND)
    return convert_user_to_public(user)


@router.patch("/Update_user", response_model=schemas.UserPublic)
async def update_my_user(
    user_update: schemas.UserUpdate,
    session: session_dep,
    current_user: user_dep
):
    
    user = session.get(models.User, current_user.user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=USER_NO_FOUND)

    update_data = user_update.model_dump(exclude_unset=True)
    update_data = {k: v for k, v in update_data.items() if v is not None}

    user_role = get_role_enum(session, user.role_id)

    # Validaciones manuales porque 'role' no viene en PATCH
    if "specialization" in update_data and user_role != models.Role.PROFESSOR:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Solo los profesores pueden tener especialización"
        )
    if "career" in update_data and user_role != models.Role.STUDENT:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Solo los estudiantes pueden tener carrera"
        )
    
    if "birth_date" in update_data:
        update_data["age"] = calculate_age(update_data["birth_date"])


    if 'password' in update_data:
        update_data['hashed_password'] = models.pwd_context.hash(update_data.pop('password'))

    for key, value in update_data.items():
        setattr(user, key, value)

    session.commit()
    session.refresh(user)
    return convert_user_to_public(user)


@router.delete("/Delete_user/{user_id}", status_code=status.HTTP_200_OK)
async def delete_user(user_id: int, session: session_dep, current_user: admin_dep):
    user = session.get(models.User, user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=USER_NO_FOUND)
    user_data = convert_user_to_public(user)
    session.delete(user)
    session.commit()
    return {
        "message": "Usuario eliminado exitosamente",
        "usuario_eliminado": user_data
    }

skip_dep = Annotated[int, Query(0, ge=0)]
limit_dep = Annotated[int, Query(10, le=100)]

@router.get("/List_users", response_model=list[schemas.UserPublic])
async def list_users(
    session: session_dep,
    current_user: admin_dep,
    skip: skip_dep,
    limit: limit_dep
):
    users = session.exec(
        select(models.User).order_by(models.User.name_user).offset(skip).limit(limit)
    ).all()
    return [convert_user_to_public(u) for u in users]






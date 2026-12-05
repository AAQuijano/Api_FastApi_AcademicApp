#scores_routers.py
from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select, col
from app import models, schemas
from app.db import get_db
from app.auth.utils import get_role_enum

from app.auth.auth import get_current_user, get_current_professor_user
from typing import Annotated, List
import json


router = APIRouter(prefix="/calificaciones", tags=["calificaciones"])

session_dep = Annotated[Session, Depends(get_db)]
professor_dep = Annotated[models.User, Depends(get_current_professor_user)]
user_dep = Annotated[models.User, Depends(get_current_user)]

SCORE_NO_FOUND  = "Calificación no encontrada"
SUBJECT_NO_FOUND = "Materia no encontrada"

@router.post("/Crear_nota", response_model=schemas.ScorePublic, status_code=status.HTTP_201_CREATED)
def create_score(score: schemas.ScoreCreate, session: session_dep, current_user: professor_dep):
    """Crear nueva calificación para un estudiante en una materia"""
    # Validar que la materia existe y pertenece al profesor
    subject = session.get(models.Subject, score.subject_id)
    if not subject:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=SUBJECT_NO_FOUND)
    
    if subject.professor_id != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo puedes calificar en tus propias materias"
        )
    
    # Validar que el estudiante existe y está inscrito
    student = session.get(models.User, score.student_id)
    if not student or (get_role_enum(session, student.role_id) != models.Role.STUDENT):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Estudiante no encontrado")
    
    # Verificar si el estudiante está inscrito en la materia
    existing_enrollment = session.exec(
        select(models.StudentSubjectLink).where(
            models.StudentSubjectLink.student_id == score.student_id,
            models.StudentSubjectLink.subject_id == score.subject_id
        )
    ).first()
    
    if not existing_enrollment:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="El estudiante no está inscrito en esta materia"
        )
    
    if current_user.user_id is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Usuario no válido")

    # Crear la calificación
    db_score = models.Score(
        **score.model_dump(),
        professor_id=current_user.user_id
    )

    session.add(db_score)
    session.commit()
    session.refresh(db_score)
    return db_score


@router.get("/Ver_mis_notas/Estudiantes", status_code=status.HTTP_200_OK)
def my_scores_student(session: session_dep, current_user: user_dep):
    "Ver todas mis notas (Estudiante)"
    user_role = get_role_enum(session, current_user.role_id)

    if user_role != models.Role.STUDENT:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No eres estudiante"
        )
    scores = session.exec(
        select(models.Score).where(models.Score.student_id == current_user.user_id)
    ).all()

    return scores

@router.get("/Ver_notas_de_mis_estudiantes/Profesor", status_code=status.HTTP_200_OK)
def my_scores_professor(session: session_dep, current_user: professor_dep):
    "Ver todas mis notas creadas (Profesor)"
    statement = (select(models.Subject.name_subject, models.User.name_user, models.Score.valor)
                .select_from(models.Score)
                .join(models.Subject, col(models.Score.subject_id) == col(models.Subject.subject_id))
                .join(models.User, col(models.Score.student_id) == col(models.User.user_id))
                .where(col(models.Score.professor_id) == current_user.user_id)
                )
    scores = session.exec(statement).all()
    return [
    {
        "materia": materia,
        "estudiante": estudiante,
        "calificacion": calificacion
    }
    for materia, estudiante, calificacion in scores]
    
@router.get("/Ver_notas_por_estudiante/Profesor/{student_id}", response_model=List[schemas.ScorePublic])
def scores_by_estudiante(
    student_id: int,
    session: session_dep,
    current_user: professor_dep
):
    """Obtener todas las calificaciones de un estudiante (Profesor)"""
    # Validar que el estudiante existe
    student = session.get(models.User, student_id)
    if not student or get_role_enum(session, student.role_id) != models.Role.STUDENT:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Estudiante no encontrado"
        )


    subjects_of_student = session.exec(
        select(models.StudentSubjectLink.subject_id)
        .where(models.StudentSubjectLink.student_id == student_id)
    ).all()

    if not subjects_of_student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Estudiante no esta inscrito en ninguna materia"
        )


    valid_subjects = session.exec(
        select(models.Subject.subject_id)
        .where(models.Subject.professor_id == current_user.user_id,
               col(models.Subject.subject_id).in_(subjects_of_student))
    ).all()

    if not valid_subjects:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="No es parte de sus estudiantes"
        )

    
    scores = session.exec(
        select(models.Score)
        .where(col(models.Score.subject_id).in_(valid_subjects))
    ).all()
    
    return scores

@router.get("/ver_notas_por_materia/Estudiante/{subject_id}", status_code=status.HTTP_200_OK)
def score_by_subjects(subject_id: int,session: session_dep, current_user: user_dep):
    "Ver notas por materia (Estudiantes)"

    user_role = get_role_enum(session, current_user.role_id)

    if user_role != models.Role.STUDENT: 
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No eres estudiante"
        )

     # Validar que la materia existe
    subject = session.get(models.Subject, subject_id)
    
    if not subject:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail=SUBJECT_NO_FOUND
        )
    
    en_clase = session.exec(
        select(models.StudentSubjectLink)
        .where(models.StudentSubjectLink.student_id == current_user.user_id and models.StudentSubjectLink.subject_id == subject_id)
    ).first()

    if not en_clase:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No estás inscrito en esta materia"
        )

    # Helper function to dynamically extract columns from a table
    # def get_columns(table: SQLModel, columns: List[str]):
    #     return [getattr(table, column) for column in columns]

    # # Use the helper function to get columns for both tables
    # query = select(*get_columns(Product, product_columns), *get_columns(Line, line_columns)).join(Line)


    scores = session.exec(
    select(models.Score)
    .where(
        models.Score.student_id == current_user.user_id,
        models.Score.subject_id == subject_id
    ).limit(20)
    ).all()

    return scores
    



# @router.get("/Ver_nota_especifica/{score_id}", response_model=schemas.ScorePublic)
# def get_score(score_id: int, session: session_dep, current_user: user_dep):
#     """Obtener una calificación específica"""
#     score = session.get(models.Score, score_id)
#     if not score:
#         raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=SCORE_NO_FOUND)

#     current_role = get_role_enum(session, current_user.role_id)

#     # Validar permiso
#     if (current_role == models.Role.PROFESSOR and score.professor_id != current_user.user_id):
#         raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Solo puedes ver tu calificaciones")
    
#     if (current_role == models.Role.STUDENT and score.student_id != current_user.user_id):
#         raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Solo puedes ver tu calificaciones")

#     return score


@router.patch("/Actualizar_nota/{score_id}", response_model=schemas.ScorePublic)
def update_score(
    score_id: int,
    score_update: schemas.ScoreBase,
    session: session_dep,
    current_user: professor_dep
):
    """Actualizar una calificación (solo profesores pueden hacerlo)"""
    score = session.get(models.Score, score_id)
    if not score:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=SCORE_NO_FOUND)
    
    if score.professor_id != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No puedes modificar calificaciones de otro profesor"
        )

    update_data = score_update.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(score, key, value)
    
    session.commit()
    session.refresh(score)
    return score


@router.delete("/Borrar_nota/{score_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_score(score_id: int, session: session_dep, current_user: professor_dep):
    """Eliminar una calificación (solo el profesor que la creó)"""
    score = session.get(models.Score, score_id)
    if not score:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=SCORE_NO_FOUND)
    
    if score.professor_id != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No puedes eliminar calificaciones de otro profesor"
        )
    
    score_data = json.dumps(score)
    
    session.delete(score)
    session.commit()

    return score_data



@router.get("/Ver_nota_by_materia/Profesor/{subject_id}", response_model=List[schemas.ScorePublic])
def scores_by_subject_p(
    subject_id: int,
    session: session_dep,
    current_user: professor_dep
):
    """Obtener todas las calificaciones de una materia (Profesor)"""
    # Validar que la materia existe
    subject = session.get(models.Subject, subject_id)
    if not subject:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=SUBJECT_NO_FOUND)

    
    # Validar permisos
    if subject.professor_id != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo puedes ver calificaciones de tus propias materias"
        )
    
    scores = session.exec(
        select(models.Score).where(models.Score.subject_id == subject_id and models.Score.professor_id == current_user.user_id)
    ).all()
    
    return scores


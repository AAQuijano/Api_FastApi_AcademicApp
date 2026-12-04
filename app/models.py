#models.py
from datetime import date
from sqlmodel import Field, SQLModel, Relationship, UniqueConstraint, CheckConstraint
from typing import Optional, List
from passlib.context import CryptContext
from enum import Enum

# Configuración de hasheo de contraseñas
pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
    bcrypt__rounds=12
)

# Enumeradores para tipos predefinidos
class Role(str, Enum):
    """Roles disponibles en el sistema"""
    STUDENT = "student"
    PROFESSOR = "professor"
    ADMIN = "admin"

class Gender(str, Enum):
    """Géneros disponibles"""
    MALE = "male"
    FEMALE = "female"

# Constant
USER_ID = "user.user_id"

# Tabla de Roles #
class Role_User(SQLModel, table=True):
    role_id: Optional[int] = Field(default=None, primary_key=True)
    role: Role = Field(..., index=True, description="Rol del usuario en el sistema", unique=True)
    users: List["User"] = Relationship(back_populates="role_ref")

# Tabla de Géneros #
class Gender_User(SQLModel, table = True):
    gender_id: Optional[int] = Field(default=None, primary_key=True)
    gender: Gender = Field(..., index=True, description="Genero de usuario en el sistema", unique=True)
    users: List["User"] = Relationship(back_populates="gender_ref")



# Tabla de relación entre estudiantes y materias #
class StudentSubjectLink(SQLModel, table=True):
    """Tabla de relación entre estudiantes y materias"""
    student_id: int = Field(
        foreign_key=USER_ID, 
        primary_key=True
    )
    subject_id: int = Field(
        foreign_key="subject.subject_id", 
        primary_key=True
    )



# Tabla base de usuarios #
class UserBase(SQLModel):
    """Campos base compartidos por todos los usuarios"""
    name_complete: str = Field(..., index=True, description="Nombre completo del usuario")
    name_user: str = Field(..., unique=True, index=True, description="Nombre de usuario para login")
    cedula: str = Field(..., unique=True, index=True, description="Número de identificación único")
    email: str = Field(..., unique=True, index=True, description="Correo electrónico")
    birth_date: Optional[date] = Field(None, description="Fecha de nacimiento")
    age: Optional[int] = Field(None, description="Edad calculada automáticamente")
    gender_id: int = Field(..., foreign_key="gender_user.gender_id", description="Genero del usuario" )
    role_id: int = Field(..., foreign_key="role_user.role_id", description="Rol del usuario")
    
# Tabla de usuarios #
class User(UserBase, table=True):
    """Modelo principal de usuario que representa todos los roles en el sistema"""
    user_id: Optional[int] = Field(default=None, primary_key=True)
    hashed_password: str = Field(..., description="Contraseña hasheada")
    
    specialization: Optional[str] = Field(
        None, 
        description="Especialización profesional (solo para profesores)"
    )
    career: Optional[str] = Field(
        None, 
        description="Carrera de estudiante (solo para estudiantes)"
    )

    #Relaciones
    subjects_taught: List["Subject"] = Relationship(back_populates="professor")
    subjects_enrolled: List["Subject"] = Relationship(back_populates="students",link_model=StudentSubjectLink)
    scores_given: List["Score"] = Relationship(back_populates="professor", sa_relationship_kwargs={"foreign_keys": "[Score.professor_id]"})
    scores_received: List["Score"] = Relationship(back_populates="student", sa_relationship_kwargs={"foreign_keys": "[Score.student_id]"})

    # Métodos de seguridad
    def set_password(self, password: str):
        """Hashea y guarda la contraseña del usuario"""
        self.hashed_password = pwd_context.hash(password)
        
    def verify_password(self, password: str) -> bool:
        """Verifica si la contraseña coincide con el hash almacenado"""
        return pwd_context.verify(password, self.hashed_password)

    # Relaciones a catálogos
    role_ref: Optional[Role_User] = Relationship(back_populates="users")    # <-- nuevo
    gender_ref: Optional[Gender_User] = Relationship(back_populates="users")# <-- nuevo
    def __repr__(self):
        role_str = self.role_ref.role.value if self.role_ref else f"role_id={self.role_id}"  # <-- corregido
        return f"<User {self.name_user} ({role_str})>"




# Tabla base de materias #
class SubjectBase(SQLModel):
    name_subject: str = Field(..., index=True, description="Nombre de la materia")
    description: Optional[str] = Field(
        None, 
        max_length=500,
        description="Descripción detallada de la materia"
    )

#Tabla de materias #
class Subject(SubjectBase, table=True):
    subject_id: Optional[int] = Field(default=None, primary_key=True)
    professor_id: int = Field(..., foreign_key=USER_ID, description="id del profesor de la materia",index=True)

    #Relaciones
    professor: Optional[User] = Relationship(back_populates="subjects_taught")
    students: List[User] = Relationship(back_populates="subjects_enrolled", link_model=StudentSubjectLink)
    scores: List["Score"] = Relationship(back_populates="subject")




# Tabla base de calificaciones #
class ScoreBase(SQLModel):
    score_type: str = Field(
        ..., 
        description="Tipo de evaluación/calificación"
    )

    valor: float = Field(
        ..., 
        ge=0, 
        le=100,
        description="Valor numérico de la calificación (0-100)"
    )
    
    fecha: date = Field(
        default_factory=date.today,
        description="Fecha cuando se registró la calificación"
    )
    
    comentario: Optional[str] = Field(
        None, 
        max_length=500,
        description="Comentarios adicionales sobre la calificación"
    )

# Tabla de calificaciones #
class Score(ScoreBase, table = True):
    __table_args__ = (UniqueConstraint("student_id", "subject_id", "score_type", name="uq_score_unique"),)
    #CheckConstraint("valor >= 0 AND valor <= 100", name="check_score_valor_range"),
     
    score_id: Optional[int] = Field(default=None, primary_key=True)
    subject_id: int = Field(..., foreign_key="subject.subject_id", description="id de la materia",index=True)
    professor_id: int = Field(..., foreign_key=USER_ID, description="id del profesor",index=True)
    student_id: int = Field(..., foreign_key=USER_ID, description="id del estudiante",index=True)

    #Relaciones
    student: Optional[User] = Relationship(back_populates="scores_received", sa_relationship_kwargs={"foreign_keys": "[Score.student_id]"})
    professor: Optional[User] = Relationship(back_populates="scores_given", sa_relationship_kwargs={"foreign_keys": "[Score.professor_id]"})
    subject: Optional[Subject] = Relationship(back_populates="scores")



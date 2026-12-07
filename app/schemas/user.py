from typing import Annotated, Optional
from pydantic import BaseModel, StringConstraints, UUID4
from datetime import date, datetime

ShortStr = Annotated[str, StringConstraints(min_length=1, max_length=100, strip_whitespace=True)]
MedStr   = Annotated[str, StringConstraints(min_length=1, max_length=200, strip_whitespace=True)]
LongStr  = Annotated[str, StringConstraints(min_length=1, max_length=250, strip_whitespace=True)]
CIStr    = Annotated[str, StringConstraints(min_length=4, max_length=20, strip_whitespace=True)]

class UserCreate(BaseModel):
    nombre: MedStr
    nacido_el: date
    nacido_en: MedStr
    estado_civil: ShortStr
    profesion: MedStr
    domicilio: LongStr
    ci: CIStr
    genero: ShortStr

class UserReplace(BaseModel):
    """Full payload for PUT, with the same fields as user creation."""
    nombre: MedStr
    nacido_el: date
    nacido_en: MedStr
    estado_civil: ShortStr
    profesion: MedStr
    domicilio: LongStr
    ci: CIStr
    genero: ShortStr

class UserUpdate(BaseModel):
    """Partial payload for PATCH; all fields are optional."""
    nombre: Optional[MedStr] = None
    nacido_el: Optional[date] = None
    nacido_en: Optional[MedStr] = None
    estado_civil: Optional[ShortStr] = None
    profesion: Optional[MedStr] = None
    domicilio: Optional[LongStr] = None
    ci: Optional[CIStr] = None
    genero: Optional[ShortStr] = None

class User(BaseModel):
    id: UUID4
    nombre: str
    nacido_el: date
    nacido_en: str
    estado_civil: str
    profesion: str
    domicilio: str
    ci: str
    genero: str
    created_at: datetime
    updated_at: datetime

class UserList(BaseModel):
    total: int
    items: list[User]

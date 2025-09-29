from pydantic import BaseModel

class ErrorBody(BaseModel):
    code: int
    message: str

class ErrorResponse(BaseModel):
    error: ErrorBody

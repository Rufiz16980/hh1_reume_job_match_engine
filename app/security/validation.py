from pydantic import BaseModel, EmailStr, constr

class SignupIn(BaseModel):
    email: EmailStr
    password: constr(min_length=8)

class LoginIn(BaseModel):
    email: EmailStr
    password: constr(min_length=8)

class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"

from pydantic import BaseModel


class LoginRequest(BaseModel):
    # no length rules on purpose: a wrong login always gets the same answer
    username: str
    password: str

from pydantic import BaseModel


class MerchantLogin(BaseModel):
    email: str
    password: str


class MerchantCreate(BaseModel):
    email: str
    password: str
    name: str


class MerchantRead(BaseModel):
    model_config = {"from_attributes": True}
    id: str
    email: str
    name: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    merchant: MerchantRead

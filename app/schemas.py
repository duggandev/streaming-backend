from pydantic import BaseModel


class InstanciaSchema(BaseModel):
    instanceName: str


class MensajeSchema(BaseModel):
    number: str
    text: str
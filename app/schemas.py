from pydantic import BaseModel


class InstanciaSchema(BaseModel):
    instanceName: str


class MensajeSchema(BaseModel):
    number: str
    text: str


class MensajeProgramadoSchema(BaseModel):
    instanceName: str
    number: str
    text: str | None = None
    media: str | None = None
    mimetype: str | None = None
    fileName: str | None = None


class MensajeImagenSchema(BaseModel):
    number: str
    media: str
    text: str | None = None
    mimetype: str | None = None
    fileName: str | None = None

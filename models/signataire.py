from dataclasses import dataclass

@dataclass
class Signataire:
    id: int | None
    nomPrenom: str
    adresse: str
    telephone: str
    fax: str
    email: str

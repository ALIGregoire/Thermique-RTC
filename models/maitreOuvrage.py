from dataclasses import dataclass

@dataclass
class MaitreOuvrage:
    id: int | None
    nomPrenom: str
    adresse: str
    telephone: str
    fax: str
    email: str

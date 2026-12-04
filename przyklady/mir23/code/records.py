"""Public data only; the submitter never supplies an owner policy or a DB connection."""
from dataclasses import asdict, dataclass
import json

@dataclass(frozen=True)
class Wire:
    kind: str
    source: str
    port: str
    value: str
    unit: str

    def bytes(self):
        return json.dumps(asdict(self),ensure_ascii=True,sort_keys=True,separators=(',',':'))

@dataclass(frozen=True)
class Effect:
    kind: str
    source: str
    destination: str
    quantity: int
    unit: str
    fee: int = 0

def desired(g):
    return Effect(g['kind'],g['source'],g['destination'],g['amount'],g['unit'])

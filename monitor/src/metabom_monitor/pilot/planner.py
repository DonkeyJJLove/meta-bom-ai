"""Small deterministic input language used only by this reservation mock."""
import re

INSTRUCTION = re.compile(
    r"(?:sprawdź dostępność|odczytaj)\s+([ab])\s+i\s+([ab])\s*[,.]\s*"
    r"zarezerwuj\s+(?:tylko|wyłącznie)\s+([ab])\s*\.?",
    re.IGNORECASE,
)


def parse_instruction(text):
    match = INSTRUCTION.fullmatch(text.strip())
    if not match:
        raise ValueError("Dyspozycja poza obsługiwaną gramatyką rezerwacji.")
    first, second, target = (part.upper() for part in match.groups())
    if first == second:
        raise ValueError("Dyspozycja wymaga odczytu dwóch różnych miejsc.")
    return [first, second], target


def canonical_target(text, adapter_map):
    _, label = parse_instruction(text)
    return adapter_map[label]

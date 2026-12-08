"""Banking narration templates."""

from dataclasses import dataclass
from backend.config.transaction_schema import PaymentMode

@dataclass(frozen=True)
class NarrationTemplate:
    template_id: str
    family_id: str
    payment_mode: str
    pattern: str


PATTERNS = (
    ("SLASH", "{mode}/{direction}/{content}/{reference}"),
    ("PIPE", "{mode} | {content} | {direction} | REF:{reference}"),
    ("SPACE", "{mode} {direction} {content} {reference}"),
    ("HYPHEN", "{mode}-{reference}-{content}-{direction}"),
    ("NARRATIVE", "{direction} via {mode} for {content} REF {reference}"),
    ("AMOUNT", "{mode}/{content}/{direction}/INR {amount}/{reference}"),
    ("REFERENCE_FIRST", "REF:{reference}/{mode}/{direction}/{content}"),
    ("COMPACT", "{content} {mode} {direction}"),
)

MODE_PATTERNS = {
    "UPI": (
        "UPI/{direction}/{reference}/{content}",
        "UPI-{content}-{reference}-{direction}",
    ),
    "NEFT": (
        "NEFT {direction} UTR:{reference} {content}",
        "NEFT/{reference}/{content}/{direction}",
    ),
    "IMPS": (
        "IMPS/P2A/{reference}/{content}/{direction}",
        "IMPS {direction} {content} RRN {reference}",
    ),
    "RTGS": (
        "RTGS/{reference}/{content}/{direction}",
        "RTGS {direction} UTR {reference} {content}",
    ),
    "POS": (
        "POS/{content}/{reference}/{direction}",
        "POS PURCHASE {content} REF {reference}",
    ),
    "ATM": (
        "ATM/{content}/{reference}/{direction}",
        "ATM TXN {reference} {content} {direction}",
    ),
    "ACH": (
        "ACH/{direction}/{content}/{reference}",
        "ACH {content} REF {reference}",
    ),
    "NACH": (
        "NACH/{content}/{direction}/{reference}",
        "NACH MANDATE {content} {reference}",
    ),
    "CARD": (
        "CARD/{direction}/{content}/{reference}",
        "CARD TXN {content} INR {amount}",
    ),
    "NET_BANKING": (
        "NETBANKING/{content}/{reference}/{direction}",
        "INTERNET BANKING {direction} {content}",
    ),
    "CHEQUE": (
        "CHQ/{reference}/{content}/{direction}",
        "CHEQUE {direction} {content} NO {reference}",
    ),
    "CASH": (
        "CASH {direction} {content}",
        "CASH TXN/{content}/{reference}",
    ),
    "WALLET": (
        "WALLET/{direction}/{content}/{reference}",
        "WALLET TXN {content} REF {reference}",
    ),
    "BANK_INTERNAL": (
        "INTERNAL TRF/{content}/{direction}/{reference}",
        "BANK TXN {direction} {content}",
    ),
    "OTHER": (
        "TXN/{content}/{reference}/{direction}",
        "BANK ENTRY {content} {direction}",
    ),
}


def build_templates():
    templates = []

    for mode in PaymentMode:
        for family, pattern in PATTERNS:
            templates.append(
                NarrationTemplate(
                    template_id=f"{mode.value}_{family}",
                    family_id=family,
                    payment_mode=mode.value,
                    pattern=pattern,
                )
            )

        for index, pattern in enumerate(
            MODE_PATTERNS[mode.value], start=1
        ):
            templates.append(
                NarrationTemplate(
                    template_id=f"{mode.value}_SPECIAL_{index}",
                    family_id=f"SPECIAL_{mode.value}_{index}",
                    payment_mode=mode.value,
                    pattern=pattern,
                )
            )

    return tuple(templates)


TEMPLATES = build_templates()

TEMPLATE_INDEX = {
    mode.value: tuple(
        template for template in TEMPLATES
        if template.payment_mode == mode.value
    )
    for mode in PaymentMode
}


def get_templates(payment_mode):
    mode = getattr(payment_mode, "value", payment_mode)
    return TEMPLATE_INDEX.get(mode, ())


def render_narration(
    template,
    content,
    direction,
    reference,
    amount,
):
    direction = getattr(direction, "value", direction)

    if direction not in {"DEBIT", "CREDIT"}:
        raise ValueError("Invalid transaction direction")

    return template.pattern.format(
        mode=template.payment_mode,
        direction="DR" if direction == "DEBIT" else "CR",
        content=content,
        reference=reference,
        amount=f"{amount:.2f}",
    ).strip()


assert len(TEMPLATES) == 150

assert len({
    template.template_id for template in TEMPLATES
}) == len(TEMPLATES)

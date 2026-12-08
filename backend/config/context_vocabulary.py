
"""Financial transaction context vocabulary for FinSense AI 2.0."""

from collections import defaultdict
from dataclasses import dataclass

from backend.config.categories import CATEGORIES
from backend.config.merchant_catalog import slugify
from backend.config.merchant_schema import normalize_alias
from backend.config.merchant_expansion import EXPANDED_MERCHANTS


CONTEXT_VERSION = "2.0.0"


# Manually curated alternative financial expressions.
SUBCATEGORY_CONTEXTS = {

    # FOOD & DINING
    "Restaurant": (
        "dine in meal", "table service bill",
        "restaurant checkout", "dining charges",
    ),
    "Food Delivery": (
        "ordered food online", "takeaway meal",
        "meal delivered", "online dinner purchase",
    ),
    "Cafe": (
        "coffee and snacks", "espresso order",
        "cafeteria purchase", "tea and refreshments",
    ),
    "Fast Food": (
        "quick service meal", "burger combo",
        "pizza takeaway", "snack meal purchase",
    ),

    # TRAVEL & TRANSPORT
    "Cab": (
        "taxi ride", "driver fare",
        "airport cab", "local ride charges",
    ),
    "Train": (
        "rail journey", "railway reservation",
        "passenger rail fare", "train berth booking",
    ),
    "Bus": (
        "coach journey", "intercity bus fare",
        "bus seat reservation", "road transport ticket",
    ),
    "Flight": (
        "air ticket purchase", "air travel reservation",
        "domestic flight fare", "passenger airfare",
    ),
    "Hotel": (
        "guest room booking", "overnight accommodation",
        "lodging reservation", "hotel room charges",
    ),
    "Metro": (
        "urban rail fare", "metro travel pass",
        "transit card topup", "subway journey",
    ),

    # EMI & LOANS
    "Home Loan": (
        "mortgage repayment", "housing loan deduction",
        "property loan installment", "mortgage debit",
    ),
    "Personal Loan": (
        "personal credit repayment", "monthly loan due",
        "unsecured loan installment", "loan servicing debit",
    ),
    "Vehicle Loan": (
        "car finance repayment", "automobile installment",
        "two wheeler loan due", "vehicle finance deduction",
    ),
    "Education Loan": (
        "student finance repayment", "study loan installment",
        "academic loan due", "education finance debit",
    ),
    "Credit Card EMI": (
        "card purchase installment", "converted card emi",
        "card installment deduction", "card finance repayment",
    ),

    # INVESTMENT
    "Stocks": (
        "share market purchase", "equity order",
        "brokerage fund deposit", "listed share investment",
    ),
    "Mutual Funds": (
        "fund unit purchase", "mf subscription",
        "investment fund allocation", "fund scheme purchase",
    ),
    "SIP": (
        "systematic investment", "scheduled fund contribution",
        "recurring mf deposit", "monthly sip allocation",
    ),
    "ETF": (
        "exchange traded units", "etf allocation",
        "listed fund purchase", "market index investment",
    ),
    "Fixed Deposit": (
        "term investment deposit", "fixed term savings",
        "fd account funding", "deposit scheme opening",
    ),
    "PPF": (
        "long term provident savings", "ppf account deposit",
        "provident scheme contribution", "ppf account funding",
    ),
    "Redemption": (
        "investment proceeds received", "fund units redeemed",
        "redemption payout", "investment liquidation credit",
    ),

    # SHOPPING
    "Electronics": (
        "electronic device order", "gadget purchase",
        "computer accessories", "appliance checkout",
    ),
    "Clothing": (
        "garment purchase", "fashion checkout",
        "apparel order", "wardrobe purchase",
    ),
    "Furniture": (
        "home furniture order", "interior furnishing",
        "sofa purchase", "household furniture bill",
    ),
    "Online Shopping": (
        "ecommerce checkout", "web store order",
        "online merchandise", "internet retail purchase",
    ),
    "Retail": (
        "shop counter purchase", "store merchandise",
        "retail checkout", "physical store bill",
    ),

    # GROCERIES
    "Supermarket": (
        "weekly grocery basket", "supermarket checkout",
        "food provisions", "grocery store bill",
    ),
    "Online Grocery": (
        "online grocery basket", "fresh produce delivery",
        "grocery app checkout", "daily grocery order",
    ),
    "Vegetables": (
        "vegetable stall purchase", "fresh produce basket",
        "local vegetable vendor", "greens and vegetables",
    ),
    "Dairy": (
        "daily milk supply", "dairy basket",
        "milk and cheese", "dairy counter purchase",
    ),
    "Household Essentials": (
        "home cleaning products", "household consumables",
        "daily home supplies", "domestic essentials",
    ),

    # HEALTHCARE
    "Hospital": (
        "inpatient charges", "hospital admission bill",
        "medical procedure", "patient treatment expense",
    ),
    "Pharmacy": (
        "medical store purchase", "prescribed medicines",
        "pharmaceutical bill", "chemist checkout",
    ),
    "Diagnostics": (
        "pathology examination", "medical screening",
        "laboratory investigation", "diagnostic test fee",
    ),
    "Doctor Consultation": (
        "physician appointment", "clinical consultation",
        "doctor visit fee", "medical advice session",
    ),
    "Dental Care": (
        "oral health treatment", "dental clinic bill",
        "tooth procedure", "dentistry charges",
    ),

    # EDUCATION
    "Tuition Fees": (
        "college fee deposit", "university semester dues",
        "institution tuition", "academic enrollment fee",
    ),
    "Online Course": (
        "digital learning enrollment", "web based training",
        "online certification fee", "elearning purchase",
    ),
    "Books": (
        "educational publications", "textbook order",
        "academic reading material", "study guide purchase",
    ),
    "Exam Fees": (
        "assessment registration", "examination dues",
        "test application charges", "entrance test fee",
    ),
    "Coaching": (
        "tutorial class fee", "competitive exam training",
        "coaching enrollment", "private tuition charges",
    ),

    # ENTERTAINMENT
    "Cinema": (
        "film screening ticket", "movie show admission",
        "theatre seat reservation", "cinema hall entry",
    ),
    "Gaming": (
        "video game order", "gaming content purchase",
        "game credits", "digital gaming checkout",
    ),
    "Events": (
        "live performance ticket", "festival admission",
        "concert seat booking", "event entry pass",
    ),
    "Amusement Park": (
        "recreation park ticket", "theme park admission",
        "amusement ride charges", "water park entry",
    ),
    "Sports": (
        "stadium admission", "sports match reservation",
        "game spectator ticket", "tournament entry pass",
    ),

    # UTILITIES
    "Electricity": (
        "electric supply dues", "monthly power bill",
        "energy consumption charges", "electric meter bill",
    ),
    "Water": (
        "municipal water dues", "water consumption bill",
        "water service charges", "water meter payment",
    ),
    "Gas": (
        "domestic gas refill", "cooking fuel cylinder",
        "household lpg bill", "gas supply dues",
    ),
    "Mobile Recharge": (
        "prepaid mobile topup", "cellular data pack",
        "phone plan recharge", "mobile service renewal",
    ),
    "Broadband": (
        "home internet dues", "fiber connection bill",
        "network service renewal", "internet access charges",
    ),

    # RENT & HOUSING
    "House Rent": (
        "residential lease payment", "monthly tenancy dues",
        "landlord rent transfer", "rented house charges",
    ),
    "Hostel Rent": (
        "student accommodation fee", "hostel room dues",
        "residence hall rent", "hostel lodging payment",
    ),
    "PG Rent": (
        "paying guest accommodation", "pg room dues",
        "shared lodging rent", "monthly pg charges",
    ),
    "Maintenance": (
        "residential upkeep fee", "building service dues",
        "housing society charges", "property maintenance bill",
    ),
    "Rental Income": (
        "tenant payment received", "lease proceeds credit",
        "monthly property income", "rent collection deposit",
    ),

    # SALARY & INCOME
    "Salary": (
        "employee wages credited", "monthly remuneration",
        "employment payroll deposit", "salary disbursement",
    ),
    "Bonus": (
        "employee reward credit", "performance incentive",
        "annual reward deposit", "employment bonus payout",
    ),
    "Freelance Income": (
        "contract work proceeds", "freelance invoice credit",
        "independent service earnings", "client project income",
    ),
    "Business Income": (
        "commercial revenue credit", "business sales proceeds",
        "trade invoice receipts", "enterprise earnings",
    ),
    "Stipend": (
        "internship allowance credit", "fellowship deposit",
        "trainee remuneration", "research stipend received",
    ),
    "Interest Income": (
        "deposit interest received", "savings interest posting",
        "bank interest earnings", "interest accrual credit",
    ),

    # INSURANCE
    "Life Insurance": (
        "life policy premium", "life cover renewal",
        "insurance policy installment", "life assurance dues",
    ),
    "Health Insurance": (
        "medical cover premium", "health policy renewal",
        "health protection dues", "medical insurance installment",
    ),
    "Vehicle Insurance": (
        "motor policy premium", "automobile cover renewal",
        "car insurance dues", "vehicle policy installment",
    ),
    "Travel Insurance": (
        "journey protection premium", "trip insurance cover",
        "travel policy charges", "travel risk premium",
    ),
    "Claim Settlement": (
        "insurance claim proceeds", "policy reimbursement credit",
        "insurer settlement received", "approved claim payout",
    ),

    # SUBSCRIPTIONS
    "OTT": (
        "video streaming renewal", "digital viewing plan",
        "streaming membership", "online television subscription",
    ),
    "Music": (
        "audio streaming plan", "music membership renewal",
        "premium audio subscription", "song streaming charges",
    ),
    "Software": (
        "application license renewal", "software service plan",
        "digital tool subscription", "software access fee",
    ),
    "Cloud Storage": (
        "online storage plan", "cloud capacity renewal",
        "digital backup subscription", "cloud drive charges",
    ),
    "Membership": (
        "member access renewal", "club membership dues",
        "annual member plan", "membership service fee",
    ),

    # FUEL
    "Petrol": (
        "gasoline refill", "petrol pump bill",
        "motor petrol purchase", "petrol station checkout",
    ),
    "Diesel": (
        "diesel tank refill", "diesel pump charges",
        "motor diesel purchase", "diesel station bill",
    ),
    "CNG": (
        "compressed natural gas refill", "cng vehicle filling",
        "natural gas fuel bill", "cng pump checkout",
    ),
    "EV Charging": (
        "electric car recharge", "vehicle battery topup",
        "ev station charges", "electric mobility charging",
    ),

    # PERSONAL CARE
    "Salon": (
        "hair salon appointment", "hair treatment bill",
        "beauty salon service", "haircut charges",
    ),
    "Cosmetics": (
        "makeup products", "beauty merchandise",
        "skincare order", "cosmetic checkout",
    ),
    "Spa": (
        "relaxation therapy", "massage appointment",
        "wellness spa charges", "body treatment session",
    ),
    "Fitness": (
        "gym training session", "fitness center fee",
        "exercise class charges", "personal training payment",
    ),
    "Grooming": (
        "barber shop service", "beard styling charges",
        "personal styling", "grooming appointment",
    ),

    # TRANSFERS
    "Peer-to-Peer": (
        "individual fund transfer", "personal remittance",
        "contact account transfer", "peer money movement",
    ),
    "Self Transfer": (
        "own account movement", "internal savings transfer",
        "personal account funding", "same owner transfer",
    ),
    "Family Transfer": (
        "family account remittance", "relative fund transfer",
        "family financial support", "household money movement",
    ),
    "Bank Transfer": (
        "interbank fund movement", "account remittance",
        "bank account transfer", "beneficiary fund movement",
    ),

    # CASH WITHDRAWAL
    "ATM Withdrawal": (
        "automated teller cash", "cash machine withdrawal",
        "atm cash dispense", "debit card cash withdrawal",
    ),
    "Branch Withdrawal": (
        "bank counter cash", "teller cash disbursement",
        "branch cash debit", "over counter withdrawal",
    ),
    "Cardless Withdrawal": (
        "card free cash withdrawal", "otp cash withdrawal",
        "mobile enabled cash dispense", "cardless atm debit",
    ),

    # REFUNDS
    "Merchant Refund": (
        "purchase amount returned", "merchant reimbursement",
        "retail refund credit", "returned goods proceeds",
    ),
    "Order Cancellation": (
        "cancelled booking refund", "order cancellation credit",
        "cancelled purchase proceeds", "booking amount returned",
    ),
    "Payment Reversal": (
        "reversed debit credit", "payment amount restored",
        "transaction amount reversed", "original debit returned",
    ),
    "Failed Transaction Refund": (
        "unsuccessful transfer returned", "failed debit restored",
        "failed payment reimbursement", "transaction failure credit",
    ),

    # BANK CHARGES
    "Annual Fee": (
        "yearly card charges", "annual banking dues",
        "yearly account service fee", "annual facility charge",
    ),
    "SMS Charges": (
        "mobile alert fee", "bank notification charges",
        "transaction message fee", "sms facility debit",
    ),
    "Late Fee": (
        "overdue payment penalty", "delayed installment fee",
        "late settlement charges", "payment delay penalty",
    ),
    "Service Charge": (
        "bank facility fee", "transaction processing charge",
        "banking administration fee", "account service debit",
    ),
    "Minimum Balance Penalty": (
        "low balance penalty", "required balance shortfall",
        "account balance penalty", "non maintenance fee",
    ),
}


@dataclass(frozen=True)
class ContextPhrase:
    text: str
    family_id: str
    category: str
    subcategory: str
    origin: str


# Shared wording variations, independent of category.
CONTEXT_VARIANTS = (
    "{phrase}",
    "payment for {phrase}",
    "{phrase} transaction",
    "towards {phrase}",
)


def build_context_vocabulary():
    """Build normalized phrases with stable family identifiers."""

    base_contexts = defaultdict(set)

    for merchant in EXPANDED_MERCHANTS:

        key = (
            merchant.category,
            merchant.subcategory,
        )

        base_contexts[key].update(
            normalize_alias(keyword)
            for keyword in merchant.keywords
        )

    vocabulary = {}

    for category in CATEGORIES:

        for subcategory in category.subcategories:

            key = (category.name, subcategory)

            original = base_contexts[key]

            curated = {
                normalize_alias(phrase)
                for phrase in SUBCATEGORY_CONTEXTS[subcategory]
            }

            all_phrases = sorted(original | curated)

            contexts = {}

            for phrase in all_phrases:

                family_id = (
                    f"{slugify(category.name)}__"
                    f"{slugify(subcategory)}__"
                    f"{slugify(phrase)}"
                )

                origin = (
                    "SEED"
                    if phrase in original
                    else "CURATED"
                )

                for pattern in CONTEXT_VARIANTS:

                    text = normalize_alias(
                        pattern.format(phrase=phrase)
                    )

                    contexts.setdefault(
                        text,
                        ContextPhrase(
                            text=text,
                            family_id=family_id,
                            category=category.name,
                            subcategory=subcategory,
                            origin=origin,
                        ),
                    )

            vocabulary[key] = tuple(
                contexts.values()
            )

    return vocabulary


CONTEXT_VOCABULARY = build_context_vocabulary()


def get_contexts(category, subcategory):
    """Return context phrases for a taxonomy pair."""

    return CONTEXT_VOCABULARY.get(
        (category, subcategory),
        (),
    )


def get_all_contexts():
    """Return the complete contextual vocabulary."""

    return tuple(
        context
        for contexts in CONTEXT_VOCABULARY.values()
        for context in contexts
    )


def build_context_index():
    """Preserve phrases that appear in multiple categories."""

    index = defaultdict(set)

    for context in get_all_contexts():

        index[context.text].add(
            (context.category, context.subcategory)
        )

    return {
        text: frozenset(labels)
        for text, labels in index.items()
    }


def validate_context_vocabulary():

    required = {
        (category.name, subcategory)
        for category in CATEGORIES
        for subcategory in category.subcategories
    }

    required_names = {
        subcategory
        for _, subcategory in required
    }

    if set(SUBCATEGORY_CONTEXTS) != required_names:
        raise ValueError(
            "Curated context coverage mismatch."
        )

    if set(CONTEXT_VOCABULARY) != required:
        raise ValueError(
            "Incomplete context vocabulary coverage."
        )

    for key, contexts in CONTEXT_VOCABULARY.items():

        if not contexts:
            raise ValueError(
                f"Missing context phrases: {key}"
            )

        texts = [context.text for context in contexts]

        if len(texts) != len(set(texts)):
            raise ValueError(
                f"Duplicate context phrases: {key}"
            )

        for context in contexts:

            if not context.text or not context.family_id:
                raise ValueError(
                    "Invalid context phrase."
                )

            if (
                context.category,
                context.subcategory,
            ) != key:
                raise ValueError(
                    "Context label mismatch."
                )

    unique_phrases = {
        context.text
        for context in get_all_contexts()
    }

    if len(unique_phrases) < 1000:
        raise ValueError(
            "Context vocabulary target not achieved."
        )


validate_context_vocabulary()

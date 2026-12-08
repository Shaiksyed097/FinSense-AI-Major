
"""Seed merchant catalog for FinSense AI 2.0."""

import re
from collections import defaultdict

from backend.config.merchant_schema import (
    MerchantProfile,
    normalize_alias,
)

CATALOG_VERSION = "2.0.0"


def slugify(value: str) -> str:
    """Create a stable merchant identifier."""
    value = normalize_alias(value)
    value = re.sub(r"[^a-z0-9]+", "_", value)
    return value.strip("_")


def create_merchant(
    name,
    category,
    subcategory,
    keywords,
    min_amount,
    max_amount,
    aliases=(),
    payment_modes=("UPI", "CARD"),
    direction="DEBIT",
    group=None,
    fictional=False,
):
    """Construct a validated merchant profile."""

    group = group or slugify(name)

    merchant_id = (
        f"{slugify(name)}_"
        f"{slugify(subcategory)}_"
        f"{direction.lower()}"
    )

    return MerchantProfile(
        merchant_id=merchant_id,
        canonical_name=name,
        merchant_group=group,
        category=category,
        subcategory=subcategory,
        transaction_type=direction,
        aliases=aliases or (name,),
        keywords=keywords,
        payment_modes=payment_modes,
        min_amount=min_amount,
        max_amount=max_amount,
        is_fictional=fictional,
    )


# --------------------------------------------------
# 01. FOOD & DINING
# --------------------------------------------------

FOOD_MERCHANTS = [
    create_merchant(
        "Swiggy", "Food & Dining", "Food Delivery",
        ("food order", "meal delivery", "dinner order"),
        50, 5000,
        aliases=("SWIGGY", "SWIGGY FOOD", "SWIGGY ONLINE"),
    ),
    create_merchant(
        "Zomato", "Food & Dining", "Food Delivery",
        ("restaurant order", "food delivery", "lunch order"),
        50, 5000,
        aliases=("ZOMATO", "ZOMATO FOOD"),
    ),
    create_merchant(
        "Dominos", "Food & Dining", "Fast Food",
        ("pizza order", "meal purchase", "takeaway"),
        100, 4000,
        aliases=("DOMINOS", "DOMINOS PIZZA"),
    ),
    create_merchant(
        "Starbucks", "Food & Dining", "Cafe",
        ("coffee purchase", "cafe bill", "beverage order"),
        100, 3000,
    ),
    create_merchant(
        "McDonalds", "Food & Dining", "Fast Food",
        ("burger order", "meal payment", "fast food"),
        80, 3000,
        aliases=("MCDONALDS", "MC DONALDS"),
    ),
]


# --------------------------------------------------
# 02. TRAVEL & TRANSPORT
# --------------------------------------------------

TRAVEL_MERCHANTS = [
    create_merchant(
        "Uber", "Travel & Transport", "Cab",
        ("cab fare", "ride payment", "trip charge"),
        50, 5000,
        aliases=("UBER", "UBER INDIA", "UBER TRIP"),
    ),
    create_merchant(
        "Ola", "Travel & Transport", "Cab",
        ("taxi fare", "ride booking", "cab payment"),
        50, 5000,
        aliases=("OLA", "OLA CABS"),
    ),
    create_merchant(
        "IRCTC", "Travel & Transport", "Train",
        ("railway booking", "train ticket", "rail fare"),
        50, 20000,
    ),
    create_merchant(
        "IndiGo", "Travel & Transport", "Flight",
        ("flight ticket", "airfare", "airline booking"),
        1500, 100000,
    ),
    create_merchant(
        "RedBus", "Travel & Transport", "Bus",
        ("bus ticket", "bus reservation", "travel booking"),
        100, 8000,
    ),
    create_merchant(
        "MakeMyTrip", "Travel & Transport", "Hotel",
        ("hotel booking", "room reservation", "hotel stay"),
        500, 50000,
        aliases=("MAKEMYTRIP", "MMT"),
    ),
]


# --------------------------------------------------
# 03. EMI & LOANS
# --------------------------------------------------

LOAN_MERCHANTS = [
    create_merchant(
        "Bajaj Finserv", "EMI & Loans", "Personal Loan",
        ("loan installment", "emi deduction", "loan repayment"),
        500, 100000,
        aliases=("BAJAJ FINSERV", "BAJAJ FINANCE"),
        payment_modes=("ACH", "NACH", "BANK_INTERNAL"),
    ),
    create_merchant(
        "HDFC Bank", "EMI & Loans", "Home Loan",
        ("home loan emi", "housing installment", "loan debit"),
        3000, 150000,
        aliases=("HDFC BANK", "HDFC"),
        payment_modes=("NACH", "ACH", "BANK_INTERNAL"),
    ),
    create_merchant(
        "State Bank of India", "EMI & Loans", "Education Loan",
        ("education loan emi", "student loan repayment"),
        1000, 50000,
        aliases=("SBI", "STATE BANK OF INDIA"),
        payment_modes=("NACH", "BANK_INTERNAL"),
    ),
]


# --------------------------------------------------
# 04. INVESTMENT
# --------------------------------------------------

INVESTMENT_MERCHANTS = [
    create_merchant(
        "Zerodha", "Investment", "Stocks",
        ("stock purchase", "equity investment", "trading funds"),
        100, 200000,
        aliases=("ZERODHA", "ZERODHA BROKING"),
        payment_modes=("UPI", "NEFT", "NET_BANKING"),
    ),
    create_merchant(
        "Groww", "Investment", "Mutual Funds",
        ("mutual fund purchase", "fund investment", "mf order"),
        100, 100000,
    ),
    create_merchant(
        "Groww", "Investment", "Redemption",
        ("fund redemption", "investment withdrawal"),
        100, 200000,
        payment_modes=("NEFT", "IMPS"),
        direction="CREDIT",
    ),
    create_merchant(
        "HDFC Mutual Fund", "Investment", "SIP",
        ("sip contribution", "monthly investment", "sip debit"),
        100, 100000,
        payment_modes=("NACH", "UPI", "ACH"),
    ),
]


# --------------------------------------------------
# 05. SHOPPING
# --------------------------------------------------

SHOPPING_MERCHANTS = [
    create_merchant(
        "Amazon", "Shopping", "Online Shopping",
        ("online purchase", "product order", "shopping payment"),
        100, 100000,
        aliases=("AMAZON", "AMAZON INDIA"),
        group="amazon",
    ),
    create_merchant(
        "Flipkart", "Shopping", "Electronics",
        ("electronics order", "mobile purchase", "device payment"),
        100, 150000,
    ),
    create_merchant(
        "Myntra", "Shopping", "Clothing",
        ("fashion order", "clothing purchase", "apparel payment"),
        200, 20000,
    ),
    create_merchant(
        "IKEA", "Shopping", "Furniture",
        ("furniture purchase", "home furnishing", "retail bill"),
        200, 150000,
    ),
]


# --------------------------------------------------
# 06. GROCERIES
# --------------------------------------------------

GROCERY_MERCHANTS = [
    create_merchant(
        "Blinkit", "Groceries", "Online Grocery",
        ("grocery order", "vegetable purchase", "daily essentials"),
        50, 10000,
    ),
    create_merchant(
        "Zepto", "Groceries", "Online Grocery",
        ("grocery delivery", "fruit order", "household supplies"),
        50, 10000,
    ),
    create_merchant(
        "Swiggy Instamart", "Groceries", "Online Grocery",
        ("grocery order", "fresh vegetables", "daily essentials"),
        50, 10000,
        aliases=("INSTAMART", "SWIGGY INSTAMART", "SWIGGY"),
        group="swiggy",
    ),
    create_merchant(
        "DMart", "Groceries", "Supermarket",
        ("supermarket bill", "grocery purchase", "food supplies"),
        100, 20000,
        aliases=("DMART", "D MART"),
    ),
]


# --------------------------------------------------
# 07. HEALTHCARE
# --------------------------------------------------

HEALTHCARE_MERCHANTS = [
    create_merchant(
        "Apollo Hospitals", "Healthcare", "Hospital",
        ("hospital bill", "medical treatment", "patient charges"),
        200, 200000,
        group="apollo",
    ),
    create_merchant(
        "Apollo Pharmacy", "Healthcare", "Pharmacy",
        ("medicine purchase", "prescription payment"),
        50, 20000,
        group="apollo",
    ),
    create_merchant(
        "Dr Lal PathLabs", "Healthcare", "Diagnostics",
        ("blood test", "diagnostic charges", "lab test"),
        200, 20000,
    ),
]


# --------------------------------------------------
# 08. EDUCATION
# --------------------------------------------------

EDUCATION_MERCHANTS = [
    create_merchant(
        "Lovely Professional University",
        "Education", "Tuition Fees",
        ("semester fees", "tuition payment", "academic fees"),
        1000, 250000,
        aliases=("LPU", "LOVELY PROFESSIONAL UNIVERSITY"),
        payment_modes=("NEFT", "UPI", "NET_BANKING"),
    ),
    create_merchant(
        "Coursera", "Education", "Online Course",
        ("course enrollment", "learning fee", "certificate course"),
        300, 50000,
    ),
    create_merchant(
        "Udemy", "Education", "Online Course",
        ("course purchase", "training program", "online learning"),
        300, 20000,
    ),
]


# --------------------------------------------------
# 09. ENTERTAINMENT
# --------------------------------------------------

ENTERTAINMENT_MERCHANTS = [
    create_merchant(
        "BookMyShow", "Entertainment", "Cinema",
        ("movie ticket", "cinema booking", "film reservation"),
        100, 5000,
    ),
    create_merchant(
        "PVR INOX", "Entertainment", "Cinema",
        ("cinema ticket", "movie booking", "theatre payment"),
        100, 5000,
        aliases=("PVR", "INOX", "PVR INOX"),
    ),
    create_merchant(
        "Steam", "Entertainment", "Gaming",
        ("game purchase", "gaming payment", "digital game"),
        100, 15000,
    ),
]


# --------------------------------------------------
# 10. UTILITIES
# --------------------------------------------------

UTILITY_MERCHANTS = [
    create_merchant(
        "PSPCL", "Utilities", "Electricity",
        ("electricity bill", "power charges", "electric bill"),
        100, 30000,
    ),
    create_merchant(
        "Jio", "Utilities", "Mobile Recharge",
        ("mobile recharge", "prepaid plan", "data recharge"),
        10, 5000,
        aliases=("JIO", "RELIANCE JIO"),
    ),
    create_merchant(
        "Airtel", "Utilities", "Broadband",
        ("internet bill", "broadband payment", "wifi recharge"),
        200, 10000,
    ),
    create_merchant(
        "Amazon Pay", "Utilities", "Electricity",
        ("electricity bill", "power bill payment"),
        100, 30000,
        aliases=("AMAZON PAY", "AMAZON"),
        group="amazon",
    ),
]


# --------------------------------------------------
# 11. RENT & HOUSING
# --------------------------------------------------

HOUSING_MERCHANTS = [
    create_merchant(
        "Greenview Residency", "Rent & Housing", "House Rent",
        ("monthly rent", "house rent", "rental payment"),
        2000, 100000,
        payment_modes=("UPI", "NEFT", "IMPS"),
        fictional=True,
    ),
    create_merchant(
        "Sunrise Student Hostel",
        "Rent & Housing", "Hostel Rent",
        ("hostel fee", "room rent", "monthly hostel payment"),
        1000, 30000,
        fictional=True,
    ),
    create_merchant(
        "Bluehaven Properties",
        "Rent & Housing", "Rental Income",
        ("rent received", "tenant rent", "rental income"),
        2000, 100000,
        direction="CREDIT",
        payment_modes=("UPI", "NEFT", "IMPS"),
        fictional=True,
    ),
]


# --------------------------------------------------
# 12. SALARY & INCOME
# --------------------------------------------------

INCOME_MERCHANTS = [
    create_merchant(
        "Infosys", "Salary & Income", "Salary",
        ("salary credit", "monthly payroll", "salary received"),
        10000, 300000,
        direction="CREDIT",
        payment_modes=("NEFT", "BANK_INTERNAL"),
    ),
    create_merchant(
        "TCS", "Salary & Income", "Salary",
        ("payroll credit", "salary deposit", "monthly salary"),
        10000, 300000,
        direction="CREDIT",
        payment_modes=("NEFT", "BANK_INTERNAL"),
    ),
    create_merchant(
        "Upwork", "Salary & Income", "Freelance Income",
        ("freelance earnings", "project payment", "service income"),
        500, 200000,
        direction="CREDIT",
        payment_modes=("NEFT", "BANK_INTERNAL"),
    ),
]


# --------------------------------------------------
# 13. INSURANCE
# --------------------------------------------------

INSURANCE_MERCHANTS = [
    create_merchant(
        "LIC", "Insurance", "Life Insurance",
        ("insurance premium", "policy renewal", "lic premium"),
        500, 100000,
        payment_modes=("NACH", "UPI", "NET_BANKING"),
    ),
    create_merchant(
        "Star Health", "Insurance", "Health Insurance",
        ("health premium", "medical insurance", "policy payment"),
        500, 100000,
    ),
    create_merchant(
        "Star Health", "Insurance", "Claim Settlement",
        ("claim settlement", "insurance reimbursement"),
        500, 300000,
        direction="CREDIT",
        payment_modes=("NEFT", "BANK_INTERNAL"),
    ),
]


# --------------------------------------------------
# 14. SUBSCRIPTIONS
# --------------------------------------------------

SUBSCRIPTION_MERCHANTS = [
    create_merchant(
        "Netflix", "Subscriptions", "OTT",
        ("monthly subscription", "streaming plan", "ott renewal"),
        100, 2000,
        payment_modes=("CARD", "UPI", "NACH"),
    ),
    create_merchant(
        "Spotify", "Subscriptions", "Music",
        ("music subscription", "premium renewal", "monthly plan"),
        50, 2000,
    ),
    create_merchant(
        "Amazon Prime", "Subscriptions", "OTT",
        ("prime membership", "annual subscription", "plan renewal"),
        100, 3000,
        aliases=("AMAZON PRIME", "AMAZON"),
        group="amazon",
    ),
    create_merchant(
        "Microsoft", "Subscriptions", "Software",
        ("software subscription", "license renewal", "monthly plan"),
        100, 30000,
    ),
]


# --------------------------------------------------
# 15. FUEL
# --------------------------------------------------

FUEL_MERCHANTS = [
    create_merchant(
        "Indian Oil", "Fuel", "Petrol",
        ("petrol purchase", "fuel payment", "vehicle refueling"),
        50, 15000,
        aliases=("INDIAN OIL", "IOCL"),
    ),
    create_merchant(
        "Bharat Petroleum", "Fuel", "Diesel",
        ("diesel purchase", "diesel refill", "fuel bill"),
        100, 30000,
        aliases=("BHARAT PETROLEUM", "BPCL"),
    ),
    create_merchant(
        "Hindustan Petroleum", "Fuel", "Petrol",
        ("petrol refill", "fuel station payment", "fuel purchase"),
        50, 15000,
        aliases=("HINDUSTAN PETROLEUM", "HPCL"),
    ),
]


# --------------------------------------------------
# 16. PERSONAL CARE
# --------------------------------------------------

PERSONAL_CARE_MERCHANTS = [
    create_merchant(
        "Naturals Salon", "Personal Care", "Salon",
        ("haircut", "salon service", "hair styling"),
        100, 10000,
    ),
    create_merchant(
        "Nykaa", "Personal Care", "Cosmetics",
        ("cosmetics order", "beauty products", "skincare purchase"),
        100, 20000,
    ),
    create_merchant(
        "Cult Fit", "Personal Care", "Fitness",
        ("gym fee", "fitness training", "workout session"),
        200, 30000,
        aliases=("CULT FIT", "CULTFIT"),
    ),
]


# --------------------------------------------------
# 17. TRANSFERS
# --------------------------------------------------

TRANSFER_MERCHANTS = [
    create_merchant(
        "Demo Contact Alpha", "Transfers", "Peer-to-Peer",
        ("money sent", "personal transfer", "fund transfer"),
        10, 100000,
        payment_modes=("UPI", "IMPS"),
        fictional=True,
    ),
    create_merchant(
        "Demo Contact Alpha", "Transfers", "Peer-to-Peer",
        ("money received", "incoming transfer", "funds received"),
        10, 100000,
        direction="CREDIT",
        payment_modes=("UPI", "IMPS"),
        fictional=True,
    ),
    create_merchant(
        "Own Savings Account", "Transfers", "Self Transfer",
        ("self transfer", "own account transfer"),
        100, 200000,
        payment_modes=("NEFT", "IMPS", "BANK_INTERNAL"),
        fictional=True,
    ),
]


# --------------------------------------------------
# 18. CASH WITHDRAWAL
# --------------------------------------------------

CASH_MERCHANTS = [
    create_merchant(
        "SBI ATM", "Cash Withdrawal", "ATM Withdrawal",
        ("atm cash withdrawal", "cash dispensed", "atm debit"),
        100, 40000,
        payment_modes=("ATM",),
        group="state_bank_of_india",
    ),
    create_merchant(
        "HDFC ATM", "Cash Withdrawal", "ATM Withdrawal",
        ("cash withdrawal", "atm transaction", "cash dispensed"),
        100, 40000,
        payment_modes=("ATM",),
        group="hdfc_bank",
    ),
    create_merchant(
        "ICICI ATM", "Cash Withdrawal", "Cardless Withdrawal",
        ("cardless cash", "cardless withdrawal", "cash dispensed"),
        100, 20000,
        payment_modes=("ATM",),
        group="icici_bank",
    ),
]


# --------------------------------------------------
# 19. REFUNDS
# --------------------------------------------------

REFUND_MERCHANTS = [
    create_merchant(
        "Amazon", "Refunds", "Merchant Refund",
        ("order refund", "refund credited", "returned purchase"),
        50, 100000,
        direction="CREDIT",
        payment_modes=("CARD", "UPI", "BANK_INTERNAL"),
        group="amazon",
    ),
    create_merchant(
        "Flipkart", "Refunds", "Order Cancellation",
        ("cancelled order refund", "cancellation credit"),
        50, 100000,
        direction="CREDIT",
        payment_modes=("CARD", "UPI", "BANK_INTERNAL"),
    ),
    create_merchant(
        "Swiggy", "Refunds", "Merchant Refund",
        ("food order refund", "refund received"),
        20, 5000,
        direction="CREDIT",
        payment_modes=("UPI", "CARD"),
        group="swiggy",
    ),
]


# --------------------------------------------------
# 20. BANK CHARGES
# --------------------------------------------------

BANK_CHARGE_MERCHANTS = [
    create_merchant(
        "State Bank of India", "Bank Charges", "SMS Charges",
        ("sms alert charges", "sms service fee"),
        5, 500,
        aliases=("SBI", "STATE BANK OF INDIA"),
        payment_modes=("BANK_INTERNAL",),
    ),
    create_merchant(
        "HDFC Bank", "Bank Charges", "Annual Fee",
        ("annual card fee", "annual maintenance charge"),
        100, 10000,
        aliases=("HDFC", "HDFC BANK"),
        payment_modes=("BANK_INTERNAL",),
    ),
    create_merchant(
        "ICICI Bank", "Bank Charges", "Service Charge",
        ("bank service charge", "processing fee"),
        10, 10000,
        aliases=("ICICI", "ICICI BANK"),
        payment_modes=("BANK_INTERNAL",),
    ),
]


MERCHANT_CATALOG = tuple(
    FOOD_MERCHANTS
    + TRAVEL_MERCHANTS
    + LOAN_MERCHANTS
    + INVESTMENT_MERCHANTS
    + SHOPPING_MERCHANTS
    + GROCERY_MERCHANTS
    + HEALTHCARE_MERCHANTS
    + EDUCATION_MERCHANTS
    + ENTERTAINMENT_MERCHANTS
    + UTILITY_MERCHANTS
    + HOUSING_MERCHANTS
    + INCOME_MERCHANTS
    + INSURANCE_MERCHANTS
    + SUBSCRIPTION_MERCHANTS
    + FUEL_MERCHANTS
    + PERSONAL_CARE_MERCHANTS
    + TRANSFER_MERCHANTS
    + CASH_MERCHANTS
    + REFUND_MERCHANTS
    + BANK_CHARGE_MERCHANTS
)


def get_merchants_by_category(category):
    return tuple(
        merchant
        for merchant in MERCHANT_CATALOG
        if merchant.category == category
    )


def get_merchants_by_subcategory(category, subcategory):
    return tuple(
        merchant
        for merchant in MERCHANT_CATALOG
        if merchant.category == category
        and merchant.subcategory == subcategory
    )


def build_alias_index():
    """Preserve multiple profiles for ambiguous aliases."""

    index = defaultdict(list)

    for merchant in MERCHANT_CATALOG:
        for alias in merchant.normalized_aliases:
            index[alias].append(merchant)

    return {
        alias: tuple(profiles)
        for alias, profiles in index.items()
    }


def validate_catalog():
    ids = [
        merchant.merchant_id
        for merchant in MERCHANT_CATALOG
    ]

    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate merchant IDs detected.")

    alias_groups = defaultdict(set)

    for merchant in MERCHANT_CATALOG:
        for alias in merchant.normalized_aliases:
            alias_groups[alias].add(
                merchant.merchant_group
            )

    conflicts = {
        alias: groups
        for alias, groups in alias_groups.items()
        if len(groups) > 1
    }

    if conflicts:
        raise ValueError(
            f"Cross-group alias conflicts: {conflicts}"
        )


validate_catalog()


"""Centralized financial transaction taxonomy for FinSense AI 2.0."""

from dataclasses import dataclass
from typing import Literal


TAXONOMY_VERSION = "2.0.0"

Direction = Literal["DEBIT", "CREDIT", "BOTH"]

UNKNOWN_CATEGORY = "Unknown"


@dataclass(frozen=True)
class CategoryDefinition:
    id: int
    name: str
    direction: Direction
    description: str
    subcategories: tuple[str, ...]


CATEGORIES = (
    CategoryDefinition(
        0,
        "Food & Dining",
        "DEBIT",
        "Prepared food, restaurants and food delivery.",
        ("Restaurant", "Food Delivery", "Cafe", "Fast Food"),
    ),
    CategoryDefinition(
        1,
        "Travel & Transport",
        "DEBIT",
        "Passenger transportation and travel bookings.",
        ("Cab", "Train", "Bus", "Flight", "Hotel", "Metro"),
    ),
    CategoryDefinition(
        2,
        "EMI & Loans",
        "DEBIT",
        "Loan repayments and installment payments.",
        ("Home Loan", "Personal Loan", "Vehicle Loan",
         "Education Loan", "Credit Card EMI"),
    ),
    CategoryDefinition(
        3,
        "Investment",
        "BOTH",
        "Investment contributions and redemptions.",
        ("Stocks", "Mutual Funds", "SIP", "ETF",
         "Fixed Deposit", "PPF", "Redemption"),
    ),
    CategoryDefinition(
        4,
        "Shopping",
        "DEBIT",
        "General retail and consumer product purchases.",
        ("Electronics", "Clothing", "Furniture",
         "Online Shopping", "Retail"),
    ),
    CategoryDefinition(
        5,
        "Groceries",
        "DEBIT",
        "Food ingredients and household essentials.",
        ("Supermarket", "Online Grocery", "Vegetables",
         "Dairy", "Household Essentials"),
    ),
    CategoryDefinition(
        6,
        "Healthcare",
        "DEBIT",
        "Medical services and health-related purchases.",
        ("Hospital", "Pharmacy", "Diagnostics",
         "Doctor Consultation", "Dental Care"),
    ),
    CategoryDefinition(
        7,
        "Education",
        "DEBIT",
        "Academic fees and learning expenses.",
        ("Tuition Fees", "Online Course", "Books",
         "Exam Fees", "Coaching"),
    ),
    CategoryDefinition(
        8,
        "Entertainment",
        "DEBIT",
        "Non-recurring recreational expenses.",
        ("Cinema", "Gaming", "Events",
         "Amusement Park", "Sports"),
    ),
    CategoryDefinition(
        9,
        "Utilities",
        "DEBIT",
        "Essential household and communication services.",
        ("Electricity", "Water", "Gas",
         "Mobile Recharge", "Broadband"),
    ),
    CategoryDefinition(
        10,
        "Rent & Housing",
        "BOTH",
        "Rental payments, rental income and housing costs.",
        ("House Rent", "Hostel Rent", "PG Rent",
         "Maintenance", "Rental Income"),
    ),
    CategoryDefinition(
        11,
        "Salary & Income",
        "CREDIT",
        "Employment and earned income.",
        ("Salary", "Bonus", "Freelance Income",
         "Business Income", "Stipend", "Interest Income"),
    ),
    CategoryDefinition(
        12,
        "Insurance",
        "BOTH",
        "Insurance premiums and claim settlements.",
        ("Life Insurance", "Health Insurance",
         "Vehicle Insurance", "Travel Insurance",
         "Claim Settlement"),
    ),
    CategoryDefinition(
        13,
        "Subscriptions",
        "DEBIT",
        "Recurring digital and membership services.",
        ("OTT", "Music", "Software",
         "Cloud Storage", "Membership"),
    ),
    CategoryDefinition(
        14,
        "Fuel",
        "DEBIT",
        "Vehicle fuel and charging expenses.",
        ("Petrol", "Diesel", "CNG", "EV Charging"),
    ),
    CategoryDefinition(
        15,
        "Personal Care",
        "DEBIT",
        "Personal grooming and wellness purchases.",
        ("Salon", "Cosmetics", "Spa",
         "Fitness", "Grooming"),
    ),
    CategoryDefinition(
        16,
        "Transfers",
        "BOTH",
        "Movement of money between people or accounts.",
        ("Peer-to-Peer", "Self Transfer",
         "Family Transfer", "Bank Transfer"),
    ),
    CategoryDefinition(
        17,
        "Cash Withdrawal",
        "DEBIT",
        "Withdrawal of physical cash.",
        ("ATM Withdrawal", "Branch Withdrawal",
         "Cardless Withdrawal"),
    ),
    CategoryDefinition(
        18,
        "Refunds",
        "CREDIT",
        "Returned payments and transaction reversals.",
        ("Merchant Refund", "Order Cancellation",
         "Payment Reversal", "Failed Transaction Refund"),
    ),
    CategoryDefinition(
        19,
        "Bank Charges",
        "DEBIT",
        "Banking service fees and penalties.",
        ("Annual Fee", "SMS Charges", "Late Fee",
         "Service Charge", "Minimum Balance Penalty"),
    ),
)


# Centralized label mappings
CATEGORY_NAMES = tuple(category.name for category in CATEGORIES)

NUM_CATEGORIES = len(CATEGORIES)

CATEGORY_TO_ID = {
    category.name: category.id
    for category in CATEGORIES
}

ID_TO_CATEGORY = {
    category.id: category.name
    for category in CATEGORIES
}

CATEGORY_METADATA = {
    category.name: category
    for category in CATEGORIES
}


def get_subcategories(category: str) -> tuple[str, ...]:
    """Return supported subcategories."""
    definition = CATEGORY_METADATA.get(category)
    return definition.subcategories if definition else ()


def is_valid_category(category: str) -> bool:
    """Check whether a category belongs to the taxonomy."""
    return category in CATEGORY_METADATA


def is_valid_subcategory(category: str, subcategory: str) -> bool:
    """Validate a category-subcategory relationship."""
    return subcategory in get_subcategories(category)


def is_valid_direction(category: str, direction: str) -> bool:
    """Check whether a transaction direction is supported."""
    definition = CATEGORY_METADATA.get(category)
    direction = direction.strip().upper()

    if definition is None:
        return False

    if direction not in ("DEBIT", "CREDIT"):
        return False

    return (
        definition.direction == "BOTH"
        or definition.direction == direction
    )


def validate_taxonomy() -> None:
    """Validate taxonomy consistency."""
    ids = [category.id for category in CATEGORIES]
    names = [category.name for category in CATEGORIES]

    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate category IDs detected.")

    if len(names) != len(set(names)):
        raise ValueError("Duplicate category names detected.")

    if sorted(ids) != list(range(NUM_CATEGORIES)):
        raise ValueError("Category IDs must be contiguous.")

    for category in CATEGORIES:
        if category.direction not in ("DEBIT", "CREDIT", "BOTH"):
            raise ValueError(f"Invalid direction: {category.name}")

        if not category.subcategories:
            raise ValueError(f"Missing subcategories: {category.name}")

        if len(category.subcategories) != len(set(category.subcategories)):
            raise ValueError(f"Duplicate subcategories: {category.name}")

    if UNKNOWN_CATEGORY in CATEGORY_METADATA:
        raise ValueError("Unknown must remain outside training labels.")


validate_taxonomy()

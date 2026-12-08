
"""Additional merchant profiles covering missing subcategories."""

from backend.config.merchant_catalog import create_merchant


EXTENDED_MERCHANTS = (

    # FOOD & DINING

    create_merchant(
        "Barbeque Nation", "Food & Dining", "Restaurant",
        ("buffet dinner", "restaurant bill", "table dining",
         "family meal", "dine in payment"),
        300, 15000,
        aliases=("BARBEQUE NATION", "BBQ NATION"),
    ),

    # TRAVEL & TRANSPORT

    create_merchant(
        "Delhi Metro", "Travel & Transport", "Metro",
        ("metro fare", "smart card recharge", "metro ticket",
         "station travel", "metro pass"),
        10, 3000,
        aliases=("DELHI METRO", "DMRC"),
    ),

    # EMI & LOANS

    create_merchant(
        "Mahindra Finance", "EMI & Loans", "Vehicle Loan",
        ("vehicle installment", "car loan repayment",
         "auto loan debit", "vehicle emi"),
        1000, 100000,
        aliases=("MAHINDRA FINANCE", "MMFSL"),
        payment_modes=("NACH", "ACH", "BANK_INTERNAL"),
    ),

    create_merchant(
        "ICICI Bank", "EMI & Loans", "Credit Card EMI",
        ("card installment", "credit card emi",
         "monthly card repayment", "emi conversion"),
        500, 100000,
        aliases=("ICICI", "ICICI BANK"),
        payment_modes=("BANK_INTERNAL", "NACH"),
    ),

    # INVESTMENT

    create_merchant(
        "Groww", "Investment", "ETF",
        ("etf purchase", "exchange traded fund",
         "index fund units", "etf investment"),
        100, 200000,
        payment_modes=("UPI", "NEFT", "NET_BANKING"),
    ),

    create_merchant(
        "State Bank of India", "Investment", "Fixed Deposit",
        ("fixed deposit opening", "term deposit",
         "fd booking", "deposit investment"),
        1000, 500000,
        aliases=("SBI", "STATE BANK OF INDIA"),
        payment_modes=("BANK_INTERNAL", "NET_BANKING"),
    ),

    create_merchant(
        "State Bank of India", "Investment", "PPF",
        ("ppf contribution", "provident fund deposit",
         "public provident fund", "ppf installment"),
        500, 150000,
        aliases=("SBI", "STATE BANK OF INDIA"),
        payment_modes=("BANK_INTERNAL", "NEFT"),
    ),

    # SHOPPING

    create_merchant(
        "Reliance Trends", "Shopping", "Retail",
        ("retail purchase", "store shopping",
         "counter bill", "in store purchase"),
        100, 30000,
        aliases=("RELIANCE TRENDS", "TRENDS"),
    ),

    # GROCERIES

    create_merchant(
        "Amul", "Groceries", "Dairy",
        ("milk purchase", "dairy products",
         "curd purchase", "milk delivery"),
        20, 5000,
        aliases=("AMUL", "AMUL DAIRY"),
    ),

    create_merchant(
        "Demo Fresh Harvest Market",
        "Groceries", "Vegetables",
        ("fresh vegetables", "fruit purchase",
         "vegetable market", "produce bill"),
        20, 5000,
        fictional=True,
    ),

    create_merchant(
        "Demo Everyday Essentials",
        "Groceries", "Household Essentials",
        ("cleaning supplies", "household products",
         "daily essentials", "kitchen supplies"),
        50, 10000,
        fictional=True,
    ),

    # HEALTHCARE

    create_merchant(
        "Clove Dental", "Healthcare", "Dental Care",
        ("dental treatment", "tooth cleaning",
         "dentist fee", "dental procedure"),
        300, 100000,
    ),

    create_merchant(
        "Practo", "Healthcare", "Doctor Consultation",
        ("doctor appointment", "consultation fee",
         "medical consultation", "online doctor"),
        100, 10000,
    ),

    # EDUCATION

    create_merchant(
        "Demo Scholar Bookstore", "Education", "Books",
        ("textbook purchase", "academic books",
         "study material", "reference books"),
        50, 15000,
        fictional=True,
    ),

    create_merchant(
        "ALLEN", "Education", "Coaching",
        ("coaching fees", "class enrollment",
         "exam preparation", "training fees"),
        500, 200000,
        aliases=("ALLEN", "ALLEN CAREER INSTITUTE"),
    ),

    create_merchant(
        "National Testing Agency", "Education", "Exam Fees",
        ("exam registration", "application fee",
         "entrance examination", "test registration"),
        100, 10000,
        aliases=("NTA", "NATIONAL TESTING AGENCY"),
        payment_modes=("UPI", "CARD", "NET_BANKING"),
    ),

    # ENTERTAINMENT

    create_merchant(
        "Wonderla", "Entertainment", "Amusement Park",
        ("park admission", "amusement ticket",
         "theme park entry", "ride pass"),
        300, 15000,
    ),

    create_merchant(
        "BookMyShow", "Entertainment", "Events",
        ("concert booking", "live event ticket",
         "music festival", "show admission"),
        100, 30000,
    ),

    create_merchant(
        "Demo Arena Tickets", "Entertainment", "Sports",
        ("match ticket", "stadium entry",
         "sports event", "tournament admission"),
        100, 30000,
        fictional=True,
    ),

    # UTILITIES

    create_merchant(
        "Indane", "Utilities", "Gas",
        ("gas cylinder booking", "lpg payment",
         "cooking gas", "gas refill"),
        200, 5000,
        aliases=("INDANE", "INDANE GAS"),
        group="indian_oil",
    ),

    create_merchant(
        "Delhi Jal Board", "Utilities", "Water",
        ("water bill", "water supply charges",
         "water utility payment", "water connection fee"),
        50, 20000,
        aliases=("DELHI JAL BOARD", "DJB"),
    ),

    # RENT & HOUSING

    create_merchant(
        "Demo Urban Stay PG", "Rent & Housing", "PG Rent",
        ("pg monthly rent", "paying guest fee",
         "accommodation rent", "room payment"),
        1000, 40000,
        fictional=True,
    ),

    create_merchant(
        "Demo Oakview Society",
        "Rent & Housing", "Maintenance",
        ("society maintenance", "apartment upkeep",
         "housing maintenance", "building charges"),
        100, 30000,
        fictional=True,
    ),

    # SALARY & INCOME

    create_merchant(
        "Infosys", "Salary & Income", "Bonus",
        ("performance bonus", "annual bonus",
         "employee incentive", "bonus credited"),
        1000, 300000,
        direction="CREDIT",
        payment_modes=("NEFT", "BANK_INTERNAL"),
    ),

    create_merchant(
        "Demo Horizon Trading",
        "Salary & Income", "Business Income",
        ("business receipts", "invoice settlement",
         "client revenue", "commercial payment"),
        100, 500000,
        direction="CREDIT",
        payment_modes=("NEFT", "IMPS", "UPI", "RTGS"),
        fictional=True,
    ),

    create_merchant(
        "Demo Research Institute",
        "Salary & Income", "Stipend",
        ("internship stipend", "research allowance",
         "training stipend", "monthly fellowship"),
        1000, 100000,
        direction="CREDIT",
        payment_modes=("NEFT", "BANK_INTERNAL"),
        fictional=True,
    ),

    create_merchant(
        "HDFC Bank", "Salary & Income", "Interest Income",
        ("savings interest", "deposit interest credit",
         "interest earned", "quarterly interest"),
        10, 100000,
        aliases=("HDFC", "HDFC BANK"),
        direction="CREDIT",
        payment_modes=("BANK_INTERNAL",),
    ),

    # INSURANCE

    create_merchant(
        "ICICI Lombard", "Insurance", "Vehicle Insurance",
        ("motor insurance premium", "car policy renewal",
         "vehicle coverage", "auto insurance"),
        500, 100000,
    ),

    create_merchant(
        "Tata AIG", "Insurance", "Travel Insurance",
        ("travel insurance premium", "trip protection",
         "travel policy purchase", "journey coverage"),
        100, 30000,
    ),

    # SUBSCRIPTIONS

    create_merchant(
        "Google One", "Subscriptions", "Cloud Storage",
        ("cloud storage renewal", "storage subscription",
         "drive storage plan", "cloud membership"),
        50, 20000,
        aliases=("GOOGLE ONE", "GOOGLE STORAGE"),
        group="google",
    ),

    create_merchant(
        "Demo Professional Club",
        "Subscriptions", "Membership",
        ("annual membership", "club subscription",
         "membership renewal", "member dues"),
        100, 50000,
        fictional=True,
    ),

    # FUEL

    create_merchant(
        "Indraprastha Gas", "Fuel", "CNG",
        ("cng refill", "vehicle gas filling",
         "cng station payment", "cng fuel"),
        50, 10000,
        aliases=("IGL", "INDRAPRASTHA GAS"),
    ),

    create_merchant(
        "Tata Power EZ Charge", "Fuel", "EV Charging",
        ("ev charging session", "electric vehicle charging",
         "charging station payment", "battery charging"),
        20, 5000,
        aliases=("TATA POWER EZ CHARGE", "EZ CHARGE"),
    ),

    # PERSONAL CARE

    create_merchant(
        "Demo Grooming Studio", "Personal Care", "Grooming",
        ("beard trimming", "grooming service",
         "personal grooming", "shaving service"),
        50, 5000,
        fictional=True,
    ),

    create_merchant(
        "Demo Serenity Wellness Spa",
        "Personal Care", "Spa",
        ("spa treatment", "massage service",
         "wellness session", "spa appointment"),
        200, 20000,
        fictional=True,
    ),

    # TRANSFERS

    create_merchant(
        "Demo Family Contact", "Transfers", "Family Transfer",
        ("family support", "money sent home",
         "family remittance", "household transfer"),
        100, 200000,
        payment_modes=("UPI", "NEFT", "IMPS"),
        fictional=True,
    ),

    create_merchant(
        "Demo Family Contact", "Transfers", "Family Transfer",
        ("family support received", "family remittance credit",
         "money received from family", "incoming family transfer"),
        100, 200000,
        direction="CREDIT",
        payment_modes=("UPI", "NEFT", "IMPS"),
        fictional=True,
    ),

    create_merchant(
        "Demo External Account", "Transfers", "Bank Transfer",
        ("interbank transfer", "beneficiary payment",
         "outgoing bank transfer", "fund remittance"),
        100, 500000,
        payment_modes=("NEFT", "IMPS", "RTGS"),
        fictional=True,
    ),

    create_merchant(
        "Demo External Account", "Transfers", "Bank Transfer",
        ("incoming bank transfer", "beneficiary credit",
         "funds received", "inward remittance"),
        100, 500000,
        direction="CREDIT",
        payment_modes=("NEFT", "IMPS", "RTGS"),
        fictional=True,
    ),
        create_merchant(
        "Own Savings Account",
        "Transfers",
        "Self Transfer",
        (
            "self transfer received",
            "own account credit",
            "incoming self transfer",
            "internal transfer received",
        ),
        100, 200000,
        direction="CREDIT",
        payment_modes=(
            "NEFT",
            "IMPS",
            "BANK_INTERNAL",
        ),
        fictional=True,
    ),
    # CASH WITHDRAWAL

    create_merchant(
        "State Bank of India",
        "Cash Withdrawal", "Branch Withdrawal",
        ("branch cash withdrawal", "cash paid at counter",
         "withdrawal slip", "teller withdrawal"),
        100, 200000,
        aliases=("SBI", "STATE BANK OF INDIA"),
        payment_modes=("CASH", "CHEQUE"),
    ),

    # REFUNDS

    create_merchant(
        "PhonePe", "Refunds", "Failed Transaction Refund",
        ("failed payment refund", "failed upi credit",
         "unsuccessful payment returned", "refund credited"),
        10, 100000,
        direction="CREDIT",
        payment_modes=("UPI", "BANK_INTERNAL"),
    ),

    create_merchant(
        "ICICI Bank", "Refunds", "Payment Reversal",
        ("payment reversed", "transaction reversal",
         "reversal credit", "debit reversal"),
        10, 200000,
        aliases=("ICICI", "ICICI BANK"),
        direction="CREDIT",
        payment_modes=("BANK_INTERNAL", "UPI", "CARD"),
    ),

    # BANK CHARGES

    create_merchant(
        "HDFC Bank", "Bank Charges", "Late Fee",
        ("late payment fee", "overdue penalty",
         "late charge", "delayed payment charges"),
        50, 10000,
        aliases=("HDFC", "HDFC BANK"),
        payment_modes=("BANK_INTERNAL",),
    ),

    create_merchant(
        "ICICI Bank", "Bank Charges",
        "Minimum Balance Penalty",
        ("minimum balance penalty", "non maintenance charge",
         "balance shortfall fee", "minimum balance charges"),
        10, 5000,
        aliases=("ICICI", "ICICI BANK"),
        payment_modes=("BANK_INTERNAL",),
    ),
)

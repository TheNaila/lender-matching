from app.schemas import LenderCreate


def c(
    key: str,
    description: str,
    rule_json: dict,
    source: str,
    severity: str = "required",
    weight: float = 1,
) -> dict:
    return {
        "key": key,
        "description": description,
        "severity": severity,
        "weight": weight,
        "rule_json": rule_json,
        "source_reference": source,
        "enabled": True,
    }


NEGATIVE_FLAGS = [
    "has_judgments",
    "has_foreclosures",
    "has_repossessions",
    "has_tax_liens",
    "collections_or_chargeoffs_last_3_years",
]


def get_seed_lenders() -> list[LenderCreate]:
    return [LenderCreate(**payload) for payload in [_citizens(), _falcon(), _advantage(), _apex(), _ef_credit_box()]]


def _citizens() -> dict:
    source = "Citizens Bank Equipment Finance Program 2025"
    return {
        "name": "The Citizens Bank",
        "version": "2025",
        "contact": {
            "name": "Joey Walter",
            "email": "joey.walter@thecitizensbank.net",
            "phone": "501-451-5113",
        },
        "criteria": [
            c(
                "citizens_no_california",
                "Citizens will not finance applicants/dealers in California",
                {"type": "not_in_set", "field": "business.state", "values": ["CA"]},
                f"{source}, FAQ line 17",
            ),
            c(
                "citizens_us_citizen",
                "Customers must be US citizens",
                {"type": "guarantor_citizenship", "expected": "US"},
                f"{source}, FAQ line 13",
            ),
            c(
                "citizens_no_cannabis",
                "Cannabis related equipment/businesses are not desired",
                {
                    "type": "any_text_not_contains_any",
                    "fields": ["business.industry", "equipment.category", "equipment.equipment_type"],
                    "values": ["cannabis", "marijuana"],
                },
                f"{source}, FAQ line 16",
            ),
            c(
                "citizens_no_sale_leaseback",
                "Sale leaseback or cash out transactions are not offered",
                {"type": "boolean_equals", "field": "loan_request.sale_leaseback", "expected": False},
                f"{source}, Other Credit Guidelines",
            ),
            c(
                "citizens_no_refinance",
                "Refinance transactions are not considered",
                {"type": "boolean_equals", "field": "loan_request.refinance", "expected": False},
                f"{source}, FAQ line 10",
            ),
            c(
                "citizens_bankruptcy_5_years",
                "Previous bankruptcy must be over 5 years discharged",
                {
                    "type": "guarantor_event_age_min",
                    "field": "bankruptcies_discharged_years_ago",
                    "min_years": 5,
                    "no_event_passes": True,
                },
                f"{source}, Application Only Guidelines",
            ),
        ],
        "programs": [
            {
                "name": "Tier 1 General Program",
                "tier": "Tier 1",
                "max_amount": 75000,
                "max_term_months": 60,
                "rate_text": "Program term/rate per equipment grid",
                "criteria": [
                    c(
                        "citizens_tier1_fico_700",
                        "Tier 1 requires 700+ TransUnion credit score",
                        {
                            "type": "min_guarantor_value",
                            "field": "fico_score",
                            "min": 700,
                            "ownership_threshold": 10,
                        },
                        f"{source}, Application Only Guidelines",
                        weight=2,
                    ),
                    c(
                        "citizens_tier1_tib_2",
                        "Tier 1 requires 2 years time in business",
                        {"type": "min_value", "field": "business.years_in_business", "min": 2},
                        f"{source}, Application Only Guidelines",
                    ),
                    c(
                        "citizens_tier1_homeowner",
                        "Homeownership required",
                        {
                            "type": "guarantor_boolean",
                            "field": "is_homeowner",
                            "expected": True,
                            "ownership_threshold": 10,
                            "mode": "all",
                        },
                        f"{source}, Application Only Guidelines",
                    ),
                    c(
                        "citizens_tier1_points",
                        "10 points maximum with 1 split to Citizens",
                        {"type": "max_value", "field": "loan_request.broker_points", "max": 10},
                        f"{source}, Application Only Guidelines",
                        severity="preference",
                        weight=0.5,
                    ),
                    c(
                        "citizens_tier1_bank_statements",
                        "3 months bank statements required",
                        {
                            "type": "documentation_required",
                            "documents": ["3 months bank statements"],
                            "message": "Collect 3 months bank statements before submission",
                        },
                        f"{source}, Application Only Guidelines",
                        severity="documentation",
                        weight=0,
                    ),
                ],
            },
            {
                "name": "Tier 2 Startup / Non Homeowner",
                "tier": "Tier 2",
                "max_amount": 50000,
                "max_term_months": 60,
                "criteria": [
                    c(
                        "citizens_tier2_fico_700",
                        "Tier 2 requires 700+ TransUnion credit score",
                        {"type": "min_guarantor_value", "field": "fico_score", "min": 700},
                        f"{source}, Application Only Guidelines",
                        weight=2,
                    ),
                    c(
                        "citizens_tier2_trucking_cdl",
                        "If trucking, Class A CDL for 5 years is required",
                        {
                            "type": "conditional",
                            "when": {
                                "type": "any_text_contains_any",
                                "fields": ["business.industry", "equipment.category", "equipment.equipment_type"],
                                "values": ["trucking", "class 8", "cdl"],
                            },
                            "then": {
                                "type": "all",
                                "rules": [
                                    {
                                        "type": "guarantor_boolean",
                                        "field": "has_cdl",
                                        "expected": True,
                                        "mode": "all",
                                    },
                                    {
                                        "type": "min_guarantor_value",
                                        "field": "cdl_years",
                                        "min": 5,
                                    },
                                ],
                            },
                        },
                        f"{source}, Application Only Guidelines",
                        severity="required",
                        weight=1,
                    ),
                ],
            },
            {
                "name": "Tier 3 Full Financials",
                "tier": "Tier 3",
                "min_amount": 75000,
                "max_amount": 1000000,
                "max_term_months": 60,
                "criteria": [
                    c(
                        "citizens_tier3_full_financials",
                        "Transactions over Tier 1/Tier 2 considered with full financials",
                        {
                            "type": "documentation_required",
                            "documents": [
                                "2 years business tax returns or audited financials",
                                "2 years personal tax returns for each guarantor",
                                "Personal financial statement",
                                "Current business debt schedule",
                                "Articles of incorporation or corporate resolution",
                                "3 months bank statements",
                            ],
                        },
                        f"{source}, Full financials",
                        severity="documentation",
                        weight=0,
                    )
                ],
            },
        ],
    }


def _falcon() -> dict:
    source = "Falcon Equipment Finance Rates & Programs November 2025"
    trucking_terms = ["trucking", "truck", "logging", "class 8", "trailer", "reefer"]
    return {
        "name": "Falcon Equipment Finance",
        "version": "November 2025",
        "contact": {"name": "Emma Tickner", "email": "ETickner@FalconEquipmentFinance.com"},
        "criteria": [
            c(
                "falcon_min_tib_3",
                "3+ years in business required",
                {"type": "min_value", "field": "business.years_in_business", "min": 3},
                source,
            ),
            c(
                "falcon_min_fico_680",
                "Minimum FICO requirement 680+",
                {"type": "min_guarantor_value", "field": "fico_score", "min": 680},
                source,
                weight=2,
            ),
            c(
                "falcon_min_paynet_660",
                "Minimum PayNet requirement 660+",
                {"type": "min_value", "field": "business_credit.paynet_score", "min": 660},
                source,
                weight=2,
            ),
            c(
                "falcon_comparable_credit_70",
                "Comparable commercial installment credit at least 70% of request",
                {"type": "comparable_credit_percent", "percent": 70},
                source,
                weight=1.5,
            ),
            c(
                "falcon_bankruptcy_15_years",
                "Bankruptcies dismissed or discharged 15+ years ago",
                {
                    "type": "guarantor_event_age_min",
                    "field": "bankruptcies_discharged_years_ago",
                    "min_years": 15,
                    "no_event_passes": True,
                },
                source,
            ),
            c(
                "falcon_amount_limits_by_industry",
                "App-only amount limits vary by trucking/logging, commercial, and manufacturing",
                {
                    "type": "amount_limit_by_text",
                    "fields": ["business.industry", "equipment.category", "equipment.equipment_type"],
                    "default_max": 250000,
                    "groups": [
                        {"name": "trucking/logging", "terms": trucking_terms, "max": 150000},
                        {
                            "name": "manufacturing",
                            "terms": ["manufacturing", "machine tools", "woodworking"],
                            "max": 350000,
                        },
                    ],
                },
                source,
            ),
            c(
                "falcon_trucking_special_credit",
                "All trucking requires 5+ trucks, 5+ TIB, 700 FICO, and 680 PayNet",
                {
                    "type": "conditional",
                    "when": {
                        "type": "any_text_contains_any",
                        "fields": ["business.industry", "equipment.category", "equipment.equipment_type"],
                        "values": trucking_terms,
                    },
                    "then": {
                        "type": "all",
                        "rules": [
                            {"type": "min_value", "field": "business.fleet_size", "min": 5},
                            {"type": "min_value", "field": "business.years_in_business", "min": 5},
                            {"type": "min_guarantor_value", "field": "fico_score", "min": 700},
                            {"type": "min_value", "field": "business_credit.paynet_score", "min": 680},
                        ],
                    },
                },
                source,
                severity="required",
            ),
            c(
                "falcon_class8_age",
                "Class 8 trucks and trailers need to be 10 years and newer",
                {
                    "type": "conditional",
                    "when": {
                        "type": "any_text_contains_any",
                        "fields": ["equipment.equipment_type", "equipment.category"],
                        "values": ["class 8", "trailer", "truck", "reefer"],
                    },
                    "then": {"type": "equipment_age_max", "max_years": 10, "as_of_year": 2025},
                },
                source,
                severity="required",
            ),
        ],
        "programs": [
            {"name": "A Credit", "tier": "A", "min_amount": 15000, "rate_text": "7.75%-9.00%", "criteria": []},
            {"name": "B Credit", "tier": "B", "min_amount": 15000, "rate_text": "8.25%-9.75%", "criteria": []},
            {"name": "C Credit", "tier": "C", "min_amount": 15000, "rate_text": "9.00%-10.50%", "criteria": []},
        ],
    }


def _advantage() -> dict:
    source = "Advantage+ Financing Broker ICP $75K v2.4 6.11.25"
    return {
        "name": "Advantage+ Financing",
        "version": "2025 v2.4",
        "contact": {"email": "SalesSupport@advantageplusfinancing.com", "phone": "262-439-7600"},
        "criteria": [
            c(
                "advantage_non_trucking",
                "Profile is for non-trucking applications",
                {
                    "type": "any_text_not_contains_any",
                    "fields": ["business.industry", "equipment.category", "equipment.equipment_type"],
                    "values": ["trucking", "class 8", "long haul", "otr"],
                },
                source,
            ),
            c(
                "advantage_min_amount_10000",
                "$10,000 loan minimum",
                {"type": "min_value", "field": "loan_request.amount", "min": 10000},
                source,
            ),
            c(
                "advantage_amount_75000",
                "Maximum single application loan amount is $75,000",
                {"type": "max_value", "field": "loan_request.amount", "max": 75000},
                source,
            ),
            c(
                "advantage_min_fico_680",
                "Minimum FICO is 680",
                {"type": "min_guarantor_value", "field": "fico_score", "min": 680},
                source,
                weight=2,
            ),
            c(
                "advantage_startup_fico_700",
                "Start-ups require 700+ FICO",
                {
                    "type": "conditional",
                    "when": {"type": "max_value", "field": "business.years_in_business", "max": 1.99},
                    "then": {"type": "min_guarantor_value", "field": "fico_score", "min": 700},
                },
                source,
                weight=1.5,
            ),
            c(
                "advantage_no_negative_history",
                "No judgments, foreclosures, repossessions, tax liens, or recent collections/charge-offs",
                {"type": "guarantor_no_negative_flags", "fields": NEGATIVE_FLAGS},
                source,
                weight=1.5,
            ),
            c(
                "advantage_no_bankruptcy",
                "Bankruptcies are not financed",
                {
                    "type": "guarantor_event_age_min",
                    "field": "bankruptcies_discharged_years_ago",
                    "min_years": 100,
                    "no_event_passes": True,
                },
                source,
            ),
            c(
                "advantage_us_citizen",
                "US citizen only",
                {"type": "guarantor_citizenship", "expected": "US"},
                source,
            ),
            c(
                "advantage_prefer_trade_history",
                "Prefer 80% comparable credit and strong trade history",
                {"type": "comparable_credit_percent", "percent": 80},
                source,
                severity="preference",
            ),
        ],
        "programs": [
            {
                "name": "Broker ICP up to $75K",
                "tier": "A to B-",
                "min_amount": 10000,
                "max_amount": 75000,
                "max_term_months": 60,
                "rate_text": "Quoted by lender",
                "criteria": [
                    c(
                        "advantage_underwriting_call",
                        "Underwriting call is made on every application prior to final approval",
                        {"type": "documentation_required", "documents": ["Underwriting call"]},
                        source,
                        severity="documentation",
                        weight=0,
                    )
                ],
            }
        ],
    }


def _apex() -> dict:
    source = "Apex Equipment Finance Broker Guidelines effective August 21, 2025"
    exclusions = [
        "aircraft",
        "boat",
        "atm",
        "audio/visual",
        "cannabis",
        "casino",
        "gambling",
        "church",
        "non-profit",
        "copier",
        "electric vehicle",
        "fad medical",
        "furniture",
        "kiosk",
        "leasehold",
        "logging",
        "nail salon",
        "oil",
        "gas",
        "private party",
        "sale-leaseback",
        "signage",
        "tanning",
        "trucking",
    ]
    return {
        "name": "Apex Commercial Capital",
        "version": "August 21 2025",
        "contact": {"email": "credit@apexcommercial.com"},
        "criteria": [
            c(
                "apex_excluded_states",
                "Apex does not lend in CA, NV, ND, or VT",
                {"type": "not_in_set", "field": "business.state", "values": ["CA", "NV", "ND", "VT"]},
                source,
            ),
            c(
                "apex_excluded_industry_equipment",
                "Excluded industry/equipment list",
                {
                    "type": "any_text_not_contains_any",
                    "fields": ["business.industry", "equipment.category", "equipment.equipment_type"],
                    "values": exclusions,
                },
                source,
                weight=2,
            ),
            c(
                "apex_soft_costs_25",
                "25% maximum soft costs",
                {"type": "max_value", "field": "loan_request.soft_cost_percent", "max": 25},
                source,
            ),
            c(
                "apex_comparable_credit_over_50k",
                "Comparable borrowing required for requests $50K-$100K at 50%",
                {
                    "type": "conditional",
                    "when": {"type": "between_value", "field": "loan_request.amount", "min": 50000, "max": 100000},
                    "then": {"type": "comparable_credit_percent", "percent": 50},
                },
                source,
            ),
            c(
                "apex_comparable_credit_over_100k",
                "Comparable borrowing required over $100K at 75%",
                {
                    "type": "conditional",
                    "when": {"type": "min_value", "field": "loan_request.amount", "min": 100000.01},
                    "then": {"type": "comparable_credit_percent", "percent": 75},
                },
                source,
            ),
        ],
        "programs": [
            {
                "name": "A Rate Standard",
                "tier": "A",
                "min_amount": 10000,
                "max_amount": 500000,
                "max_term_months": 60,
                "rate_text": "7.25%-7.75%",
                "criteria": [
                    c("apex_a_tib_5", "A Rate requires 5 years TIB", {"type": "min_value", "field": "business.years_in_business", "min": 5}, source),
                    c("apex_a_paynet_660", "A Rate requires 660+ PayNet", {"type": "min_value", "field": "business_credit.paynet_score", "min": 660}, source),
                    c("apex_a_fico_700", "A Rate requires 700+ FICO", {"type": "min_guarantor_value", "field": "fico_score", "min": 700}, source, weight=2),
                    c("apex_a_revolver_50", "A Rate requires 50% revolving available", {"type": "min_value", "field": "business_credit.revolving_available_percent", "min": 50}, source, severity="preference"),
                ],
            },
            {
                "name": "B Rate Standard",
                "tier": "B",
                "min_amount": 10000,
                "max_amount": 250000,
                "max_term_months": 60,
                "rate_text": "8.25%-8.75%",
                "criteria": [
                    c("apex_b_tib_3", "B Rate requires 3 years TIB", {"type": "min_value", "field": "business.years_in_business", "min": 3}, source),
                    c("apex_b_paynet_650", "B Rate requires 650+ PayNet", {"type": "min_value", "field": "business_credit.paynet_score", "min": 650}, source),
                    c("apex_b_fico_670", "B Rate requires 670+ FICO", {"type": "min_guarantor_value", "field": "fico_score", "min": 670}, source, weight=2),
                ],
            },
            {
                "name": "C Rate Standard",
                "tier": "C",
                "min_amount": 10000,
                "max_amount": 100000,
                "max_term_months": 60,
                "rate_text": "11.00%-12.00%",
                "criteria": [
                    c("apex_c_tib_2", "C Rate requires 2 years TIB", {"type": "min_value", "field": "business.years_in_business", "min": 2}, source),
                    c("apex_c_paynet_640", "C Rate requires 640+ PayNet", {"type": "min_value", "field": "business_credit.paynet_score", "min": 640}, source),
                    c("apex_c_fico_640", "C Rate requires 640+ FICO", {"type": "min_guarantor_value", "field": "fico_score", "min": 640}, source, weight=2),
                    c("apex_c_bank_statements", "3 months bank statements required", {"type": "documentation_required", "documents": ["3 months bank statements"]}, source, severity="documentation", weight=0),
                ],
            },
            {
                "name": "A+ Essential Use",
                "tier": "A+",
                "min_amount": 10000,
                "max_amount": 500000,
                "max_term_months": 60,
                "rate_text": "6.50%-6.75%",
                "criteria": [
                    c("apex_aplus_tib_5", "A+ requires 5 years TIB", {"type": "min_value", "field": "business.years_in_business", "min": 5}, source),
                    c("apex_aplus_paynet_670", "A+ requires 670+ PayNet", {"type": "min_value", "field": "business_credit.paynet_score", "min": 670}, source),
                    c("apex_aplus_fico_720", "A+ requires 720+ FICO", {"type": "min_guarantor_value", "field": "fico_score", "min": 720}, source, weight=2),
                    c("apex_aplus_age_5", "A+ collateral max age is 5 years", {"type": "equipment_age_max", "max_years": 5, "as_of_year": 2025}, source),
                    c("apex_aplus_no_private_party", "A+ has no private party sales", {"type": "boolean_equals", "field": "loan_request.private_party_sale", "expected": False}, source),
                    c("apex_aplus_essential_use", "A+ is for essential-use equipment", {"type": "boolean_equals", "field": "equipment.essential_use", "expected": True}, source),
                ],
            },
            {
                "name": "Medical PG",
                "tier": "Medical",
                "min_amount": 10000,
                "max_amount": 500000,
                "max_term_months": 60,
                "rate_text": "7.00%-7.25%",
                "criteria": [
                    c("apex_medical_license", "Practice must be owned by eligible licensed provider", {"type": "in_set", "field": "equipment.medical_license_type", "values": ["MD", "DO", "DMD", "DDS", "OD", "DPM", "DVM", "VMD"]}, source),
                    c("apex_medical_fico_700", "Medical A Rate requires 700+ FICO", {"type": "min_guarantor_value", "field": "fico_score", "min": 700}, source, weight=2),
                    c("apex_medical_essential_use", "Medical equipment must be essential-use equipment", {"type": "boolean_equals", "field": "equipment.essential_use", "expected": True}, source),
                ],
            },
        ],
    }


def _ef_credit_box() -> dict:
    source = "EF Credit Box 4.14.2025"
    restrictions = [
        "gaming",
        "gambling",
        "hazmat",
        "oil",
        "gas",
        "money services",
        "adult",
        "foreign",
        "weapons",
        "firearms",
        "beauty",
        "tanning",
        "tattoo",
        "piercing",
        "aesthetic",
        "real estate",
        "otr",
        "restaurant",
        "car wash",
    ]
    return {
        "name": "EF Credit Box Lender",
        "version": "4.14.2025",
        "contact": {},
        "criteria": [
            c(
                "ef_no_bk_7",
                "No bankruptcy in last 7 years",
                {
                    "type": "guarantor_event_age_min",
                    "field": "bankruptcies_discharged_years_ago",
                    "min_years": 7,
                    "no_event_passes": True,
                },
                source,
            ),
            c(
                "ef_restricted_industries",
                "Restricted industries/equipment are excluded",
                {
                    "type": "any_text_not_contains_any",
                    "fields": ["business.industry", "equipment.category", "equipment.equipment_type"],
                    "values": restrictions,
                },
                source,
                weight=2,
            ),
            c(
                "ef_comp_debt",
                "Comparable debt guideline",
                {"type": "comparable_credit_percent", "percent": 100},
                source,
                severity="preference",
            ),
        ],
        "programs": [
            {
                "name": "Tier 1 With PayNet",
                "tier": "Tier 1",
                "criteria": [
                    c("ef_t1_fico_725", "Tier 1 requires 725 FICO", {"type": "min_guarantor_value", "field": "fico_score", "min": 725}, source, weight=2),
                    c("ef_t1_tib_3", "Tier 1 requires 3 years TIB", {"type": "min_value", "field": "business.years_in_business", "min": 3}, source),
                    c("ef_t1_paynet_685", "Tier 1 requires 685 PayNet", {"type": "min_value", "field": "business_credit.paynet_score", "min": 685}, source, weight=2),
                ],
            },
            {
                "name": "Tier 2 With PayNet",
                "tier": "Tier 2",
                "criteria": [
                    c("ef_t2_fico_710", "Tier 2 requires 710 FICO", {"type": "min_guarantor_value", "field": "fico_score", "min": 710}, source, weight=2),
                    c("ef_t2_tib_3", "Tier 2 requires 3 years TIB", {"type": "min_value", "field": "business.years_in_business", "min": 3}, source),
                    c("ef_t2_paynet_675", "Tier 2 requires 675 PayNet", {"type": "min_value", "field": "business_credit.paynet_score", "min": 675}, source, weight=2),
                ],
            },
            {
                "name": "Tier 3 With PayNet",
                "tier": "Tier 3",
                "criteria": [
                    c("ef_t3_fico_700", "Tier 3 requires 700 FICO", {"type": "min_guarantor_value", "field": "fico_score", "min": 700}, source, weight=2),
                    c("ef_t3_tib_2", "Tier 3 requires 2 years TIB", {"type": "min_value", "field": "business.years_in_business", "min": 2}, source),
                    c("ef_t3_paynet_665", "Tier 3 requires 665 PayNet", {"type": "min_value", "field": "business_credit.paynet_score", "min": 665}, source, weight=2),
                ],
            },
        ],
    }

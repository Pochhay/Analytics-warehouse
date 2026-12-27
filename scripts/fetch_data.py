"""
Deterministic synthetic data generator for AngkorMart Commerce.

Generates 9 normalized raw CSV tables modeling a multi-branch Cambodian retail
& e-commerce business (Phnom Penh, Siem Reap, Sihanoukville) from 2024-01-01
to 2025-12-31, with USD/KHR dual-currency FX normalization traps, KHQR/Cash COD
payment rails, Cambodian holiday seasonality, and realistic data-quality issues.

IMPORTANT: This dataset is 100% synthetic (seed=20260413) for portfolio and
analytics engineering demonstration purposes.
"""

from __future__ import annotations

import csv
import hashlib
import json
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

SEED = 20260413
START_DATE = date(2024, 1, 1)
END_DATE = date(2025, 12, 31)
RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"

# Major Cambodian public holidays excluded from weekday NBC FX feed
# (forces Last-Observation-Carried-Forward interpolation in dbt).
CAMBODIA_HOLIDAYS = {
    date(2024, 1, 1),   # International New Year
    date(2024, 1, 7),   # Victory over Genocide Day
    date(2024, 3, 8),   # International Women's Day
    date(2024, 4, 13),  # Khmer New Year
    date(2024, 4, 14),
    date(2024, 4, 15),
    date(2024, 4, 16),
    date(2024, 5, 1),   # Labour Day
    date(2024, 5, 14),  # King's Birthday
    date(2024, 5, 22),  # Visak Bochea
    date(2024, 5, 26),  # Royal Ploughing
    date(2024, 6, 18),  # Queen Mother's Birthday
    date(2024, 9, 24),  # Constitution Day
    date(2024, 10, 1),  # Pchum Ben
    date(2024, 10, 2),
    date(2024, 10, 3),
    date(2024, 10, 15), # Commemoration Day
    date(2024, 10, 29), # Coronation Day
    date(2024, 11, 9),  # Independence Day
    date(2024, 11, 14), # Water Festival
    date(2024, 11, 15),
    date(2024, 11, 16),
    date(2025, 1, 1),
    date(2025, 1, 7),
    date(2025, 3, 8),
    date(2025, 4, 14),  # Khmer New Year
    date(2025, 4, 15),
    date(2025, 4, 16),
    date(2025, 5, 1),
    date(2025, 5, 11),  # Visak Bochea
    date(2025, 5, 14),
    date(2025, 5, 15),  # Royal Ploughing
    date(2025, 6, 18),
    date(2025, 9, 21),  # Pchum Ben
    date(2025, 9, 22),
    date(2025, 9, 23),
    date(2025, 9, 24),
    date(2025, 10, 15),
    date(2025, 10, 29),
    date(2025, 11, 4),  # Water Festival
    date(2025, 11, 5),
    date(2025, 11, 6),
    date(2025, 11, 9),
}


def is_khmer_new_year_window(d: date) -> bool:
    return (date(2024, 4, 6) <= d <= date(2024, 4, 16)) or (date(2025, 4, 6) <= d <= date(2025, 4, 16))


def is_pchum_ben_window(d: date) -> bool:
    return (date(2024, 9, 24) <= d <= date(2024, 10, 3)) or (date(2025, 9, 14) <= d <= date(2025, 9, 23))


def is_water_festival_window(d: date) -> bool:
    return (date(2024, 11, 10) <= d <= date(2024, 11, 16)) or (date(2025, 10, 31) <= d <= date(2025, 11, 6))


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def generate_fx_rates(rng: np.random.Generator) -> tuple[pd.DataFrame, dict[date, float]]:
    """Generate weekday-only NBC reference rates (excluding Cambodian holidays)."""
    rows = []
    full_map: dict[date, float] = {}
    rate = 4088.0
    # Start on 2023-12-29 (last business day of 2023) so 2024-01-01 can LOCF cleanly too.
    d = date(2023, 12, 29)
    last_published = rate
    while d <= END_DATE:
        # Smooth realistic drift bounded in [4010, 4135] KHR/USD
        drift = 0.04 * (4065.0 - rate) + rng.normal(0, 3.2)
        rate = float(np.clip(rate + drift, 4010.0, 4135.0))
        # Publish only Mon-Fri excluding Cambodian public holidays
        if d.weekday() < 5 and d not in CAMBODIA_HOLIDAYS:
            published = round(rate, 2)
            last_published = published
            rows.append(
                {
                    "rate_date": d.isoformat(),
                    "base_currency": "USD",
                    "quote_currency": "KHR",
                    "nbc_mid_rate_khr": published,
                    "source": "NBC_SYNTHETIC_REF",
                }
            )
        if d >= START_DATE:
            full_map[d] = last_published
        d += timedelta(days=1)

    return pd.DataFrame(rows), full_map


def generate_categories() -> pd.DataFrame:
    """Messy/Khmer-romanized category variants mapped to 8 clean English categories."""
    mappings = [
        ("electronics_kh", "Electronics & Accessories", "Tech & Home"),
        ("elektronics", "Electronics & Accessories", "Tech & Home"),
        ("elec_acc", "Electronics & Accessories", "Tech & Home"),
        ("groceries_fmcg", "Groceries & Beverages", "Everyday Essentials"),
        ("trey_srey_grocery", "Groceries & Beverages", "Everyday Essentials"),
        ("food_bev_kh", "Groceries & Beverages", "Everyday Essentials"),
        ("krueang_sam_ang", "Health & Beauty", "Personal Care"),
        ("health_beauty", "Health & Beauty", "Personal Care"),
        ("skincare_kh", "Health & Beauty", "Personal Care"),
        ("fashion_apparel", "Fashion & Apparel", "Lifestyle"),
        ("sram_samleang", "Fashion & Apparel", "Lifestyle"),
        ("apparel_kh", "Fashion & Apparel", "Lifestyle"),
        ("home_living", "Home & Living", "Tech & Home"),
        ("pteas_home", "Home & Living", "Tech & Home"),
        ("baby_mom", "Mother & Baby", "Everyday Essentials"),
        ("koun_kmeng", "Mother & Baby", "Everyday Essentials"),
        ("sports_outdoor", "Sports & Outdoor", "Lifestyle"),
        ("keila_sport", "Sports & Outdoor", "Lifestyle"),
        ("stationery_books", "Office & Stationery", "Lifestyle"),
        ("seavphov_office", "Office & Stationery", "Lifestyle"),
    ]
    return pd.DataFrame(
        mappings, columns=["category_raw", "category_en", "department_en"]
    )


def generate_products(rng: np.random.Generator) -> pd.DataFrame:
    cat_specs = [
        (
            "Electronics & Accessories",
            ["electronics_kh", "Elektronics ", "elec_acc"],
            [
                "USB-C Fast Charger", "Wireless Earbuds", "Power Bank 20000mAh",
                "Bluetooth Speaker", "Phone Tripod Stand", "LED Desk Lamp",
                "Smart Watch Band", "HDMI 2.1 Cable", "Laptop Sleeve 14in",
                "Mechanical Keyboard", "Wireless Mouse", "Portable SSD 1TB",
            ],
            40,
            18.0, 95.0, 0.28, 0.38, 120, 1400,
        ),
        (
            "Groceries & Beverages",
            ["groceries_fmcg", "food_bev_kh", "trey_srey_grocery"],
            [
                "Kampot Peppercorns 250g", "Jasmine Rice 5kg", "Palm Sugar Jar",
                "Roasted Cashews 400g", "Cambodian Arabica Beans", "Green Tea Box",
                "Coconut Cooking Oil", "Fish Sauce Reserve", "Dried Mango Pack",
                "Honey Wildflower 500ml", "Instant Noodles Case", "Oat Milk 1L",
            ],
            45,
            3.5, 22.0, 0.16, 0.26, 250, 5000,
        ),
        (
            "Health & Beauty",
            ["krueang_sam_ang", "health_beauty", "skincare_kh"],
            [
                "SPF50 Sunscreen Gel", "Vitamin C Serum", "Hydrating Sheet Mask",
                "Gentle Foaming Cleanser", "Aloe Soothing Mist", "Herbal Shampoo 500ml",
                "Lip Balm SPF15", "Body Lotion Shea", "Essential Lemongrass Oil",
                "Daily Multivitamin", "Micellar Water 400ml", "Charcoal Clay Mask",
            ],
            40,
            6.0, 38.0, 0.42, 0.56, 80, 750,
        ),
        (
            "Fashion & Apparel",
            ["fashion_apparel", "sram_samleang", "apparel_kh"],
            [
                "Krama Cotton Scarf", "Linen Button Shirt", "Quick-Dry Polo",
                "Canvas Tote Bag", "Leather Cardholder", "Relaxed Chino Pants",
                "Lightweight Rain Jacket", "UV Sun Hat", "Minimalist Sneakers",
                "Silk Hair Scrunchie Set", "Crossbody Messenger Bag", "Cotton Crew Socks",
            ],
            45,
            9.0, 48.0, 0.38, 0.52, 100, 950,
        ),
        (
            "Home & Living",
            ["home_living", "pteas_home"],
            [
                "Ceramic Tea Set", "Bamboo Cutting Board", "Air Purifier Filter",
                "Insulated Tumbler 750ml", "Cotton Bed Sheet Set", "Aroma Diffuser",
                "Stainless Food Container", "Foldable Storage Box", "Floor Cushion",
                "Rechargeable Mini Fan", "Kettle Electric 1.7L", "Bath Towel Plush",
            ],
            40,
            10.0, 68.0, 0.30, 0.44, 300, 3200,
        ),
        (
            "Mother & Baby",
            ["baby_mom", "koun_kmeng"],
            [
                "Organic Baby Wipes", "Soft Cotton Onesie", "Baby Bottle Sterilizer",
                "Silicone Feeding Set", "Gentle Baby Wash", "Diaper Bag Backpack",
                "Baby Blanket Muslin", "Teething Ring BPA-Free", "Toddler Sippy Cup",
                "Nursing Pillow Cover", "Baby Thermometer Digital", "Infant Socks Pack",
            ],
            38,
            7.0, 52.0, 0.25, 0.36, 150, 1800,
        ),
        (
            "Sports & Outdoor",
            ["sports_outdoor", "keila_sport"],
            [
                "Yoga Mat 6mm", "Resistance Band Set", "Cycling Helmet",
                "Running Waist Belt", "Sports Water Bottle", "Badminton Racket Pair",
                "Dry Bag 15L", "Camping Headlamp", "Foam Roller 45cm",
                "Microfiber Gym Towel", "Jump Rope Steel", "Hiking Daypack 20L",
            ],
            36,
            8.0, 64.0, 0.32, 0.45, 180, 2200,
        ),
        (
            "Office & Stationery",
            ["stationery_books", "seavphov_office"],
            [
                "Hardcover Grid Notebook", "Gel Pen Pack 12ct", "Desk Organizer Bamboo",
                "Ergonomic Wrist Rest", "Whiteboard Marker Set", "Document Folder A4",
                "Sticky Notes Pastel", "Khmer-EN Planner 2025", "Laptop Riser Stand",
                "Calculator Scientific", "Paper Shredder Mini", "Cable Management Kit",
            ],
            36,
            4.0, 34.0, 0.35, 0.48, 90, 1600,
        ),
    ]

    variants = ["Classic", "Pro", "Lite", "Plus", "Eco", "Compact", "Travel", "Deluxe"]
    rows = []
    idx = 1
    for clean_cat, raw_variants, bases, count, lo_p, hi_p, lo_m, hi_m, lo_w, hi_w in cat_specs:
        for i in range(count):
            base = bases[i % len(bases)]
            var = variants[(i // len(bases)) % len(variants)]
            price = round(float(rng.uniform(lo_p, hi_p)), 2)
            margin = float(rng.uniform(lo_m, hi_m))
            cost = round(price * (1.0 - margin), 2)
            raw_cat = raw_variants[int(rng.integers(0, len(raw_variants)))]
            # ~5% messy casing / trailing spaces
            if rng.random() < 0.05:
                raw_cat = f"  {raw_cat.upper()} "
            rows.append(
                {
                    "product_id": f"PRD-{idx:04d}",
                    "sku_code": f"AM-{clean_cat[:3].upper()}-{idx:04d}",
                    "category_raw": raw_cat,
                    "product_name_en": f"{base} ({var})",
                    "unit_cost_usd": cost,
                    "weight_g": int(rng.integers(lo_w, hi_w + 1)),
                    "list_price_usd": price,
                }
            )
            idx += 1
    return pd.DataFrame(rows)


def generate_sellers(rng: np.random.Generator) -> pd.DataFrame:
    branches = [
        ("PP-BKK1", "Phnom Penh", "Phnom Penh", 0.24),
        ("PP-ToulKork", "Phnom Penh", "Phnom Penh", 0.18),
        ("PP-SenSok", "Phnom Penh", "Phnom Penh", 0.16),
        ("SR-PubStreet", "Siem Reap", "Siem Reap", 0.13),
        ("SR-WatBo", "Siem Reap", "Siem Reap", 0.11),
        ("SHV-Otres", "Sihanoukville", "Preah Sihanouk", 0.10),
        ("SHV-Downtown", "Sihanoukville", "Preah Sihanouk", 0.08),
    ]
    rows = []
    idx = 1
    # 7 Branch Fulfillment internal units (1 per branch, fast & reliable)
    for b_id, b_city, prov, _ in branches:
        rows.append(
            {
                "seller_id": f"SEL-{idx:03d}",
                "seller_name": f"AngkorMart {b_id} Hub",
                "branch_id": b_id,
                "branch_city": b_city,
                "seller_province": prov,
                "seller_type": "Branch Fulfillment",
                "sla_target_days": 2 if b_city == "Phnom Penh" else 3,
                "_weight": 3.5,
                "_is_bottleneck": False,
            }
        )
        idx += 1

    # 58 3P Partner Merchants distributed across branches
    partner_counts = [14, 11, 9, 8, 6, 5, 5]
    bottleneck_names = [
        ("SHV Coastal Tech Express", "SHV-Downtown"),
        ("PortBay Logistics Mart", "SHV-Otres"),
        ("PreahSihanouk Home Depot", "SHV-Downtown"),
        ("GulfTrade Electronics 3P", "SHV-Otres"),
        ("CrossProv Cargo Supply", "PP-SenSok"),
        ("TonleSap Heavy Goods", "SR-PubStreet"),
        ("Kampuchea Bulk Outlet", "PP-ToulKork"),
        ("Angkor Wholesale Hub 3P", "SR-WatBo"),
    ]
    bn_by_branch: dict[str, list[str]] = {}
    for name, b_id in bottleneck_names:
        bn_by_branch.setdefault(b_id, []).append(name)

    merchant_prefixes = [
        "Mekong", "Bayon", "Apsara", "Chaktomuk", "Kulen", "Cardamom", "Emerald",
        "Royal", "Phnom", "Lotus", "Banteay", "Golden", "Soriya", "Neak",
    ]
    merchant_suffixes = [
        "Trading", "Direct", "Essentials", "Tech", "Lifestyle", "Market", "Goods", "Studio",
    ]

    for (b_id, b_city, prov, _), p_cnt in zip(branches, partner_counts):
        assigned_bn = bn_by_branch.get(b_id, [])
        for j in range(p_cnt):
            if j < len(assigned_bn):
                name = assigned_bn[j]
                is_bn = True
                # Bottlenecks still handle meaningful volume so they show up strongly in SLA analysis
                w = float(rng.uniform(1.1, 1.8))
            else:
                pref = merchant_prefixes[(idx * 3 + j) % len(merchant_prefixes)]
                suff = merchant_suffixes[(idx + j * 2) % len(merchant_suffixes)]
                name = f"{pref} {suff} ({b_id})"
                is_bn = False
                w = float(rng.uniform(0.45, 1.25))
            rows.append(
                {
                    "seller_id": f"SEL-{idx:03d}",
                    "seller_name": name,
                    "branch_id": b_id,
                    "branch_city": b_city,
                    "seller_province": prov,
                    "seller_type": "3P Partner Merchant",
                    "sla_target_days": 3 if b_city == "Phnom Penh" else 4,
                    "_weight": w,
                    "_is_bottleneck": is_bn,
                }
            )
            idx += 1

    return pd.DataFrame(rows)


def messy_phone(base_digits: str, rng: np.random.Generator) -> str:
    """base_digits is 9 digits e.g. '123456789' (no leading 0 or +855)."""
    fmt = int(rng.integers(0, 4))
    p1, p2, p3 = base_digits[:2], base_digits[2:5], base_digits[5:]
    if fmt == 0:
        return f"+855 {p1} {p2} {p3}"
    if fmt == 1:
        return f"0{p1}-{p2}-{p3}"
    if fmt == 2:
        return f"855{base_digits}"
    return f"0{base_digits}"


def messy_city(city: str, rng: np.random.Generator) -> str:
    r = rng.random()
    if r < 0.08:
        return city.lower()
    if r < 0.14:
        return f" {city} "
    if r < 0.18:
        return city.upper()
    return city


def generate_customers(
    rng: np.random.Generator, n_unique: int = 24000
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Generate unique customers and expanded customer_account_id mapping (~14% secondary/guest accounts).
    Returns (raw_customers_df, unique_customer_meta_df).
    """
    # Regional provinces mapped to nearest hub branch city
    city_choices = [
        ("Phnom Penh", "Phnom Penh", 0.48),
        ("Kandal", "Kandal", 0.06),
        ("Kampong Speu", "Kampong Speu", 0.04),
        ("Siem Reap", "Siem Reap", 0.20),
        ("Battambang", "Battambang", 0.04),
        ("Sihanoukville", "Preah Sihanouk", 0.13),
        ("Kampot", "Kampot", 0.05),
    ]
    c_names = [c[0] for c in city_choices]
    c_provs = [c[1] for c in city_choices]
    c_probs = np.array([c[2] for c in city_choices])

    # Home branch affinity
    home_branch_by_city = {
        "Phnom Penh": "Phnom Penh",
        "Kandal": "Phnom Penh",
        "Kampong Speu": "Phnom Penh",
        "Siem Reap": "Siem Reap",
        "Battambang": "Siem Reap",
        "Sihanoukville": "Sihanoukville",
        "Kampot": "Sihanoukville",
    }

    prefixes = ["12", "15", "16", "17", "69", "70", "77", "78", "88", "89", "92", "93", "96", "97"]
    tier_choices = ["Standard", "Silver", "Gold", "Platinum"]
    tier_probs = [0.62, 0.22, 0.11, 0.05]

    city_idx = rng.choice(len(city_choices), size=n_unique, p=c_probs)
    tiers = rng.choice(tier_choices, size=n_unique, p=tier_probs)

    # Acquisition date spread across late 2023 - late 2025, weighted earlier so cohorts have history
    days_span = (END_DATE - START_DATE).days + 1
    signup_offsets = np.floor((rng.beta(1.05, 1.35, size=n_unique)) * days_span).astype(int)

    # Activity propensity (heavy-tailed so top 20% generate ~55-60% of revenue!)
    tier_mult = {"Standard": 0.65, "Silver": 1.35, "Gold": 2.45, "Platinum": 4.10}
    propensity = np.array(
        [tier_mult[t] * float(rng.lognormal(0.0, 0.62)) for t in tiers]
    )

    unique_rows = []
    raw_rows = []
    acct_id = 1
    for i in range(n_unique):
        uid = f"CUST-{i + 1:06d}"
        city = c_names[city_idx[i]]
        prov = c_provs[city_idx[i]]
        tier = str(tiers[i])
        pref = prefixes[int(rng.integers(0, len(prefixes)))]
        phone_base = pref + f"{int(rng.integers(1000000, 9999999))}"
        signup_dt = START_DATE + timedelta(days=int(signup_offsets[i]))

        # Primary account
        primary_acct = f"ACCT-{acct_id:06d}"
        acct_id += 1
        raw_rows.append(
            {
                "customer_account_id": primary_acct,
                "customer_unique_id": uid,
                "phone_raw": messy_phone(phone_base, rng),
                "customer_city": messy_city(city, rng),
                "customer_province": prov,
                "loyalty_tier": tier,
                "signup_date": signup_dt.isoformat(),
            }
        )

        # ~14.5% of customers also have a secondary / guest checkout account
        # (higher among repeat-tier customers to create a realistic identity trap!)
        sec_prob = 0.08 if tier == "Standard" else (0.18 if tier == "Silver" else 0.28)
        accts = [primary_acct]
        if rng.random() < sec_prob:
            sec_acct = f"ACCT-{acct_id:06d}"
            acct_id += 1
            accts.append(sec_acct)
            sec_signup = min(END_DATE, signup_dt + timedelta(days=int(rng.integers(5, 180))))
            raw_rows.append(
                {
                    "customer_account_id": sec_acct,
                    "customer_unique_id": uid,
                    "phone_raw": messy_phone(phone_base, rng),
                    "customer_city": messy_city(city, rng),
                    "customer_province": prov,
                    "loyalty_tier": tier,
                    "signup_date": sec_signup.isoformat(),
                }
            )

        unique_rows.append(
            {
                "customer_unique_id": uid,
                "primary_account_id": primary_acct,
                "secondary_account_id": accts[1] if len(accts) > 1 else None,
                "home_branch_city": home_branch_by_city[city],
                "customer_city": city,
                "customer_province": prov,
                "loyalty_tier": tier,
                "signup_date": signup_dt,
                "propensity": propensity[i],
                # KHQR preference higher in Phnom Penh & higher loyalty tiers
                "khqr_affinity": float(
                    np.clip(
                        0.32
                        + (0.14 if home_branch_by_city[city] == "Phnom Penh" else 0.0)
                        + (0.16 if tier in ("Gold", "Platinum") else 0.0)
                        + rng.normal(0, 0.12),
                        0.08,
                        0.88,
                    )
                ),
            }
        )

    return pd.DataFrame(raw_rows), pd.DataFrame(unique_rows)


def pick_order_date(
    rng: np.random.Generator,
    date_list: list[date],
    day_probs: np.ndarray,
    min_date: date,
) -> date:
    """Sample an order date >= min_date respecting daily seasonality weights."""
    min_idx = (min_date - START_DATE).days
    if min_idx <= 0:
        return date_list[int(rng.choice(len(date_list), p=day_probs))]
    if min_idx >= len(date_list) - 1:
        return date_list[-1]
    sub_probs = day_probs[min_idx:]
    sub_sum = sub_probs.sum()
    if sub_sum <= 0:
        return date_list[min_idx]
    offset = int(rng.choice(len(sub_probs), p=sub_probs / sub_sum))
    return date_list[min_idx + offset]


def build_seasonality_weights() -> tuple[list[date], np.ndarray]:
    date_list = []
    weights = []
    d = START_DATE
    while d <= END_DATE:
        w = 1.0
        # ~14% organic YoY growth 2024 -> 2025
        if d.year == 2025:
            w *= 1.14
        # Mild weekend shopping bump
        if d.weekday() >= 5:
            w *= 1.12
        # Cambodian holiday seasonality spikes
        if is_khmer_new_year_window(d):
            w *= 1.52
        elif is_pchum_ben_window(d):
            w *= 1.38
        elif is_water_festival_window(d):
            w *= 1.24
        # Payday lift (25th - 28th of month)
        if 25 <= d.day <= 28:
            w *= 1.10
        date_list.append(d)
        weights.append(w)
        d += timedelta(days=1)
    arr = np.array(weights, dtype=float)
    return date_list, arr / arr.sum()


def review_comment(score: int, sla_bucket: str, rng: np.random.Generator) -> str | None:
    if rng.random() < 0.35:
        return None
    if score == 5:
        pool = [
            "Fast delivery and genuine product!",
            "Paid via KHQR easily, arrived on time.",
            "Great quality from AngkorMart branch.",
            "Packaging was neat, will order again.",
            "Super smooth Click & Collect pickup.",
        ]
    elif score == 4:
        pool = [
            "Good product, slightly warm packaging.",
            "Everything matched the description.",
            "Quick service, minor wait at checkout.",
            "Happy overall with the order.",
        ]
    elif score == 3:
        if "Late" in sla_bucket:
            pool = [
                "Item is fine but delivery arrived late.",
                "Expected faster shipping to my province.",
            ]
        else:
            pool = ["Average quality for the price.", "Okay experience overall."]
    elif score == 2:
        pool = [
            "Delayed shipment and weak tracking updates.",
            "Took way too long to arrive.",
            "Package arrived late and box was dented.",
        ]
    else:
        if sla_bucket in ("4-6 Days Late", "7+ Days Late"):
            pool = [
                "Extremely late delivery, very disappointed.",
                "Waited over a week past estimated date.",
                "Late delivery ruined our holiday gift plan.",
                "No apology or update on the huge delay.",
            ]
        else:
            pool = [
                "Item did not meet expectations.",
                "Poor customer support experience.",
            ]
    return pool[int(rng.integers(0, len(pool)))]


def generate_transactions(
    rng: np.random.Generator,
    fx_map: dict[date, float],
    products_df: pd.DataFrame,
    sellers_df: pd.DataFrame,
    cust_meta_df: pd.DataFrame,
    target_orders: int = 65000,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    date_list, day_probs = build_seasonality_weights()

    # Pre-index sellers by branch city with weights
    sellers_by_city: dict[str, dict[str, Any]] = {}
    for city in ["Phnom Penh", "Siem Reap", "Sihanoukville"]:
        sub = sellers_df[sellers_df["branch_city"] == city].reset_index(drop=True)
        w = sub["_weight"].to_numpy(dtype=float)
        sellers_by_city[city] = {
            "df": sub,
            "probs": w / w.sum(),
        }

    # Pre-index product arrays for fast sampling
    prod_ids = products_df["product_id"].to_numpy()
    prod_prices = products_df["list_price_usd"].to_numpy()
    prod_weights_g = products_df["weight_g"].to_numpy()
    # Mild skew toward higher-velocity groceries/electronics/beauty
    prod_probs = np.where(prod_prices < 45, 1.35, 0.90)
    prod_probs = prod_probs / prod_probs.sum()

    # Allocate customer orders to hit ~target_orders while driving realistic repeat & Pareto
    prop = cust_meta_df["propensity"].to_numpy(dtype=float)
    khqr_aff = cust_meta_df["khqr_affinity"].to_numpy(dtype=float)
    # KHQR-inclined buyers get higher repeat propensity (~1.7-1.9x vs Cash COD buyers)
    effective_prop = prop * (0.72 + 1.15 * khqr_aff)

    # First guarantee every customer gets at least 1 order, distribute remaining via multinomial
    # Scale remaining ~41,000 orders across customers by effective_prop
    n_cust = len(cust_meta_df)
    extra_target = max(1000, target_orders - n_cust)
    # Multinomial extra orders + ensure ~38-45% repeat customers naturally
    extra_probs = np.power(effective_prop, 1.18)
    extra_probs = extra_probs / extra_probs.sum()
    extra_counts = rng.multinomial(extra_target, extra_probs)
    order_counts = 1 + extra_counts

    # Cap extreme single-customer outliers slightly for realism
    order_counts = np.clip(order_counts, 1, 24)

    order_rows = []
    item_rows = []
    payment_rows = []
    review_rows = []

    order_seq = 1
    review_seq = 1

    # Convert meta columns to arrays for speed
    uids = cust_meta_df["customer_unique_id"].to_numpy()
    p_accts = cust_meta_df["primary_account_id"].to_numpy()
    s_accts = cust_meta_df["secondary_account_id"].to_numpy()
    home_cities = cust_meta_df["home_branch_city"].to_numpy()
    tiers = cust_meta_df["loyalty_tier"].to_numpy()
    signups = cust_meta_df["signup_date"].to_numpy()

    # Generate customer-by-customer chronological timelines so SLA delays suppress future repeats
    for ci in range(n_cust):
        n_ord = int(order_counts[ci])
        uid = uids[ci]
        p_acct = p_accts[ci]
        s_acct = s_accts[ci]
        b_city = home_cities[ci]
        tier = tiers[ci]
        signup_dt = signups[ci]
        k_aff = float(khqr_aff[ci])

        # Build chronological order dates starting near signup for Cohort retention realism
        # First order happens 0..14 days after signup (clipped to END_DATE)
        first_offset = int(rng.integers(0, 15))
        first_dt = min(END_DATE, signup_dt + timedelta(days=first_offset))
        dates = [first_dt]
        cur_dt = first_dt
        for _ in range(n_ord - 1):
            # Realistic inter-order gap: ~28-45% within Month 1 (15..42d), others spread 43..240d
            if rng.random() < 0.42:
                gap = int(rng.integers(8, 42))
            elif rng.random() < 0.72:
                gap = int(rng.integers(43, 120))
            else:
                gap = int(rng.integers(121, 240))
            nxt = cur_dt + timedelta(days=gap)
            # If beyond END_DATE, pull into a valid holiday-weighted date >= first_dt
            if nxt > END_DATE:
                nxt = pick_order_date(rng, date_list, day_probs, first_dt)
            dates.append(nxt)
            cur_dt = nxt
        dates.sort()

        s_info = sellers_by_city[b_city]
        s_df = s_info["df"]
        s_probs = s_info["probs"]

        bad_sla_churned = False
        for oi, od in enumerate(dates):
            if bad_sla_churned:
                # 75% chance customer stops ordering after bad SLA churn flag triggers
                if rng.random() < 0.78:
                    continue

            order_id = f"ORD-{order_seq:07d}"
            order_seq += 1

            # Choose account ID (secondary guest account occasionally on repeat orders)
            has_sec = isinstance(s_acct, str) and len(s_acct) > 0
            acct_used = s_acct if (has_sec and oi > 0 and rng.random() < 0.48) else p_acct

            # Payment method selection (KHQR growing strongly from 2024 to 2025)
            yr_boost = 0.13 if od.year == 2025 else 0.0
            p_khqr = float(np.clip(k_aff + yr_boost, 0.12, 0.72))
            p_card = 0.14 if tier in ("Gold", "Platinum") else 0.08
            p_wing = 0.09
            p_voucher = 0.03
            p_cash = max(0.08, 1.0 - (p_khqr + p_card + p_wing + p_voucher))
            pm_probs = np.array([p_khqr, p_cash, p_card, p_wing, p_voucher])
            pm_probs = pm_probs / pm_probs.sum()
            primary_pm = str(
                rng.choice(["KHQR", "Cash", "Card", "Wing", "Voucher"], p=pm_probs)
            )

            # Channel selection
            ch_r = rng.random()
            if ch_r < 0.62:
                channel = "Online Delivery"
            elif ch_r < 0.88:
                channel = "In-Store POS"
            else:
                channel = "Click & Collect"

            # Seller selection (In-Store POS & Click & Collect always fulfilled by Branch Fulfillment)
            if channel in ("In-Store POS", "Click & Collect"):
                seller_row = s_df.iloc[0]
            else:
                s_idx = int(rng.choice(len(s_df), p=s_probs))
                seller_row = s_df.iloc[s_idx]

            seller_id = seller_row["seller_id"]
            branch_id = seller_row["branch_id"]
            is_bottleneck = bool(seller_row["_is_bottleneck"])
            sla_target = int(seller_row["sla_target_days"])

            # Order timestamp
            hh = int(rng.integers(7, 22))
            mm = int(rng.integers(0, 60))
            ss = int(rng.integers(0, 60))
            purchase_dt = datetime(od.year, od.month, od.day, hh, mm, ss)

            # Status probabilities (COD cancels ~14-16% online vs KHQR ~2.5%, Card ~2%)
            if od >= date(2025, 12, 26) and channel == "Online Delivery":
                status_r = rng.random()
                if status_r < 0.35:
                    status = "processing"
                elif status_r < 0.72:
                    status = "shipped"
                else:
                    status = "delivered"
            else:
                if primary_pm == "Cash" and channel == "Online Delivery":
                    cancel_p = 0.152
                elif primary_pm == "Cash":
                    cancel_p = 0.045
                elif primary_pm == "KHQR":
                    cancel_p = 0.025
                elif primary_pm == "Card":
                    cancel_p = 0.021
                elif primary_pm == "Wing":
                    cancel_p = 0.040
                else:
                    cancel_p = 0.022

                r_st = rng.random()
                if r_st < cancel_p:
                    status = "cancelled"
                elif r_st < cancel_p + 0.018:
                    status = "returned"
                else:
                    status = "delivered"

            # Holiday logistics crunch multiplier (Khmer New Year / Pchum Ben / Sihanoukville bottlenecks)
            holiday_delay = (
                is_khmer_new_year_window(od) or is_pchum_ben_window(od)
            )

            # Fulfillment & SLA dates
            est_days = sla_target + (1 if holiday_delay else 0)
            est_date = od + timedelta(days=est_days) if channel == "Online Delivery" else od

            shipped_ts = None
            delivered_ts = None
            days_late = 0
            sla_bucket = "On Time / Early"

            if status == "delivered":
                if channel == "Online Delivery":
                    # Calibrate late probability to match realistic retail SLA distribution:
                    # ~77% on time, ~12% 1-3d late, ~6% 4-6d late, ~4% 7+d late overall
                    if is_bottleneck:
                        p_ontime, p_1_3, p_4_6 = 0.34, 0.24, 0.22
                    elif b_city == "Sihanoukville":
                        p_ontime, p_1_3, p_4_6 = 0.68, 0.17, 0.09
                    elif holiday_delay:
                        p_ontime, p_1_3, p_4_6 = 0.60, 0.20, 0.11
                    else:
                        p_ontime, p_1_3, p_4_6 = 0.87, 0.085, 0.032

                    sr = rng.random()
                    if sr < p_ontime:
                        days_late = int(rng.choice([-1, 0, 0, 0]))
                        sla_bucket = "On Time / Early"
                    elif sr < p_ontime + p_1_3:
                        days_late = int(rng.integers(1, 4))
                        sla_bucket = "1-3 Days Late"
                    elif sr < p_ontime + p_1_3 + p_4_6:
                        days_late = int(rng.integers(4, 7))
                        sla_bucket = "4-6 Days Late"
                    else:
                        days_late = int(rng.integers(7, 13))
                        sla_bucket = "7+ Days Late"

                    deliv_d = max(od + timedelta(days=1), est_date + timedelta(days=days_late))
                    days_late = (deliv_d - est_date).days
                    ship_offset = max(1, min((deliv_d - od).days, 1 if days_late <= 1 else 2))
                    shipped_ts = datetime(
                        (od + timedelta(days=ship_offset)).year,
                        (od + timedelta(days=ship_offset)).month,
                        (od + timedelta(days=ship_offset)).day,
                        int(rng.integers(8, 19)),
                        int(rng.integers(0, 60)),
                        0,
                    )
                    delivered_ts = datetime(
                        deliv_d.year,
                        deliv_d.month,
                        deliv_d.day,
                        int(rng.integers(9, 20)),
                        int(rng.integers(0, 60)),
                        0,
                    )
                    if sla_bucket == "7+ Days Late" and rng.random() < 0.72:
                        bad_sla_churned = True
                    elif sla_bucket == "4-6 Days Late" and rng.random() < 0.45:
                        bad_sla_churned = True
                    elif sla_bucket == "1-3 Days Late" and rng.random() < 0.16:
                        bad_sla_churned = True
                else:
                    shipped_ts = purchase_dt + timedelta(hours=int(rng.integers(1, 3)))
                    delivered_ts = purchase_dt + timedelta(hours=int(rng.integers(2, 5)))
                    days_late = 0
                    sla_bucket = "On Time / Early"
            elif status in ("shipped", "returned"):
                ship_d = od + timedelta(days=1)
                shipped_ts = datetime(
                    ship_d.year, ship_d.month, ship_d.day,
                    int(rng.integers(8, 19)), int(rng.integers(0, 60)), 0,
                )

            # Format timestamps with ~12% messy YYYY/MM/DD format
            def fmt_ts(dt: datetime | None) -> str | None:
                if dt is None:
                    return None
                if rng.random() < 0.12:
                    return dt.strftime("%Y/%m/%d %H:%M:%S")
                return dt.strftime("%Y-%m-%d %H:%M:%S")

            status_raw = f" {status} " if rng.random() < 0.03 else status

            order_rows.append(
                {
                    "order_id": order_id,
                    "customer_account_id": acct_used,
                    "branch_id": branch_id,
                    "branch_city": b_city,
                    "channel": channel,
                    "order_status": status_raw,
                    "order_purchase_ts": fmt_ts(purchase_dt),
                    "order_shipped_ts": fmt_ts(shipped_ts),
                    "order_delivered_ts": fmt_ts(delivered_ts),
                    "order_estimated_delivery_date": est_date.isoformat(),
                }
            )

            # Generate 1..4 order items
            fx = fx_map[od]
            n_items_probs = [0.58, 0.27, 0.10, 0.05]
            if tier in ("Gold", "Platinum"):
                n_items_probs = [0.38, 0.34, 0.18, 0.10]
            elif is_khmer_new_year_window(od) or is_pchum_ben_window(od):
                n_items_probs = [0.44, 0.32, 0.15, 0.09]
            n_items = int(rng.choice([1, 2, 3, 4], p=n_items_probs))
            picked_prod_idxs = rng.choice(len(prod_ids), size=n_items, replace=False, p=prod_probs)

            order_total_usd = 0.0
            for item_num, pidx in enumerate(picked_prod_idxs, start=1):
                qty = int(rng.choice([1, 1, 1, 2, 3], p=[0.62, 0.12, 0.08, 0.12, 0.06]))
                if tier == "Platinum" and rng.random() < 0.28:
                    qty += 1
                unit_usd = float(prod_prices[pidx])
                disc_pct = 0.0
                if tier == "Platinum":
                    disc_pct = float(rng.choice([0.0, 0.05, 0.10], p=[0.35, 0.40, 0.25]))
                elif tier == "Gold":
                    disc_pct = float(rng.choice([0.0, 0.05], p=[0.55, 0.45]))
                elif rng.random() < 0.12:
                    disc_pct = 0.05

                gross_usd = unit_usd * qty
                disc_usd = round(gross_usd * disc_pct, 2)
                # Ensure strictly positive net item revenue
                if gross_usd - disc_usd < 1.0:
                    disc_usd = 0.0

                if channel == "Online Delivery":
                    wt_kg = (prod_weights_g[pidx] * qty) / 1000.0
                    base_freight = 1.50 if b_city == "Phnom Penh" else (2.50 if b_city == "Siem Reap" else 3.25)
                    freight_usd = round(base_freight + 0.55 * min(wt_kg, 8.0), 2)
                else:
                    freight_usd = 0.0

                net_item_usd = round(gross_usd - disc_usd, 2)
                order_total_usd += net_item_usd + freight_usd

                # Native currency (~58% USD, ~42% KHR with realistic dirty string variants)
                is_khr = rng.random() < 0.42
                if is_khr:
                    curr_raw = str(rng.choice(["KHR", "khr", "Riel"], p=[0.74, 0.18, 0.08]))
                    # Exact FX conversion rounded to 2 dp in KHR prevents drift while preserving KHR scale
                    unit_nat = round(unit_usd * fx, 0)
                    disc_nat = round(disc_usd * fx, 0)
                    freight_nat = round(freight_usd * fx, 0)
                else:
                    curr_raw = str(rng.choice(["USD", "usd", "US$"], p=[0.76, 0.16, 0.08]))
                    unit_nat = round(unit_usd, 2)
                    disc_nat = round(disc_usd, 2)
                    freight_nat = round(freight_usd, 2)

                item_rows.append(
                    {
                        "order_id": order_id,
                        "order_item_id": item_num,
                        "product_id": str(prod_ids[pidx]),
                        "seller_id": seller_id,
                        "quantity": qty,
                        "unit_price_native": unit_nat,
                        "item_discount_native": disc_nat,
                        "freight_native": freight_nat,
                        "currency_code": curr_raw,
                    }
                )

            # Recompute exact USD order total from the rounded native amounts so payments match precisely!
            order_items_slice = item_rows[-n_items:]
            exact_total_usd = 0.0
            for it in order_items_slice:
                cc = it["currency_code"].upper()
                amt_nat = it["unit_price_native"] * it["quantity"] - it["item_discount_native"] + it["freight_native"]
                exact_total_usd += (amt_nat / fx) if cc in ("KHR", "RIEL") else amt_nat
            exact_total_usd = round(exact_total_usd, 2)

            # Payments (~16% split payments: 2-3 legs summing exactly to exact_total_usd)
            is_split = rng.random() < 0.16 and exact_total_usd >= 12.0
            if not is_split:
                legs = [(primary_pm, exact_total_usd)]
            else:
                if rng.random() < 0.25 and exact_total_usd >= 25.0:
                    # 3-leg split: Voucher + Cash + KHQR
                    v_amt = round(exact_total_usd * float(rng.uniform(0.08, 0.18)), 2)
                    c_amt = round(exact_total_usd * float(rng.uniform(0.20, 0.35)), 2)
                    rem = round(exact_total_usd - v_amt - c_amt, 2)
                    legs = [("Voucher", v_amt), ("Cash", c_amt), (primary_pm if primary_pm != "Voucher" else "KHQR", rem)]
                else:
                    # 2-leg split
                    sec_pm = "Voucher" if rng.random() < 0.55 else ("Cash" if primary_pm == "KHQR" else "KHQR")
                    if sec_pm == primary_pm:
                        sec_pm = "Voucher"
                    first_amt = round(exact_total_usd * float(rng.uniform(0.15, 0.42)), 2)
                    rem = round(exact_total_usd - first_amt, 2)
                    # Make primary_pm the larger leg so primary method attribution stays clean
                    if first_amt >= rem:
                        legs = [(primary_pm, first_amt), (sec_pm, rem)]
                    else:
                        legs = [(primary_pm, rem), (sec_pm, first_amt)]

            for p_seq, (pm, leg_usd) in enumerate(legs, start=1):
                pay_curr = "KHR" if (pm in ("KHQR", "Cash", "Wing") and rng.random() < 0.44) else "USD"
                pay_amt_nat = round(leg_usd * fx, 0) if pay_curr == "KHR" else round(leg_usd, 2)
                installments = int(rng.choice([1, 3, 6], p=[0.84, 0.10, 0.06])) if pm == "Card" and leg_usd >= 60 else 1
                payment_rows.append(
                    {
                        "order_id": order_id,
                        "payment_sequential": p_seq,
                        "payment_method": pm,
                        "payment_currency": pay_curr,
                        "payment_amount_native": pay_amt_nat,
                        "installments": installments,
                    }
                )

            # Reviews (~87% coverage of delivered orders)
            if status == "delivered" and delivered_ts is not None and rng.random() < 0.87:
                if channel != "Online Delivery" or sla_bucket == "On Time / Early":
                    score = int(rng.choice([1, 2, 3, 4, 5], p=[0.025, 0.030, 0.065, 0.175, 0.705]))
                elif sla_bucket == "1-3 Days Late":
                    score = int(rng.choice([1, 2, 3, 4, 5], p=[0.15, 0.12, 0.19, 0.24, 0.30]))
                elif sla_bucket == "4-6 Days Late":
                    score = int(rng.choice([1, 2, 3, 4, 5], p=[0.46, 0.18, 0.16, 0.11, 0.09]))
                else:
                    score = int(rng.choice([1, 2, 3, 4, 5], p=[0.76, 0.12, 0.06, 0.04, 0.02]))

                rev_ts = delivered_ts + timedelta(hours=int(rng.integers(6, 120)))
                review_rows.append(
                    {
                        "review_id": f"REV-{review_seq:07d}",
                        "order_id": order_id,
                        "review_score": score,
                        "review_comment": review_comment(score, sla_bucket, rng),
                        "review_created_ts": rev_ts.strftime("%Y-%m-%d %H:%M:%S"),
                    }
                )
                review_seq += 1

    orders_df = pd.DataFrame(order_rows)
    items_df = pd.DataFrame(item_rows)
    payments_df = pd.DataFrame(payment_rows)
    reviews_df = pd.DataFrame(review_rows)

    # Inject ~0.4% exact duplicate rows in raw_orders and raw_order_reviews (webhook/POS retries)
    dup_ord_cnt = max(1, int(len(orders_df) * 0.004))
    dup_ord_idx = rng.choice(len(orders_df), size=dup_ord_cnt, replace=False)
    orders_df = pd.concat([orders_df, orders_df.iloc[dup_ord_idx]], ignore_index=True)

    dup_rev_cnt = max(1, int(len(reviews_df) * 0.004))
    dup_rev_idx = rng.choice(len(reviews_df), size=dup_rev_cnt, replace=False)
    reviews_df = pd.concat([reviews_df, reviews_df.iloc[dup_rev_idx]], ignore_index=True)

    return orders_df, items_df, payments_df, reviews_df


def main() -> None:
    rng = np.random.default_rng(SEED)
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    print("Generating synthetic Cambodian retail dataset (AngkorMart Commerce, seed=20260413)...")
    fx_df, fx_map = generate_fx_rates(rng)
    cat_df = generate_categories()
    products_df = generate_products(rng)
    sellers_df = generate_sellers(rng)
    customers_raw_df, cust_meta_df = generate_customers(rng, n_unique=24000)

    orders_df, items_df, payments_df, reviews_df = generate_transactions(
        rng=rng,
        fx_map=fx_map,
        products_df=products_df,
        sellers_df=sellers_df,
        cust_meta_df=cust_meta_df,
        target_orders=65000,
    )

    # Drop internal simulation columns before writing raw CSVs
    sellers_out = sellers_df.drop(columns=["_weight", "_is_bottleneck"])

    tables: dict[str, pd.DataFrame] = {
        "raw_fx_rates.csv": fx_df,
        "raw_category_mapping.csv": cat_df,
        "raw_products.csv": products_df,
        "raw_sellers.csv": sellers_out,
        "raw_customers.csv": customers_raw_df,
        "raw_orders.csv": orders_df,
        "raw_order_items.csv": items_df,
        "raw_order_payments.csv": payments_df,
        "raw_order_reviews.csv": reviews_df,
    }

    manifest_files: dict[str, dict[str, Any]] = {}
    for filename, df in tables.items():
        path = RAW_DIR / filename
        df.to_csv(path, index=False, encoding="utf-8", quoting=csv.QUOTE_MINIMAL)
        manifest_files[filename] = {
            "row_count": int(len(df)),
            "column_count": int(len(df.columns)),
            "columns": list(df.columns),
            "size_bytes": int(path.stat().st_size),
            "sha256": sha256_file(path),
        }
        print(f"  Wrote {filename}: {len(df):,} rows ({path.stat().st_size / 1024:.1f} KB)")

    manifest = {
        "dataset_name": "AngkorMart Commerce (Cambodian Multi-Branch Retail Benchmark)",
        "synthetic": True,
        "seed": SEED,
        "date_range": {"start": START_DATE.isoformat(), "end": END_DATE.isoformat()},
        "branches": ["PP-BKK1", "PP-ToulKork", "PP-SenSok", "SR-PubStreet", "SR-WatBo", "SHV-Otres", "SHV-Downtown"],
        "unique_customers_generated": int(len(cust_meta_df)),
        "customer_account_rows": int(len(customers_raw_df)),
        "duplicate_orders_injected": int(orders_df.duplicated(subset=["order_id"]).sum()),
        "duplicate_reviews_injected": int(reviews_df.duplicated(subset=["review_id"]).sum()),
        "files": manifest_files,
        "injected_data_quality_issues": [
            "Weekday-only NBC FX reference rates (weekends & Cambodian public holidays omitted; requires LOCF spine)",
            "Customer identity split: customer_account_id vs customer_unique_id (guest/secondary accounts)",
            "Mixed USD/KHR currency code variants ('USD', 'usd', 'US$', 'KHR', 'khr', 'Riel')",
            "Messy Khmer-romanized & whitespace/cased category_raw labels",
            "Mixed timestamp formats ('YYYY-MM-DD HH:MM:SS' vs 'YYYY/MM/DD HH:MM:SS') and status whitespace",
            "~0.4% exact duplicate rows in raw_orders and raw_order_reviews",
            "Split payment legs (2-3 rows per order) causing fan-out inflation if naively joined to line items",
            "Mixed Cambodian phone number formats and inconsistent city casing",
        ],
    }
    manifest_path = RAW_DIR / "DATA_DICTIONARY_AND_MANIFEST.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Wrote manifest: {manifest_path}")


if __name__ == "__main__":
    main()

"""Seed script to populate database with synthetic customer profiles, products, and sample return requests."""

import asyncio
import os
import random
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

VALID_REASON_CATEGORIES = {
    "defective",
    "not_as_described",
    "changed_mind",
    "wrong_item",
    "better_price_found",
    "no_longer_needed",
}

from app.database import engine
from app.models.base import Base
from app.models.models import (
    CIEDecision,
    GradingResult,
    Match,
    Product,
    ProductPassport,
    ReturnRequest,
    TransparencyReport,
    User,
)
from app.services.llama_client import generate_embedding
from app.services.sustainability import calculate_sustainability

BRANDS = {
    "electronics": ["VoltEdge", "AuraSound", "PixelMax", "CoreByte", "ApexVision"],
    "footwear": ["Strider", "RunSwift", "AeroPace", "CloudStep", "TerraWalk"],
    "clothing": ["EkoThread", "VaporFit", "UrbanWeave", "ThermaLoft", "LunaSilk"],
    "accessories": ["ChronoLine", "OpticShade", "SafeKeep", "LuxeWrap", "PortaStrap"],
    "home_appliances": ["PureBreeze", "HydroBrew", "ThermoChef", "RoboSweep", "NovaWarm"],
}

PRODUCT_TEMPLATES = {
    "electronics": [
        ("Wireless Noise-Canceling Headphones", "Premium over-ear audio with active noise cancelation.", 15000),
        ("Smart Fitness Watch", "Tracks heart rate, steps, sleep, and workouts with GPS.", 12000),
        ("Mechanical Gaming Keyboard", "Tactile switches, RGB lighting, and custom macro keys.", 9900),
        ("Portable Bluetooth Speaker", "Waterproof rugged design with 20 hours of battery life.", 5900),
        ("Dual USB-C Power Bank", "High capacity 20000mAh fast charger for laptops and phones.", 4900),
    ],
    "footwear": [
        ("Cushioned Road Running Shoes", "Engineered mesh upper with high-rebound cushioning.", 11000),
        ("Waterproof Hiking Boots", "Full grain leather with durable grip rubber outsole.", 14000),
        ("Minimalist Training Sneakers", "Zero-drop flexible sole for cross-training and gym.", 8500),
        ("Urban Casual Loafers", "Suede leather slip-on with comfortable memory foam insole.", 9500),
        ("Ergonomic Athletic Slides", "Contoured footbed for post-workout recovery.", 3500),
    ],
    "clothing": [
        ("All-Weather Windbreaker Jacket", "Water-resistant lightweight ripstop shell.", 7500),
        ("Merino Wool Baselayer Shirt", "Odour-resistant breathable thermal top.", 6000),
        ("Stretch Athletic Joggers", "Moisture-wicking fabric with zipped security pockets.", 5000),
        ("Heavyweight Cotton Pullover Hoodie", "Soft brushed fleece interior with classic fit.", 4500),
        ("Seamless Performance T-Shirt", "Anti-chafing active tee with mesh ventilation.", 3000),
    ],
    "accessories": [
        ("Stainless Steel Chronograph Watch", "Waterproof quartz watch with leather strap.", 18000),
        ("Polarized Sports Sunglasses", "UV400 protection with lightweight shatterproof frames.", 4500),
        ("Anti-Theft Commuter Backpack", "Hidden pockets and laptop compartment with USB charging port.", 6500),
        ("RFID Blocking Leather Wallet", "Slim bifold layout with quick access card slots.", 3500),
        ("Compact Travel Umbrella", "Windproof double canopy with automatic open-close.", 2500),
    ],
    "home_appliances": [
        ("HEPA Air Purifier", "Three-stage filtration removes dust, smoke, and pet dander.", 13000),
        ("Programmable Drip Coffee Maker", "12-cup glass carafe with strength selector and timer.", 6900),
        ("Digital Air Fryer Oven", "Multi-cooker with presets and rapid air convection.", 9900),
        ("Robotic Vacuum Cleaner", "Self-charging smart navigation maps and sweeps floors.", 22000),
        ("Personal Smoothie Blender", "High-torque motor with portable travel cups.", 4000),
    ]
}

STATED_REASONS = [
    "The product arrived with a noticeable scratch on the front cover. I am very disappointed with the visual condition and would like to request a refund.",
    "The size fits much tighter than expected. It is uncomfortable to wear for long walks. I need to return it and get a larger size.",
    "The audio quality is crackly on the left side, and the bluetooth disconnects periodically. Definitely defective.",
    "The color of the jacket is much darker than shown in the photos online. It looks almost black instead of green. Disappointed.",
    "I changed my mind after purchasing. The item is still brand new in the box, never opened or used. Just don't need it.",
    "The shipping box was damaged and the appliance does not power on when plugged into the socket. Looks like it was broken in transit.",
]

async def seed_data():
    """Seed synthetic data into the database."""
    print("Connecting and creating database tables...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSession(engine) as session:
        try:
            # Check if database is already seeded
            prod_check = await session.execute(select(Product).limit(1))
            if prod_check.scalar():
                print("Database is already seeded with data. Skipping.")
                return

            print("Generating 100 products...")
            products = []
            categories = list(PRODUCT_TEMPLATES.keys())
            for i in range(100):
                category = categories[i % len(categories)]
                templates = PRODUCT_TEMPLATES[category]
                name, desc, base_price_cents = templates[random.randint(0, len(templates) - 1)]
                brand = BRANDS[category][random.randint(0, len(BRANDS[category]) - 1)]
                
                # Add unique number to product name
                p_name = f"{brand} {name} v{i // len(categories) + 1}"
                
                # Vary price slightly (+/- 20%)
                variance = random.uniform(0.8, 1.2)
                price = int(base_price_cents * variance)

                product = Product(
                    id=uuid.uuid4(),
                    name=p_name,
                    category=category,
                    brand=brand,
                    original_price=price,
                    description=f"High-quality {brand} product from the {category} category. {desc}",
                    specifications={"model_code": f"SL-{category[:3].upper()}-{i+100}"},
                    image_url=f"/placeholder_{category}.jpg",
                    created_at=datetime.utcnow() - timedelta(days=random.randint(10, 100))
                )
                products.append(product)
                session.add(product)

            print("Generating 50 synthetic customers with embeddings...")
            customers = []
            first_names = ["James", "Mary", "John", "Patricia", "Robert", "Jennifer", "Michael", "Linda", "William", "Elizabeth", "David", "Barbara", "Richard", "Susan", "Joseph", "Jessica", "Thomas", "Sarah", "Charles", "Karen"]
            last_names = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Miller", "Davis", "Garcia", "Rodriguez", "Wilson", "Martinez", "Anderson", "Taylor", "Thomas", "Hernandez", "Moore", "Martin", "Jackson", "Thompson", "White"]

            seen_emails = set()
            for i in range(50):
                name = f"{random.choice(first_names)} {random.choice(last_names)}"
                email = f"{name.lower().replace(' ', '.')}@example.com"
                if email in seen_emails:
                    name = f"{name} {i}"
                    email = f"{name.lower().replace(' ', '.')}@example.com"
                seen_emails.add(email)
                
                b_min = random.choice([2000, 5000, 10000]) # $20-$100
                b_max = random.choice([50000, 100000, 150000, 200000]) # $500-$2000

                # Categories affinities
                affinities = {cat: round(random.uniform(0.1, 1.0), 2) for cat in PRODUCT_TEMPLATES.keys()}
                brand_prefs = [random.choice(BRANDS[cat]) for cat in PRODUCT_TEMPLATES.keys()]

                # Build preference text
                pref_text = f"Preferences: brands={' '.join(brand_prefs)} categories={' '.join(affinities.keys())}"
                
                # Pre-generate embedding (with random mock fallback)
                try:
                    # Attempt generation with a short timeout to prevent hanging
                    embedding = await asyncio.wait_for(generate_embedding(pref_text), timeout=3.0)
                except Exception:
                    # Mock vector dimension 768 for text-embedding-004
                    embedding = [random.uniform(-0.1, 0.1) for _ in range(768)]

                user = User(
                    id=uuid.uuid4(),
                    name=name,
                    email=email,
                    budget_min=b_min,
                    budget_max=b_max,
                    purchase_history=[],
                    wishlist=[f"{b} item" for b in brand_prefs],
                    cart_activity=[],
                    browsing_history=[],
                    brand_preferences=brand_prefs,
                    category_affinities=affinities,
                    rating_preferences={
                        "min": 0.5,
                        "preferred": 0.8,
                        "profile_embedding": embedding
                    },
                    quality_preferences=random.choice([["A", "B"], ["A", "B", "C"], ["A"]]),
                    filter_usage_history=[],
                    saved_products=[],
                    shared_products=[],
                    created_at=datetime.utcnow() - timedelta(days=random.randint(5, 50))
                )
                customers.append(user)
                session.add(user)

            await session.flush()

            print("Generating 20 sample return requests...")
            # Ensure upload folder exists
            uploads_dir = Path("uploads")
            uploads_dir.mkdir(exist_ok=True)

            status_list = [
                "submitted", "submitted", "media_rejected", "grading", "graded", 
                "evaluating", "evaluated", "passport_created", "matched", "completed"
            ]

            for i in range(20):
                product = random.choice(products)
                customer = random.choice(customers)
                reason_cat = random.choice(STATED_REASONS)

                status = status_list[i % len(status_list)]

                # Mock file storage
                ret_id = str(uuid.uuid4())
                ret_dir = uploads_dir / ret_id
                ret_dir.mkdir(exist_ok=True)
                
                # Write a dummy JPEG file
                img_name = f"item_image_1.jpg"
                img_path = ret_dir / img_name
                with open(img_path, "wb") as f:
                    f.write(b"dummy image content bytes")

                media_urls = [f"uploads/{ret_id}/{img_name}"]

                # Write a dummy video if needed
                video_url = None
                if random.choice([True, False]):
                    vid_name = "item_video.mp4"
                    vid_path = ret_dir / vid_name
                    with open(vid_path, "wb") as f:
                        f.write(b"dummy video content bytes")
                    video_url = f"uploads/{ret_id}/{vid_name}"

                quality_score = None
                quality_issues = []
                if status != "submitted":
                    quality_score = random.randint(55, 95) if status != "media_rejected" else random.randint(30, 65)
                    if quality_score < 70:
                        quality_issues = [{"type": "blur", "severity": "high", "description": "Stated image is too blurry", "affected_media": img_name}]

                ret_req = ReturnRequest(
                    id=uuid.UUID(ret_id),
                    user_id=customer.id,
                    product_id=product.id,
                    reason=reason_cat,
                    reason_category=random.choice(list(VALID_REASON_CATEGORIES)),
                    status=status,
                    media_urls=media_urls,
                    video_url=video_url,
                    quality_score=quality_score,
                    quality_issues=quality_issues,
                    created_at=datetime.utcnow() - timedelta(days=i, hours=2),
                    updated_at=datetime.utcnow() - timedelta(days=i)
                )
                session.add(ret_req)
                await session.flush()

                # Pre-populate completed details so they display immediately
                if status in ("graded", "evaluating", "evaluated", "passport_created", "matched", "completed"):
                    # Grading
                    grad = GradingResult(
                        return_request_id=ret_req.id,
                        grade=random.choice(["A", "B", "C"]),
                        confidence=round(random.uniform(0.7, 0.98), 2),
                        defects=[{"type": "scratch", "location": "casing", "severity": "minor", "description": "Hairline scratches"}],
                        refurbishment_needed=["Light cleaning", "Repackaging"],
                        estimated_refurb_cost=random.randint(500, 2500)
                    )
                    session.add(grad)
                    await session.flush()

                if status in ("evaluated", "passport_created", "matched", "completed"):
                    # CIE Decision
                    cie_dec = CIEDecision(
                        return_request_id=ret_req.id,
                        decision="RESELL" if grad.grade == "A" else "REFURBISH_RESELL",
                        confidence=random.randint(75, 98),
                        reasoning=["Optimized based on product high commercial demand", "Economically viable refurb cost"],
                        expected_recovery=int(product.original_price * (0.85 if grad.grade == "A" else 0.65)),
                        co2_saved=round(random.uniform(5.0, 80.0), 1),
                        sustainability_metrics={
                            "co2_saved": round(random.uniform(5.0, 80.0), 1),
                            "water_saved": random.randint(100, 5000),
                            "waste_diverted": round(random.uniform(0.1, 5.0), 2),
                            "circularity_score": random.randint(70, 95)
                        }
                    )
                    session.add(cie_dec)
                    await session.flush()

                if status in ("passport_created", "matched", "completed"):
                    # Product Passport
                    sustainability = calculate_sustainability(cie_dec.decision, product.category, product.original_price)
                    pass_id = uuid.uuid4()
                    passp = ProductPassport(
                        id=pass_id,
                        return_request_id=ret_req.id,
                        product_id=product.id,
                        trust_score=random.randint(75, 95),
                        trust_score_breakdown={"condition_confidence": 25, "refurbishment_quality": 24, "category_reliability": 18, "ai_confidence": 18, "total": 85},
                        grade=grad.grade,
                        ai_decision=cie_dec.decision,
                        refurbishment_actions=grad.refurbishment_needed,
                        sustainability_impact=sustainability.model_dump(),
                        timeline=[],
                        return_history=[],
                        inspection_history=[],
                        created_at=datetime.utcnow()
                    )
                    session.add(passp)
                    await session.flush()

                if status in ("matched", "completed"):
                    # Matches
                    for cust in customers[:5]: # just match first 5 for speed
                        mat = Match(
                            return_request_id=ret_req.id,
                            customer_id=cust.id,
                            match_score=random.randint(45, 92),
                            score_breakdown={"product_similarity": 22.0, "budget_compatibility": 18.0, "wishlist_interest": 10.0, "cart_abandonment": 0.0, "engagement": 5.0, "review_preference": 8.0, "filter_preference": 4.0, "total": 67.0},
                            match_signals=["budget_based", "previously_interested"],
                            recommendation="Personalized recommendation generated."
                        )
                        session.add(mat)
                    await session.flush()

                if status == "completed":
                    # Transparency Report
                    rep = TransparencyReport(
                        id=uuid.uuid4(),
                        return_request_id=ret_req.id,
                        product_passport_id=passp.id,
                        return_state_gallery=ret_req.media_urls,
                        verified_reason={"original": ret_req.reason, "verified": True, "ai_assessment": "Verified match", "consistency_score": 95},
                        grading_summary="Item is in good condition.",
                        decision_explanation="lifecycle recovery maximized",
                        trust_explainability=passp.trust_score_breakdown,
                        buyer_decision_support={"pros": ["good saving"], "cons": ["minor scratch"], "comparable_new_price": product.original_price, "savings_percentage": 25, "warranty_info": "90 days", "return_policy": "30 days"},
                        download_url=f"/api/reports/report_placeholder/download"
                    )
                    session.add(rep)

            await session.commit()
            print("Successfully seeded database with products, users, and returns.")

        except Exception as e:
            await session.rollback()
            print(f"Error seeding database: {e}")
            raise e

if __name__ == "__main__":
    asyncio.run(seed_data())

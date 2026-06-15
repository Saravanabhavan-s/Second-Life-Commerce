"""Next Best Owner (NBO) matching engine."""

import math
from app.models.models import CIEDecision, GradingResult, Product, User
from app.schemas.matching import BuyerMatch, MatchScoreBreakdown
from app.services.llama_client import generate_embedding, generate_text


def cosine_similarity(v1: list[float], v2: list[float]) -> float:
    """Calculate cosine similarity between two vectors using pure Python math."""
    if not v1 or not v2 or len(v1) != len(v2):
        return 0.0
    dot = sum(x * y for x, y in zip(v1, v2))
    norm_a = math.sqrt(sum(x * x for x in v1))
    norm_b = math.sqrt(sum(y * y for y in v2))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return float(dot / (norm_a * norm_b))


def calculate_budget_score(product_price: int, budget_min: int, budget_max: int) -> float:
    """Calculate budget compatibility score (0.0 to 1.0) based on piecewise decay.

    Rules:
        - 1.0 if product_price is within [budget_min, budget_max]
        - 0.8 if product_price < budget_min
        - Linear decay from 1.0 to 0.0 between budget_max and 1.2 * budget_max
        - 0.0 if product_price > 1.2 * budget_max
    """
    if budget_max <= 0:
        return 0.0
    if product_price < budget_min:
        return 0.8
    if product_price <= budget_max:
        return 1.0
    limit = budget_max * 1.2
    if product_price >= limit:
        return 0.0
    divisor = limit - budget_max
    return float(1.0 - (product_price - budget_max) / divisor)


def calculate_wishlist_match(product: Product, wishlist: list[str]) -> float:
    """Score matching wishlist interest."""
    if not wishlist:
        return 0.0
    brand_lower = product.brand.lower()
    name_lower = product.name.lower()
    for item in wishlist:
        item_lower = item.lower()
        if (
            item_lower in brand_lower
            or item_lower in name_lower
            or brand_lower in item_lower
            or name_lower in item_lower
        ):
            return 1.0
    return 0.0


def calculate_cart_abandonment_match(product: Product, cart_activity: list) -> float:
    """Score matching abandoned cart items."""
    for item in cart_activity:
        if isinstance(item, dict):
            prod_name = item.get("productName", "").lower()
            if prod_name and prod_name in product.name.lower():
                return 1.0
    return 0.0


def calculate_engagement_score(
    product: Product,
    browsing_history: list,
    saved_products: list,
) -> float:
    """Score engagement (browsing history views and saved products)."""
    score = 0.0
    for saved in saved_products:
        if str(saved).lower() in product.name.lower():
            score += 0.6
    for browse in browsing_history:
        if isinstance(browse, dict):
            prod_name = browse.get("productName", "").lower()
            if prod_name and prod_name in product.name.lower():
                score += 0.4
    return min(1.0, score)


def calculate_review_preference_match(grade: str, rating_preferences: dict) -> float:
    """Score rating and review condition matching."""
    grade_val = {"A": 1.0, "B": 0.8, "C": 0.6, "D": 0.3}.get(grade, 0.5)
    if not isinstance(rating_preferences, dict):
        return 0.5
    min_pref = rating_preferences.get("min", 0.0)
    preferred = rating_preferences.get("preferred", 1.0)
    if grade_val >= preferred:
        return 1.0
    if grade_val < min_pref:
        return 0.0
    span = preferred - min_pref
    if span <= 0:
        return 1.0
    return float((grade_val - min_pref) / span)


def calculate_filter_match(product: Product, filter_usage_history: list) -> float:
    """Score matching filters used historically by the customer."""
    if not filter_usage_history:
        return 0.0
    for item in filter_usage_history:
        if isinstance(item, dict):
            values = item.get("values", [])
            for val in values:
                if val.lower() in product.brand.lower() or val.lower() in product.category.lower():
                    return 1.0
    return 0.0


def build_customer_preference_text(customer: User) -> str:
    """Construct customer description text for preference embeddings."""
    brands = " ".join(customer.brand_preferences or [])
    categories = " ".join(
        customer.category_affinities.keys()
        if isinstance(customer.category_affinities, dict)
        else []
    )
    return f"Preferences: brands={brands} categories={categories}"


async def generate_recommendation(
    product: Product,
    customer: User,
    signals: list[str],
) -> str:
    """Generate personalized recommendation text via Llama."""
    prompt = f"""Generate a personalized recommendation message (1-2 sentences) for a circular commerce customer.
Customer Name: {customer.name}
Product: {product.brand} {product.name} (Pre-owned)
Match Signals: {', '.join(signals)}

Focus on why this pre-owned product is a great match for them.

Return ONLY a JSON response in the following format (no markdown, no other text):
{{
  "recommendation": "the recommendation text"
}}"""
    try:
        raw_rec = await generate_text(prompt)
        if isinstance(raw_rec, dict) and "recommendation" in raw_rec:
            return raw_rec["recommendation"].strip()
        elif isinstance(raw_rec, str) and raw_rec.strip():
            return raw_rec.strip()
    except Exception:
        pass
    return (
        f"Hi {customer.name}, based on your interest in {product.brand} and your budget, "
        f"this pre-owned {product.name} in excellent condition is a perfect fit!"
    )


async def find_best_owners(
    product: Product,
    grading: GradingResult,
    cie_decision: CIEDecision,
    customers: list[User],
    top_k: int = 10,
) -> list[BuyerMatch]:
    """Score and rank top synthetic customer profiles for a pre-owned product.

    Args:
        product: The product database entry.
        grading: The product condition grade.
        cie_decision: The circular intelligence path decision.
        customers: List of synthetic customer users.
        top_k: Number of ranked matches to return.

    Returns:
        Sorted list of BuyerMatch items.
    """
    # 1. Product embedding
    product_text = f"{product.name} {product.category} {product.brand} {product.description or ''}"
    product_embedding = await generate_embedding(product_text)

    scored_customers = []
    second_life_price = cie_decision.expected_recovery

    for customer in customers:
        signals = []

        # 2a. Product Similarity (30%)
        # Fetch pre-seeded embedding if present
        customer_embedding = None
        if isinstance(customer.rating_preferences, dict):
            customer_embedding = customer.rating_preferences.get("profile_embedding")

        if not customer_embedding:
            pref_text = build_customer_preference_text(customer)
            customer_embedding = await generate_embedding(pref_text)

        similarity = cosine_similarity(product_embedding, customer_embedding)
        # Scale cosine similarity (typically 0.3-0.8) to make it more spread
        similarity_score = max(0.0, min(1.0, (similarity - 0.2) / 0.8)) * 30.0

        if similarity > 0.6:
            signals.append("previously_interested")

        # 2b. Budget Compatibility (20%)
        budget_score = (
            calculate_budget_score(
                second_life_price, customer.budget_min, customer.budget_max
            )
            * 20.0
        )
        if budget_score > 10.0:
            signals.append("budget_based")

        # 2c. Wishlist Interest (15%)
        wishlist_match = calculate_wishlist_match(product, customer.wishlist)
        wishlist_score = wishlist_match * 15.0
        if wishlist_match > 0.5:
            signals.append("previously_interested")

        # 2d. Cart Abandonment (10%)
        cart_match = calculate_cart_abandonment_match(product, customer.cart_activity)
        cart_score = cart_match * 10.0
        if cart_match > 0.5:
            signals.append("cart_abandonment_recovery")

        # 2e. Engagement (10%)
        engagement_val = calculate_engagement_score(
            product, customer.browsing_history, customer.saved_products
        )
        engagement_score = engagement_val * 10.0
        if engagement_val > 0.5:
            signals.append("engagement_based")

        # 2f. Review & Rating Preference (10%)
        review_match = calculate_review_preference_match(
            grading.grade, customer.rating_preferences
        )
        review_score = review_match * 10.0
        if review_match > 0.5:
            signals.append("review_oriented")

        # 2g. Filter Preference (5%)
        filter_match = calculate_filter_match(product, customer.filter_usage_history)
        filter_score = filter_match * 5.0
        if filter_match > 0.5:
            signals.append("filter_based")

        # Quality preferences check
        if customer.quality_preferences and grading.grade in customer.quality_preferences:
            signals.append("quality_focused")

        # Deduplicate signals
        unique_signals = list(set(signals))
        # Ensure at least one signal is assigned
        if not unique_signals:
            unique_signals.append("budget_based")

        total_score = (
            similarity_score
            + budget_score
            + wishlist_score
            + cart_score
            + engagement_score
            + review_score
            + filter_score
        )
        total_score = max(0.0, min(100.0, total_score))

        breakdown = MatchScoreBreakdown(
            product_similarity=round(similarity_score, 1),
            budget_compatibility=round(budget_score, 1),
            wishlist_interest=round(wishlist_score, 1),
            cart_abandonment=round(cart_score, 1),
            engagement=round(engagement_score, 1),
            review_preference=round(review_score, 1),
            filter_preference=round(filter_score, 1),
            total=round(total_score, 1),
        )

        scored_customers.append({
            "customer": customer,
            "total_score": round(total_score, 1),
            "breakdown": breakdown,
            "unique_signals": unique_signals
        })

    # 3. Sort by score descending
    scored_customers.sort(key=lambda x: x["total_score"], reverse=True)

    # Filtering threshold logic
    # "WHEN all match scores are below 30, THE Next_Best_Owner_Matcher SHALL return an empty match list with a message indicating no strong matches were found."
    if all(x["total_score"] < 30.0 for x in scored_customers):
        return []

    top_scored = scored_customers[:top_k]

    # Generate recommendations in parallel
    async def get_match_with_recommendation(item) -> BuyerMatch:
        cust = item["customer"]
        rec = await generate_recommendation(product, cust, item["unique_signals"])
        return BuyerMatch(
            customer_id=str(cust.id),
            customer_name=cust.name,
            match_score=item["total_score"],
            score_breakdown=item["breakdown"],
            match_signals=item["unique_signals"],
            recommendation=rec,
        )

    import asyncio
    matches = await asyncio.gather(*(get_match_with_recommendation(item) for item in top_scored))
    
    # Sort matches again by score descending to maintain ordering
    matches = list(matches)
    matches.sort(key=lambda m: m.match_score, reverse=True)
    return matches

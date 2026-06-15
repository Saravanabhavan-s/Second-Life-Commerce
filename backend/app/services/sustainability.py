"""Sustainability metrics calculator for Circular Intelligence Engine."""

from app.schemas.cie import SustainabilityMetrics

# Category-specific environmental footprint values (CO2 in kg, Water in liters, Waste in kg)
CATEGORY_FOOTPRINTS = {
    "electronics": {"co2": 80.0, "water": 500.0, "waste": 2.5},
    "footwear": {"co2": 15.0, "water": 8000.0, "waste": 0.8},
    "clothing": {"co2": 10.0, "water": 2500.0, "waste": 0.5},
    "accessories": {"co2": 5.0, "water": 300.0, "waste": 0.2},
    "home_appliances": {"co2": 120.0, "water": 1500.0, "waste": 15.0},
}

# Decision-specific recovery efficiency factors and circularity scores
PATH_METRICS = {
    "RESELL": {"factor": 1.0, "circularity": 95},
    "REFURBISH_RESELL": {"factor": 0.85, "circularity": 80},
    "DONATE": {"factor": 0.70, "circularity": 60},
    "RECYCLE": {"factor": 0.40, "circularity": 25},
}


def calculate_sustainability(
    decision: str,
    category: str,
    original_price: int,
) -> SustainabilityMetrics:
    """Calculate sustainability metrics including CO2 saved, water saved, waste diverted,

    and a circularity score.

    Args:
        decision: One of RESELL, REFURBISH_RESELL, DONATE, RECYCLE.
        category: The product category.
        original_price: Price in cents.

    Returns:
        SustainabilityMetrics object.
    """
    # Fallback default values
    footprint = CATEGORY_FOOTPRINTS.get(
        category.lower(), {"co2": 20.0, "water": 1000.0, "waste": 1.0}
    )
    path_info = PATH_METRICS.get(
        decision, {"factor": 0.50, "circularity": 50}
    )

    factor = path_info["factor"]
    circularity_score = path_info["circularity"]

    # Optional price scale: slightly scale savings based on item size/value (using $100 baseline)
    # price_scale = clamp(original_price / 10000, 0.5, 2.0)
    price_scale = max(0.5, min(2.0, original_price / 10000.0))

    co2_saved = round(footprint["co2"] * factor * price_scale, 2)
    water_saved = round(footprint["water"] * factor * price_scale, 2)
    waste_diverted = round(footprint["waste"] * factor * price_scale, 2)

    return SustainabilityMetrics(
        co2_saved=max(0.0, co2_saved),
        water_saved=max(0.0, water_saved),
        waste_diverted=max(0.0, waste_diverted),
        circularity_score=max(0, min(100, int(circularity_score))),
    )

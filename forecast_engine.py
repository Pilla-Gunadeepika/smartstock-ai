
"""
SmartStock AI - Demand Forecasting Engine

Uses historical daily demand when available.
Does not invent demand predictions when history is missing.
"""

from datetime import date, datetime
from statistics import mean


def _parse_date(value):
    """Convert a date or date string to a date object."""
    if isinstance(value, datetime):
        return value.date()

    if isinstance(value, date):
        return value

    if not value:
        return None

    try:
        return date.fromisoformat(str(value)[:10])
    except (ValueError, TypeError):
        return None


def forecast_product(
    product,
    daily_demand_history=None,
    forecast_days=30
):
    """
    Forecast one product.

    daily_demand_history should contain historical daily quantities sold,
    for example [2, 3, 1, 4, 2].

    Returns a dictionary suitable for a Streamlit table.
    """

    stock = max(0, int(product.get("stock", 0) or 0))
    product_name = product.get("product", "Unknown product")
    product_id = product.get("product_id", "")
    reorder_level = max(
        0,
        int(product.get("reorder_level", 0) or 0)
    )

    history = daily_demand_history or []

    # Only non-negative numeric demand values are accepted.
    clean_history = []

    for value in history:
        try:
            demand = float(value)
            if demand >= 0:
                clean_history.append(demand)
        except (ValueError, TypeError):
            continue

    if not clean_history:
        return {
            "Product ID": product_id,
            "Product": product_name,
            "Current Stock": stock,
            "Average Daily Demand": None,
            "Forecast Period (Days)": forecast_days,
            "Forecast Demand": None,
            "Estimated Days Until Stockout": None,
            "Forecast Status": "Insufficient demand history",
            "Data Quality": "Historical demand required"
        }

    average_daily_demand = mean(clean_history)
    forecast_demand = average_daily_demand * forecast_days

    if average_daily_demand > 0:
        days_until_stockout = stock / average_daily_demand
    else:
        days_until_stockout = None

    if stock <= reorder_level:
        forecast_status = "At or below reorder level"
    elif (
        days_until_stockout is not None
        and days_until_stockout <= forecast_days
    ):
        forecast_status = "Stockout risk"
    else:
        forecast_status = "Stock appears sufficient"

    return {
        "Product ID": product_id,
        "Product": product_name,
        "Current Stock": stock,
        "Average Daily Demand": round(average_daily_demand, 2),
        "Forecast Period (Days)": forecast_days,
        "Forecast Demand": round(forecast_demand, 2),
        "Estimated Days Until Stockout": (
            round(days_until_stockout, 1)
            if days_until_stockout is not None
            else None
        ),
        "Forecast Status": forecast_status,
        "Data Quality": (
            f"{len(clean_history)} historical demand observations"
        )
    }


def forecast_inventory(
    products,
    demand_history=None,
    forecast_days=30
):
    """
    Forecast multiple products.

    demand_history format:
    {
        "PRODUCT_ID_1": [2, 3, 1, 4, 2],
        "PRODUCT_ID_2": [5, 4, 6, 3, 5]
    }

    The values represent historical daily demand quantities.
    """

    if forecast_days <= 0:
        raise ValueError("Forecast period must be greater than zero.")

    demand_history = demand_history or {}
    results = []

    for product in products:
        product_id = product.get("product_id", "")

        result = forecast_product(
            product=product,
            daily_demand_history=demand_history.get(
                product_id,
                []
            ),
            forecast_days=forecast_days
        )

        results.append(result)

    return results

"""
SmartStock AI - Smart Reorder Recommendation Engine

Uses historical demand forecasts when available.
Falls back to the existing reorder level when demand history
is unavailable.
"""


def recommend_reorder(
    product,
    average_daily_demand=None,
    lead_time_days=7,
    safety_stock_days=3
):
    """
    Calculate a suggested replenishment quantity for one product.

    average_daily_demand:
        Average daily sales or demand, if known.

    lead_time_days:
        Estimated number of days required for replenishment.

    safety_stock_days:
        Additional days of demand to keep as safety stock.
    """

    stock = max(0, int(product.get("stock", 0) or 0))
    reorder_level = max(
        0,
        int(product.get("reorder_level", 0) or 0)
    )

    product_id = product.get("product_id", "")
    product_name = product.get("product", "Unknown product")
    warehouse = product.get("warehouse", "Unknown warehouse")

    if lead_time_days < 0 or safety_stock_days < 0:
        raise ValueError(
            "Lead time and safety stock days cannot be negative."
        )

    if stock <= reorder_level:
        stock_status = "Reorder threshold reached"
    else:
        stock_status = "Above reorder threshold"

    if average_daily_demand is not None:
        demand = float(average_daily_demand)

        if demand < 0:
            raise ValueError("Daily demand cannot be negative.")

        target_stock = (
            demand * (lead_time_days + safety_stock_days)
        )

        target_stock = max(
            reorder_level,
            int(target_stock + 0.999999)
        )

        recommended_quantity = max(0, target_stock - stock)

        if recommended_quantity > 0:
            action = "Replenish"
        else:
            action = "No immediate replenishment suggested"

        calculation_method = "Demand-based estimate"

    else:
        # Without demand history, use the configured reorder level.
        recommended_quantity = max(0, reorder_level - stock)

        if recommended_quantity > 0:
            action = "Replenish"
        else:
            action = "No immediate replenishment suggested"

        calculation_method = "Reorder-level threshold"

    return {
        "Product ID": product_id,
        "Product": product_name,
        "Warehouse": warehouse,
        "Current Stock": stock,
        "Reorder Level": reorder_level,
        "Recommended Quantity": recommended_quantity,
        "Lead Time (Days)": lead_time_days,
        "Safety Stock (Days)": safety_stock_days,
        "Stock Status": stock_status,
        "Recommended Action": action,
        "Calculation Method": calculation_method
    }


def recommend_inventory_reorders(
    products,
    demand_history=None,
    lead_time_days=7,
    safety_stock_days=3
):
    """
    Generate reorder recommendations for a list of products.

    demand_history format:
    {
        "PRODUCT_ID_1": [2, 3, 1, 4, 2],
        "PRODUCT_ID_2": [5, 4, 6, 3, 5]
    }
    """

    demand_history = demand_history or {}
    recommendations = []

    for product in products:
        product_id = product.get("product_id", "")
        history = demand_history.get(product_id, [])

        clean_history = []

        for value in history:
            try:
                demand = float(value)

                if demand >= 0:
                    clean_history.append(demand)
            except (ValueError, TypeError):
                continue

        if clean_history:
            average_daily_demand = (
                sum(clean_history) / len(clean_history)
            )
        else:
            average_daily_demand = None

        recommendation = recommend_reorder(
            product=product,
            average_daily_demand=average_daily_demand,
            lead_time_days=lead_time_days,
            safety_stock_days=safety_stock_days
        )

        recommendations.append(recommendation)

    return recommendations

"""
SmartStock AI - Expiry and Inventory Risk Engine

Identifies expiry risks, low stock, and potential excess stock.
"""


from datetime import date, datetime


def parse_date(value):
    """Convert a date string or date object into a date."""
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


def assess_product_risk(
    product,
    expiry_warning_days=30,
    excess_stock_multiplier=3
):
    """
    Assess expiry and stock risks for one product.

    Excess stock is flagged only when stock is substantially above
    the configured reorder level. This is a simple heuristic,
    not a sales-based obsolescence prediction.
    """

    if expiry_warning_days < 0:
        raise ValueError(
            "Expiry warning days cannot be negative."
        )

    if excess_stock_multiplier <= 0:
        raise ValueError(
            "Excess stock multiplier must be greater than zero."
        )

    product_id = product.get("product_id", "")
    product_name = product.get("product", "Unknown product")
    category = product.get("category", "")
    warehouse = product.get("warehouse", "")

    stock = max(0, int(product.get("stock", 0) or 0))
    reorder_level = max(
        0,
        int(product.get("reorder_level", 0) or 0)
    )

    expiry_date = parse_date(product.get("expiry_date"))
    today = date.today()

    # Expiry risk
    days_until_expiry = None

    if expiry_date is not None:
        days_until_expiry = (expiry_date - today).days

        if days_until_expiry < 0:
            expiry_status = "Expired"
        elif days_until_expiry <= expiry_warning_days:
            expiry_status = "Expiry approaching"
        else:
            expiry_status = "Expiry not imminent"
    else:
        expiry_status = "No expiry date recorded"

    # Stock risk
    if stock == 0:
        stock_status = "Out of Stock"
    elif stock <= reorder_level:
        stock_status = "Low Stock"
    else:
        stock_status = "Healthy"

    # Potential excess stock heuristic
    if reorder_level > 0:
        excess_threshold = reorder_level * excess_stock_multiplier
        possible_excess = stock > excess_threshold
    else:
        excess_threshold = None
        possible_excess = False

    if possible_excess:
        excess_status = "Potential Excess Stock"
    else:
        excess_status = "No Excess Stock Flag"

    risks = []

    if expiry_status == "Expired" and stock > 0:
        risks.append("Expired stock on hand")
    elif expiry_status == "Expired":
        risks.append("Product is expired")

    elif expiry_status == "Expiry approaching" and stock > 0:
        risks.append("Expiry approaching")

    if stock_status == "Out of Stock":
        risks.append("Out of stock")
    elif stock_status == "Low Stock":
        risks.append("Low stock")

    if possible_excess:
        risks.append("Potential excess stock")

    if risks:
        overall_risk = "Attention Required"
    else:
        overall_risk = "No Immediate Risk Flag"

    return {
        "Product ID": product_id,
        "Product": product_name,
        "Category": category,
        "Warehouse": warehouse,
        "Current Stock": stock,
        "Reorder Level": reorder_level,
        "Expiry Date": (
            expiry_date.isoformat()
            if expiry_date
            else None
        ),
        "Days Until Expiry": days_until_expiry,
        "Expiry Risk": expiry_status,
        "Stock Risk": stock_status,
        "Excess Stock Risk": excess_status,
        "Overall Risk": overall_risk,
        "Risk Details": ", ".join(risks) if risks else "None"
    }


def assess_inventory_risks(
    products,
    expiry_warning_days=30,
    excess_stock_multiplier=3
):
    """Assess expiry and inventory risks for all products."""

    return [
        assess_product_risk(
            product,
            expiry_warning_days=expiry_warning_days,
            excess_stock_multiplier=excess_stock_multiplier
        )
        for product in products
    ]


def compare_replenishment_options(
    quantity,
    purchase_cost_per_unit,
    transfer_cost_per_unit,
    purchase_days,
    transfer_days,
    available_transfer_stock,
):
    """Compare buying, transferring, and combining both options."""

    if quantity <= 0:
        raise ValueError("Quantity must be greater than zero.")

    if min(
        purchase_cost_per_unit,
        transfer_cost_per_unit,
        purchase_days,
        transfer_days,
        available_transfer_stock,
    ) < 0:
        raise ValueError(
            "Costs, delivery days, and stock cannot be negative."
        )

    # Option 1: Buy the entire required quantity.
    purchase_cost = quantity * purchase_cost_per_unit

    options = [
        {
            "recommendation": "BUY",
            "reason": "Purchase the full required quantity.",
            "estimated_cost": purchase_cost,
            "estimated_days": purchase_days,
            "transfer_quantity": 0,
            "purchase_quantity": quantity,
        }
    ]

    # Option 2: Transfer the entire quantity if sufficient stock exists.
    if available_transfer_stock >= quantity:
        transfer_cost = quantity * transfer_cost_per_unit

        options.append({
            "recommendation": "TRANSFER",
            "reason": "Available transfer stock covers the full requirement.",
            "estimated_cost": transfer_cost,
            "estimated_days": transfer_days,
            "transfer_quantity": quantity,
            "purchase_quantity": 0,
        })

    # Option 3: Transfer available stock and purchase the shortfall.
    elif available_transfer_stock > 0:
        transfer_quantity = available_transfer_stock
        purchase_quantity = quantity - transfer_quantity

        hybrid_cost = (
            transfer_quantity * transfer_cost_per_unit
            + purchase_quantity * purchase_cost_per_unit
        )

        options.append({
            "recommendation": "TRANSFER + BUY",
            "reason": (
                f"Transfer {transfer_quantity} units and buy "
                f"{purchase_quantity} units."
            ),
            "estimated_cost": hybrid_cost,
            "estimated_days": max(transfer_days, purchase_days),
            "transfer_quantity": transfer_quantity,
            "purchase_quantity": purchase_quantity,
        })

    # Choose the lowest-cost option; use delivery time to break ties.
    best_option = min(
        options,
        key=lambda option: (
            option["estimated_cost"],
            option["estimated_days"],
        ),
    )

    return {
        **best_option,
        "required_quantity": quantity,
        "purchase_cost": purchase_cost,
        "transfer_cost": (
            quantity * transfer_cost_per_unit
            if available_transfer_stock >= quantity
            else min(quantity, available_transfer_stock)
            * transfer_cost_per_unit
        ),
        "hybrid_cost": (
            min(quantity, available_transfer_stock)
            * transfer_cost_per_unit
            + max(0, quantity - available_transfer_stock)
            * purchase_cost_per_unit
        ),
        "estimated_cost": best_option["estimated_cost"],
        "estimated_days": best_option["estimated_days"],
        "options_compared": options,
    }
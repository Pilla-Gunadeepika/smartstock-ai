
from decision_engine import compare_replenishment_options

result = compare_replenishment_options(
    quantity=100,
    purchase_cost_per_unit=50,
    transfer_cost_per_unit=20,
    purchase_days=5,
    transfer_days=2,
    available_transfer_stock=70,
)

print("Recommendation:", result["recommendation"])
print("Reason:", result["reason"])
print("Estimated cost:", result["estimated_cost"])
print("Estimated delivery days:", result["estimated_days"])

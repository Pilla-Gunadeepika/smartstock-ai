
import streamlit as st
import pandas as pd
import plotly.express as px
from decision_engine import compare_replenishment_options
from database import get_products
from datetime import date, timedelta
from forecast_engine import forecast_inventory
from smart_reorder_recommendation import recommend_inventory_reorders
from expiry_and_inventary_risk import assess_inventory_risks
from database import (
    init_db,
    get_products,
    add_product,
    update_stock,
    add_audit_log,
    edit_product,
    delete_product,
    transfer_stock,
)
# =========================================================
# PAGE CONFIGURATION
# =========================================================
st.set_page_config(
    page_title="SmartStock AI | Warehouse Management",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded"
)

# =========================================================
# DESIGN SYSTEM
# =========================================================
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

.stApp {
    background: #F5F7FB;
    color: #18243B;
}

[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #101B35 0%, #172B4D 100%);
}

[data-testid="stSidebar"] * {
    color: #F4F7FF;
}

[data-testid="stSidebar"] [data-testid="stRadio"] label {
    padding: 8px 10px;
    border-radius: 8px;
}

[data-testid="stSidebar"] hr {
    border-color: #354563;
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
}

.hero {
    background: linear-gradient(120deg, #172744, #244C7C);
    padding: 27px;
    border-radius: 18px;
    color: white;
    margin-bottom: 23px;
}

.hero h1 {
    color: white;
    font-size: 29px;
    margin-bottom: 8px;
}

.hero p {
    color: #D7E5FA;
    margin-bottom: 0;
}

.section-heading {
    color: #172744;
    font-size: 20px;
    font-weight: 750;
    margin: 18px 0 12px 0;
}

.metric-card {
    background: white;
    border: 1px solid #E4EAF3;
    border-radius: 15px;
    padding: 18px;
    min-height: 132px;
    box-shadow: 0 4px 15px rgba(24, 39, 75, 0.035);
}

.metric-label {
    color: #71809A;
    font-size: 13px;
    font-weight: 500;
}

.metric-value {
    color: #172744;
    font-size: 26px;
    font-weight: 800;
    margin: 10px 0 5px 0;
}

.metric-note {
    color: #14805E;
    font-size: 12px;
}

.panel {
    background: white;
    border: 1px solid #E4EAF3;
    border-radius: 15px;
    padding: 18px;
}

.small-note {
    color: #71809A;
    font-size: 12px;
}

.stButton > button {
    border-radius: 9px;
    border: 0;
    font-weight: 600;
}

[data-testid="stDataFrame"] {
    border: 1px solid #E4EAF3;
    border-radius: 12px;
}

h1, h2, h3 {
    color: #172744;
}

div[data-testid="stPlotlyChart"] {
    background: white;
    border: 1px solid #E4EAF3;
    border-radius: 14px;
    padding: 8px;
}

</style>
""", unsafe_allow_html=True)


# =========================================================
# SAMPLE DATA
# =========================================================
if "inventory" not in st.session_state:
    st.session_state.inventory = pd.DataFrame([
        {
            "Product ID": "EL001",
            "Product": "Laptop Pro 14",
            "Category": "Electronics",
            "Warehouse": "Warehouse A",
            "Stock": 24,
            "Reorder Level": 10,
            "Price": 65000,
            "Expiry Date": None,
            "Serial Number": "LP1001",
            "Warranty End": date.today() + timedelta(days=180),
            "Batch": "-",
            "Temperature": None,
            "Status": "Healthy"
        },
        {
            "Product ID": "EL002",
            "Product": "Smartphone X",
            "Category": "Electronics",
            "Warehouse": "Warehouse A",
            "Stock": 7,
            "Reorder Level": 10,
            "Price": 22000,
            "Expiry Date": None,
            "Serial Number": "SP2001",
            "Warranty End": date.today() + timedelta(days=25),
            "Batch": "-",
            "Temperature": None,
            "Status": "Low Stock"
        },
        {
            "Product ID": "EL003",
            "Product": "Wireless Headphones",
            "Category": "Electronics",
            "Warehouse": "Warehouse B",
            "Stock": 35,
            "Reorder Level": 12,
            "Price": 2800,
            "Expiry Date": None,
            "Serial Number": "WH3001",
            "Warranty End": date.today() + timedelta(days=300),
            "Batch": "-",
            "Temperature": None,
            "Status": "Healthy"
        },
        {
            "Product ID": "FD001",
            "Product": "Milk Pack",
            "Category": "Food",
            "Warehouse": "Warehouse A",
            "Stock": 12,
            "Reorder Level": 20,
            "Price": 35,
            "Expiry Date": date.today() + timedelta(days=3),
            "Serial Number": "-",
            "Warranty End": None,
            "Batch": "MILK-A01",
            "Temperature": 4.0,
            "Status": "Low Stock"
        },
        {
            "Product ID": "FD002",
            "Product": "Rice Bag 5kg",
            "Category": "Food",
            "Warehouse": "Warehouse B",
            "Stock": 80,
            "Reorder Level": 20,
            "Price": 350,
            "Expiry Date": date.today() + timedelta(days=180),
            "Serial Number": "-",
            "Warranty End": None,
            "Batch": "RICE-B12",
            "Temperature": None,
            "Status": "Healthy"
        },
        {
            "Product ID": "FD003",
            "Product": "Packaged Biscuits",
            "Category": "Food",
            "Warehouse": "Warehouse A",
            "Stock": 9,
            "Reorder Level": 15,
            "Price": 30,
            "Expiry Date": date.today() + timedelta(days=8),
            "Serial Number": "-",
            "Warranty End": None,
            "Batch": "BIS-C04",
            "Temperature": None,
            "Status": "Low Stock"
        },
        {
            "Product ID": "EL004",
            "Product": "LED Monitor",
            "Category": "Electronics",
            "Warehouse": "Warehouse B",
            "Stock": 16,
            "Reorder Level": 8,
            "Price": 14000,
            "Expiry Date": None,
            "Serial Number": "MN4001",
            "Warranty End": date.today() + timedelta(days=90),
            "Batch": "-",
            "Temperature": None,
            "Status": "Healthy"
        },
        {
            "Product ID": "FD004",
            "Product": "Cooking Oil 1L",
            "Category": "Food",
            "Warehouse": "Warehouse B",
            "Stock": 18,
            "Reorder Level": 20,
            "Price": 150,
            "Expiry Date": date.today() + timedelta(days=20),
            "Serial Number": "-",
            "Warranty End": None,
            "Batch": "OIL-D02",
            "Temperature": None,
            "Status": "Low Stock"
        }
    ])


if "damage_reports" not in st.session_state:
    st.session_state.damage_reports = []

if "audit_logs" not in st.session_state:
    st.session_state.audit_logs = []

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []


# =========================================================
# DATABASE CONNECTION AND INITIAL DATA MIGRATION
# =========================================================

init_db()

# Save the eight demo products only if the database is empty
saved_products = get_products()

if not saved_products:
    for _, row in st.session_state.inventory.iterrows():
        add_product(row.to_dict())

    saved_products = get_products()

# Convert database column names into the names used by app.py
inventory_df = pd.DataFrame(saved_products).rename(columns={
    "product_id": "Product ID",
    "product": "Product",
    "category": "Category",
    "warehouse": "Warehouse",
    "stock": "Stock",
    "reorder_level": "Reorder Level",
    "price": "Price",
    "expiry_date": "Expiry Date",
    "serial_number": "Serial Number",
    "warranty_end": "Warranty End",
    "batch": "Batch",
    "temperature": "Temperature",
    "status": "Status"
})

# Convert saved date strings into Python dates
for column in ["Expiry Date", "Warranty End"]:
    inventory_df[column] = pd.to_datetime(
        inventory_df[column], errors="coerce"
    ).apply(lambda value: value.date() if pd.notna(value) else None)

st.session_state.inventory = inventory_df

# =========================================================
# HELPER FUNCTIONS
# =========================================================
def metric_card(label, value, note):
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-label">{label}</div>
        <div class="metric-value">{value}</div>
        <div class="metric-note">{note}</div>
    </div>
    """, unsafe_allow_html=True)


def heading(title, subtitle=None):
    st.markdown(f'<div class="section-heading">{title}</div>',
                unsafe_allow_html=True)
    if subtitle:
        st.caption(subtitle)


def log_action(action):
    st.session_state.audit_logs.append({
        "Time": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S"),
        "User": st.session_state.get("username", "Demo Admin"),
        "Action": action
    })


def prepare_inventory():
    df = st.session_state.inventory.copy()
    df["Stock Value"] = df["Stock"] * df["Price"]
    return df


def get_expiry_date(value):
    if value is None or pd.isna(value):
        return None
    if isinstance(value, date):
        return value
    return pd.to_datetime(value).date()


# =========================================================
# SIDEBAR
# =========================================================
with st.sidebar:
    st.markdown("# 📦 SmartStock AI")
    st.caption("INTELLIGENT WAREHOUSE PLATFORM")
    st.divider()
    
    page = st.radio(
        "MAIN MENU",
        [
            "Overview",
            "Inventory Management",
            "AI Intelligence",
            "Demand Forecasting",
            "Smart Reorder Recommendations",
            "Expiry & Inventory Risk",
            "Electronics Module",
            "Food Module",
            "Warehouse Operations",
            "Buy vs. Transfer Decision",
            "AI Inventory Co-Pilot",
            "Reports & Analytics",
            "Admin & Audit"
        ],
        label_visibility="visible"
    )


    st.divider()

    st.markdown("### ⚙️ Workspace")
    st.caption("Demo environment")
    st.caption("Version 1.0")

    if st.button("🔄 Refresh Dashboard", use_container_width=True):
        st.rerun()


# =========================================================
# CURRENT DATA
# =========================================================
df = prepare_inventory()

total_products = len(df)
total_units = int(df["Stock"].sum())
total_value = float(df["Stock Value"].sum())
low_stock_df = df[df["Stock"] <= df["Reorder Level"]]

expiry_rows = []
for _, row in df.iterrows():
    expiry = get_expiry_date(row["Expiry Date"])
    if expiry is not None:
        days_left = (expiry - date.today()).days
        if days_left <= 14:
            expiry_rows.append({
                "Product": row["Product"],
                "Batch": row["Batch"],
                "Expiry Date": expiry,
                "Days Left": days_left,
                "Stock": row["Stock"]
            })

expiry_df = pd.DataFrame(
    expiry_rows,
    columns=["Product", "Batch", "Expiry Date", "Days Left", "Stock"]
)

electronics = df[df["Category"] == "Electronics"]
food = df[df["Category"] == "Food"]


# =========================================================
# OVERVIEW DASHBOARD
# =========================================================

    # Additional live inventory alerts
out_of_stock_df = df[df["Stock"] == 0]

overstock_df = df[
        (df["Stock"] > df["Reorder Level"]) &
        (df["Stock"] >= 2 * df["Reorder Level"]) &
        (df["Stock"] > 0)
    ]

alert3, alert4 = st.columns(2)

with alert3:
        st.markdown("#### 🚨 Out of Stock")

        if out_of_stock_df.empty:
            st.success("No products are out of stock.")
        else:
            st.dataframe(
                out_of_stock_df[
                    ["Product", "Category", "Warehouse", "Stock"]
                ],
                use_container_width=True,
                hide_index=True
            )

with alert4:
        st.markdown("#### 📦 Potential Overstock")

        if overstock_df.empty:
            st.success("No potential overstock items detected.")
        else:
            st.dataframe(
                overstock_df[
                    ["Product", "Stock", "Reorder Level", "Warehouse"]
                ],
                use_container_width=True,
                hide_index=True
            )
st.caption(
        "Prototype uses sample data. Predictions, temperature monitoring, "
        "and persistent database storage are not yet connected."
    )
if page == "Overview":
    st.markdown("""
    <div class="hero">
        <h1>Welcome to SmartStock AI 👋</h1>
        <p>Your warehouse command centre — monitor inventory, identify risks,
        and explore smarter stock decisions.</p>
    </div>
    """, unsafe_allow_html=True)

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        metric_card("📦 Product Types", f"{total_products}",
                    "Products in demo inventory")
    with c2:
        metric_card("🗃️ Total Units", f"{total_units:,}",
                    "Units currently recorded")
    with c3:
        metric_card("💰 Inventory Value", f"₹{total_value:,.0f}",
                    "Estimated stock value")
    with c4:
        metric_card("⚠️ Low Stock Items", f"{len(low_stock_df)}",
                    "At or below reorder level")

    heading("📊 Inventory Analytics")
    left, right = st.columns(2)

    with left:
        category_data = df.groupby("Category", as_index=False)["Stock"].sum()

        fig = px.bar(
            category_data,
            x="Category",
            y="Stock",
            color="Category",
            text="Stock",
            color_discrete_map={
                "Electronics": "#5278F5",
                "Food": "#20B89A"
            },
            title="Stock Units by Category"
        )
        fig.update_layout(
            height=340,
            showlegend=False,
            plot_bgcolor="white",
            paper_bgcolor="white",
            margin=dict(l=20, r=20, t=55, b=20)
        )
        fig.update_traces(textposition="outside")
        st.plotly_chart(fig, use_container_width=True)

    with right:
        fig = px.pie(
            df,
            names="Category",
            values="Stock Value",
            hole=0.65,
            color="Category",
            color_discrete_map={
                "Electronics": "#5278F5",
                "Food": "#20B89A"
            },
            title="Inventory Value Distribution"
        )
        fig.update_layout(
            height=340,
            paper_bgcolor="white",
            margin=dict(l=15, r=15, t=55, b=20)
        )
        st.plotly_chart(fig, use_container_width=True)

    heading("🚨 Action Centre", "Sample alerts calculated from the demo inventory.")

    alert1, alert2 = st.columns(2)

    with alert1:
        st.markdown("#### Low Stock")
        if low_stock_df.empty:
            st.success("No low-stock products.")
        else:
            st.dataframe(
                low_stock_df[["Product", "Stock", "Reorder Level"]],
                use_container_width=True,
                hide_index=True
            )

    with alert2:
        st.markdown("#### Near-Expiry Products")
        if expiry_df.empty:
            st.success("No products near expiry.")
        else:
            st.dataframe(
                expiry_df,
                use_container_width=True,
                hide_index=True
            )

    st.caption(
        "Prototype uses sample data. Predictions, temperature monitoring, "
        "and persistent database storage are not yet connected."
    )


# =========================================================
# INVENTORY MANAGEMENT
# =========================================================
elif page == "Inventory Management":
    st.title("📦 Inventory Management")
    st.caption("View, search, add, and update inventory records.")

    search = st.text_input("🔎 Search by product name or product ID")

    category_filter = st.selectbox(
        "Filter by category",
        ["All", "Electronics", "Food"]
    )

    view_df = prepare_inventory()

    if search:
        view_df = view_df[
            view_df["Product"].str.contains(search, case=False, na=False)
            | view_df["Product ID"].str.contains(search, case=False, na=False)
        ]

    if category_filter != "All":
        view_df = view_df[view_df["Category"] == category_filter]

    st.dataframe(
        view_df.drop(columns=["Warranty End", "Temperature"]),
        use_container_width=True,
        hide_index=True
    )

    heading("➕ Add New Product")

    with st.form("add_product_form", clear_on_submit=True):
        c1, c2 = st.columns(2)

        with c1:
            product_id = st.text_input("Product ID")
            product_name = st.text_input("Product name")
            category = st.selectbox("Category", ["Electronics", "Food"])
            warehouse = st.selectbox(
                "Warehouse", ["Warehouse A", "Warehouse B"]
            )

        with c2:
            stock = st.number_input("Opening stock", min_value=0, value=10)
            reorder = st.number_input("Reorder level", min_value=0, value=5)
            price = st.number_input("Unit price (₹)", min_value=0.0, value=100.0)

        submitted = st.form_submit_button("Add Product")

        if submitted:
            existing_ids = st.session_state.inventory["Product ID"].tolist()

            if not product_id.strip() or not product_name.strip():
                st.error("Enter both a product ID and product name.")
            elif product_id.strip() in existing_ids:
                st.error("That product ID already exists.")
            else:
                new_row = {
                    "Product ID": product_id.strip(),
                    "Product": product_name.strip(),
                    "Category": category,
                    "Warehouse": warehouse,
                    "Stock": int(stock),
                    "Reorder Level": int(reorder),
                    "Price": float(price),
                    "Expiry Date": None,
                    "Serial Number": "-",
                    "Warranty End": None,
                    "Batch": "-",
                    "Temperature": None,
                    "Status": "Healthy" if stock > reorder else "Low Stock"
                }

                try:
                    add_product(new_row)

                    log_action(f"Added product {product_id.strip()}")

                    add_audit_log(
                        st.session_state.get("username", "Demo Admin"),
                        f"Added product {product_id.strip()}"
                    )

                    st.success("Product saved to the database!")
                    st.rerun()

                except Exception as error:
                    st.error(f"Could not save product: {error}")
    heading("🔄 Update Stock")

    product_options = st.session_state.inventory["Product"].tolist()

    with st.form("update_stock_form"):
        selected_product = st.selectbox(
            "Select product", product_options, key="update_product"
        )
        adjustment = st.number_input(
            "Change in quantity (+ to add, - to remove)",
            min_value=-100000,
            max_value=100000,
            value=0
        )
        update_button = st.form_submit_button("Update Quantity")

        if update_button:
            idx = st.session_state.inventory.index[
                st.session_state.inventory["Product"] == selected_product
            ][0]

            current_stock = int(st.session_state.inventory.at[idx, "Stock"])
            new_stock = current_stock + int(adjustment)

            if new_stock < 0:
                st.error("Stock cannot be negative.")
            else:
                try:
                    product_id = st.session_state.inventory.at[idx, "Product ID"]

                    update_stock(product_id, new_stock)

                    action = (
                     f"Changed stock for {selected_product}: "
                     f"{current_stock} to {new_stock}"
                    )

                    log_action(action)

                    add_audit_log(
                    st.session_state.get("username", "Demo Admin"),
                    action
                )

                    st.success("Stock updated and saved to the database!")
                    st.rerun()

                except Exception as error:
                     st.error(f"Could not update stock: {error}")

    # =====================================================
    # EDIT PRODUCT
    # =====================================================
    heading("✏️ Edit Product Details")

    edit_options = st.session_state.inventory["Product ID"].tolist()

    selected_edit_id = st.selectbox(
        "Select Product ID to edit",
        edit_options,
        key="edit_product_id"
    )

    edit_row = st.session_state.inventory[
        st.session_state.inventory["Product ID"] == selected_edit_id
    ].iloc[0]

    with st.form("edit_product_form"):
        edit_name = st.text_input(
            "Product Name",
            value=str(edit_row["Product"])
        )

        edit_category = st.selectbox(
            "Category",
            ["Electronics", "Food"],
            index=0 if edit_row["Category"] == "Electronics" else 1
        )

        edit_warehouse = st.selectbox(
            "Warehouse",
            ["Warehouse A", "Warehouse B"],
            index=0 if edit_row["Warehouse"] == "Warehouse A" else 1
        )

        edit_reorder = st.number_input(
            "Reorder Level",
            min_value=0,
            value=int(edit_row["Reorder Level"])
        )

        edit_price = st.number_input(
            "Unit Price (₹)",
            min_value=0.0,
            value=float(edit_row["Price"])
        )

        edit_submitted = st.form_submit_button("Save Changes")

        if edit_submitted:
            if not edit_name.strip():
                st.error("Product name cannot be empty.")
            else:
                updated_product = {
                    "Product": edit_name.strip(),
                    "Category": edit_category,
                    "Warehouse": edit_warehouse,
                    "Reorder Level": int(edit_reorder),
                    "Price": float(edit_price),
                    "Expiry Date": edit_row["Expiry Date"],
                    "Serial Number": edit_row["Serial Number"],
                    "Warranty End": edit_row["Warranty End"],
                    "Batch": edit_row["Batch"],
                    "Temperature": edit_row["Temperature"],
                }

                try:
                    edit_product(selected_edit_id, updated_product)

                    action = f"Edited product {selected_edit_id}"
                    log_action(action)
                    add_audit_log(
                        st.session_state.get("username", "Demo Admin"),
                        action
                    )

                    st.success("Product details updated successfully!")
                    st.rerun()

                except Exception as error:
                    st.error(f"Could not edit product: {error}")

    # =====================================================
    # DELETE PRODUCT
    # =====================================================
    heading("🗑️ Delete Product")

    delete_id = st.selectbox(
        "Select Product ID to delete",
        st.session_state.inventory["Product ID"].tolist(),
        key="delete_product_id"
    )

    confirm_delete = st.checkbox(
        f"I confirm deletion of product {delete_id}",
        key="confirm_delete_product"
    )

    if st.button("Delete Selected Product", type="secondary"):
        if not confirm_delete:
            st.warning("Please confirm before deleting.")
        else:
            try:
                delete_product(delete_id)

                action = f"Deleted product {delete_id}"
                log_action(action)
                add_audit_log(
                    st.session_state.get("username", "Demo Admin"),
                    action
                )

                st.success("Product deleted successfully!")
                st.rerun()

            except Exception as error:
                st.error(f"Could not delete product: {error}")

# =========================================================
# AI INTELLIGENCE
# =========================================================
elif page == "AI Intelligence":
    st.title("🧠 AI Inventory Intelligence")
    st.caption("Explore demand patterns, stock risk and inventory decisions.")

    st.info(
        "These are rule-based prototype recommendations, not trained AI "
        "predictions. Reliable forecasting requires historical sales data."
    )

    c1, c2 = st.columns(2)

    with c1:
        heading("🎉 Festival & Seasonal Simulator")
        festival = st.selectbox(
            "Choose a scenario",
            ["Normal Period", "Diwali", "Summer Season", "Holiday Sale"]
        )
        uplift = {
            "Normal Period": 0,
            "Diwali": 35,
            "Summer Season": 20,
            "Holiday Sale": 25
        }[festival]

        st.metric("Illustrative demand uplift", f"{uplift}%")

        if st.button("Calculate Scenario"):
            st.write(
                f"Under the **{festival}** scenario, estimated demand is "
                f"{100 + uplift}% of the baseline. This is a configurable "
                "demo assumption, not a forecast from historical data."
            )

    with c2:
        heading("📈 What-If Warehouse Simulator")
        demand_change = st.slider(
            "Change in demand (%)", -50, 100, 20, 5
        )
        delay = st.slider("Supplier delay (days)", 0, 30, 5)

        sample_product = st.selectbox(
            "Product to simulate",
            st.session_state.inventory["Product"].tolist(),
            key="sim_product"
        )

        selected_row = st.session_state.inventory[
            st.session_state.inventory["Product"] == sample_product
        ].iloc[0]

        estimated_demand = max(
            0,
            round(float(selected_row["Stock"]) * (1 + demand_change / 100))
        )

        st.metric("Illustrative adjusted quantity", estimated_demand)
        st.caption(
            f"Supplier delay assumption: {delay} days. "
            "This simple scenario is not a full inventory simulation."
        )

    heading("🎯 Inventory Decision Score")

    scores = []
    for _, row in df.iterrows():
        score = 100

        if row["Stock"] <= row["Reorder Level"]:
            score -= 35

        expiry = get_expiry_date(row["Expiry Date"])
        if expiry:
            days_left = (expiry - date.today()).days
            if days_left <= 7:
                score -= 35
            elif days_left <= 14:
                score -= 20

        score = max(0, score)

        if score < 50:
            recommendation = "Urgent review"
        elif score < 80:
            recommendation = "Monitor"
        else:
            recommendation = "Healthy"

        scores.append({
            "Product": row["Product"],
            "Stock": row["Stock"],
            "Decision Score": score,
            "Recommendation": recommendation
        })

    st.dataframe(
        pd.DataFrame(scores),
        use_container_width=True,
        hide_index=True
    )

    heading("🛒 Buy vs. Transfer Decision")

    transfer_cost = st.number_input(
        "Estimated transfer cost (₹)", min_value=0.0, value=500.0
    )
    purchase_cost = st.number_input(
        "Estimated emergency purchase cost (₹)",
        min_value=0.0,
        value=800.0
    )

    if st.button("Compare Options"):
        if transfer_cost < purchase_cost:
            st.success(
                f"Transfer is cheaper by ₹{purchase_cost - transfer_cost:,.2f}, "
                "assuming comparable quantities and delivery times."
            )
        elif purchase_cost < transfer_cost:
            st.success(
                f"Purchasing is cheaper by ₹{transfer_cost - purchase_cost:,.2f}, "
                "assuming comparable quantities and delivery times."
            )
        else:
            st.info("Both options have the same estimated cost.")

    heading("🔁 Alternative Product Recommender")

    chosen = st.selectbox(
        "Product to find alternatives for",
        st.session_state.inventory["Product"].tolist(),
        key="alternative_product"
    )

    chosen_row = st.session_state.inventory[
        st.session_state.inventory["Product"] == chosen
    ].iloc[0]

    alternatives = df[
        (df["Category"] == chosen_row["Category"])
        & (df["Product"] != chosen)
        & (df["Stock"] > 0)
    ]

    if alternatives.empty:
        st.info("No in-stock alternative in this demo category.")
    else:
        st.dataframe(
            alternatives[["Product", "Stock", "Price", "Warehouse"]],
            use_container_width=True,
            hide_index=True
        )


# =========================================================
# ELECTRONICS MODULE
# =========================================================
elif page == "Electronics Module":
    st.title("💻 Electronics Inventory")
    st.caption("Serial numbers, warranty monitoring and damage management.")

    el = prepare_inventory()
    el = el[el["Category"] == "Electronics"]

    c1, c2, c3 = st.columns(3)

    with c1:
        metric_card("Devices / Product Units", f"{int(el['Stock'].sum())}",
                    "Units in electronics stock")

    with c2:
        metric_card("Low Stock Products",
                    f"{int((el['Stock'] <= el['Reorder Level']).sum())}",
                    "Require stock review")

    with c3:
        warranty_count = sum(
            1 for value in el["Warranty End"]
            if value is not None
            and not pd.isna(value)
            and 0 <= (value - date.today()).days <= 30
        )
        metric_card("Warranty Alerts", str(warranty_count),
                    "Warranty ends within 30 days")

    heading("🔢 Serial Number Tracking")
    st.dataframe(
        el[["Product ID", "Product", "Serial Number", "Stock", "Warehouse"]],
        use_container_width=True,
        hide_index=True
    )

    heading("🛡️ Warranty Tracking")

    warranty_data = []
    for _, row in el.iterrows():
        end_date = row["Warranty End"]
        if end_date is not None and not pd.isna(end_date):
            days = (end_date - date.today()).days
            warranty_data.append({
                "Product": row["Product"],
                "Serial Number": row["Serial Number"],
                "Warranty End": end_date,
                "Days Remaining": days,
                "Status": (
                    "Expired" if days < 0
                    else "Expiring Soon" if days <= 30
                    else "Active"
                )
            })

    st.dataframe(
        pd.DataFrame(warranty_data),
        use_container_width=True,
        hide_index=True
    )

    heading("🐌 Slow-Moving Stock")

    slow_days = st.slider(
        "No-sales period threshold (days)", 30, 180, 60
    )
    st.info(
        f"The {slow_days}-day threshold is configured, but real slow-moving "
        "alerts need product-level sales history. No-sales data is not "
        "available in this prototype."
    )

    heading("🛠️ Report Damaged Electronics")

    with st.form("damage_form", clear_on_submit=True):
        damaged_product = st.selectbox(
            "Product",
            el["Product"].tolist(),
            key="damage_product"
        )
        damaged_qty = st.number_input(
            "Damaged quantity", min_value=1, value=1
        )
        damage_reason = st.selectbox(
            "Damage type",
            ["Physical damage", "Not working", "Packaging damage", "Other"]
        )
        damage_notes = st.text_area("Additional notes")

        if st.form_submit_button("Submit Damage Report"):
            st.session_state.damage_reports.append({
                "Date": str(date.today()),
                "Product": damaged_product,
                "Quantity": int(damaged_qty),
                "Reason": damage_reason,
                "Notes": damage_notes
            })
            log_action(f"Damage report submitted for {damaged_product}")
            st.success("Damage report recorded in this session.")

    if st.session_state.damage_reports:
        st.dataframe(
            pd.DataFrame(st.session_state.damage_reports),
            use_container_width=True,
            hide_index=True
        )


# =========================================================
# FOOD MODULE
# =========================================================
elif page == "Food Module":
    st.title("🥫 Food Inventory")
    st.caption("Batch tracking, expiry, FEFO and wastage monitoring.")

    fd = prepare_inventory()
    fd = fd[fd["Category"] == "Food"].copy()

    c1, c2, c3 = st.columns(3)

    with c1:
        metric_card("Food Product Types", str(len(fd)),
                    "Types of food products")

    with c2:
        metric_card("Food Units", f"{int(fd['Stock'].sum())}",
                    "Current recorded stock")

    with c3:
        metric_card("Near-Expiry Products", str(
            sum(
                1 for value in fd["Expiry Date"]
                if get_expiry_date(value) is not None
                and (get_expiry_date(value) - date.today()).days <= 7
            )
        ), "Within 7 days or already expired")

    heading("📦 Batch & Expiry Tracking")

    food_table = fd[
        ["Product ID", "Product", "Batch", "Stock", "Expiry Date", "Warehouse"]
    ].copy()

    st.dataframe(food_table, use_container_width=True, hide_index=True)

    heading("🚚 FEFO Dispatch Priority")
    st.caption("First Expired, First Out: earliest-expiring eligible batch first.")

    fefo = fd.copy()
    fefo["Expiry Date"] = fefo["Expiry Date"].apply(get_expiry_date)
    fefo = fefo[fefo["Expiry Date"].notna()]
    fefo = fefo.sort_values("Expiry Date")

    if not fefo.empty:
        st.dataframe(
            fefo[["Product", "Batch", "Stock", "Expiry Date", "Warehouse"]],
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No batches with expiry dates are available.")

    heading("🏷️ Smart Discount Suggestions")

    discount_rate = st.slider(
        "Illustrative discount (%)", 5, 50, 20
    )

    for _, row in fefo.iterrows():
        days = (row["Expiry Date"] - date.today()).days

        if 0 <= days <= 7:
            discounted_price = float(row["Price"]) * (1 - discount_rate / 100)
            st.warning(
                f"{row['Product']} — expires in {days} days. "
                f"Illustrative price: ₹{row['Price']:.2f} → "
                f"₹{discounted_price:.2f}."
            )
        elif days < 0:
            st.error(
                f"{row['Product']} — batch {row['Batch']} has expired. "
                "Flag it for review; do not recommend selling it."
            )

    heading("🗑️ Food Wastage Risk")

    risk = []
    for _, row in fefo.iterrows():
        days = (row["Expiry Date"] - date.today()).days
        if days <= 14:
            risk.append({
                "Product": row["Product"],
                "Batch": row["Batch"],
                "Stock at Risk": row["Stock"],
                "Days Until Expiry": days,
                "Action": (
                    "Expired — review and isolate"
                    if days < 0
                    else "Prioritize FEFO and review discount"
                )
            })

    if risk:
        st.dataframe(pd.DataFrame(risk), use_container_width=True,
                     hide_index=True)
    else:
        st.success("No near-expiry food batches identified.")

    heading("🌡️ Storage Temperature Monitoring")

    st.info(
        "Temperature values are illustrative sample readings, not live sensor "
        "data. Safe limits depend on the food type and storage requirements."
    )

    for _, row in fd.iterrows():
        if row["Temperature"] is not None and not pd.isna(row["Temperature"]):
            st.write(
                f"**{row['Product']}** — {row['Temperature']}°C "
                "(sample reading; threshold not yet configured)"
            )


# =========================================================
# WAREHOUSE OPERATIONS
# =========================================================
elif page == "Warehouse Operations":
    st.title("🏭 Warehouse Operations")

    warehouse_data = df.groupby(
        "Warehouse", as_index=False
    ).agg(
        Product_Types=("Product ID", "count"),
        Units=("Stock", "sum"),
        Stock_Value=("Stock Value", "sum")
    )

    st.dataframe(warehouse_data, use_container_width=True, hide_index=True)

    heading("📊 Warehouse Stock Comparison")

    fig = px.bar(
        warehouse_data,
        x="Warehouse",
        y="Units",
        color="Warehouse",
        text="Units",
        title="Total Stock by Warehouse"
    )
    fig.update_layout(
        plot_bgcolor="white",
        paper_bgcolor="white"
    )
    st.plotly_chart(fig, use_container_width=True)

    heading("🔀 Transfer Planning")

    transfer_product = st.selectbox(
        "Product to transfer",
        st.session_state.inventory["Product"].tolist()
    )
    transfer_from = st.selectbox(
        "From",
        ["Warehouse A", "Warehouse B"],
        key="transfer_from"
    )
    transfer_to = (
        "Warehouse B" if transfer_from == "Warehouse A"
        else "Warehouse A"
    )
    st.write(f"Destination: **{transfer_to}**")

    transfer_qty = st.number_input(
        "Quantity to transfer", min_value=1, value=1
    )

    if st.button("Check Transfer"):
        product_row = st.session_state.inventory[
            st.session_state.inventory["Product"] == transfer_product
        ].iloc[0]

        if product_row["Warehouse"] != transfer_from:
            st.error(
                "The selected product's current warehouse does not match "
                "the selected source in this simplified prototype."
            )
        elif transfer_qty > int(product_row["Stock"]):
            st.error("Insufficient stock for this transfer.")
        else:
            st.success(
                f"Transfer can be planned for {transfer_qty} units of "
                f"{transfer_product} from {transfer_from} to {transfer_to}. "
                "No stock has been moved yet."
            )

# =========================================================
# BUY VS. TRANSFER DECISION
# =========================================================
elif page == "Buy vs. Transfer Decision":

    st.title("🔄 Buy vs. Transfer Decision Engine")

    st.caption(
        "Compare purchasing from a supplier with transferring "
        "stock from another warehouse."
    )

    live_df = prepare_inventory()

    if live_df.empty:
        st.warning("Add products to your inventory first.")

    else:
        product_name = st.selectbox(
            "Select product",
            live_df["Product"].dropna().unique().tolist()
        )


        product_rows = live_df[
            live_df["Product"] == product_name
        ]

        warehouses = product_rows["Warehouse"].dropna().unique().tolist()

        if not warehouses:
            st.warning("No warehouse is assigned to this product.")
            st.stop()

        current_warehouse = st.selectbox(
            "Select warehouse that needs stock",
            warehouses
        )

        destination_rows = product_rows[
            product_rows["Warehouse"] == current_warehouse
        ]

        destination_row = destination_rows.iloc[0]

        destination_product_id = destination_row["Product ID"]
        current_stock = int(destination_row["Stock"])
        reorder_level = int(destination_row["Reorder Level"])
        unit_price = float(destination_row["Price"])

        st.write(f"**Destination warehouse:** {current_warehouse}")
        st.write(f"**Current stock:** {current_stock}")
        st.write(f"**Reorder level:** {reorder_level}")
        st.write(f"**Recorded unit price:** ₹{unit_price:,.2f}")

        required_qty = st.number_input(
            "Quantity required",
            min_value=1,
            value=max(1, reorder_level - current_stock)
        )

        st.subheader("Estimated replenishment details")

        purchase_cost = st.number_input(
            "Purchase cost per unit (₹)",
            min_value=0.0,
            value=unit_price
        )

        transfer_cost = st.number_input(
            "Transfer cost per unit (₹)",
            min_value=0.0,
            value=5.0
        )

        purchase_days = st.number_input(
            "Purchase delivery time (days)",
            min_value=0,
            value=5
        )

        transfer_days = st.number_input(
            "Transfer time (days)",
            min_value=0,
            value=2
        )

        source_stock = product_rows[
            product_rows["Warehouse"] != current_warehouse
        ]

        if source_stock.empty:
            source_product_id = None
            available_transfer_stock = 0

            st.info(
                "No matching product record exists in another warehouse."
            )

        else:
            source_quantity = int(source_stock["Stock"].sum())
            source_reorder_level = int(
                source_stock["Reorder Level"].sum()
            )

            available_transfer_stock = max(
                0,
                source_quantity - source_reorder_level
            )

            source_product_id = source_stock.iloc[0]["Product ID"]

            source_warehouse = source_stock.iloc[0]["Warehouse"]
            st.metric(
                "Transferable surplus in " + str(source_warehouse),
                available_transfer_stock
            )

        if st.button("Compare Buy vs. Transfer", type="primary"):

            try:
                result = compare_replenishment_options(
                    quantity=int(required_qty),
                    purchase_cost_per_unit=float(purchase_cost),
                    transfer_cost_per_unit=float(transfer_cost),
                    purchase_days=int(purchase_days),
                    transfer_days=int(transfer_days),
                    available_transfer_stock=int(
                        available_transfer_stock
                    ),
                )

                st.subheader("Decision result")

                st.success(
                    f"Recommendation: {result['recommendation']}"
                )

                st.write(result["reason"])

                col1, col2 = st.columns(2)

                col1.metric(
                    "Estimated total cost",
                    f"₹{result['estimated_cost']:,.2f}"
                )

                col2.metric(
                    "Estimated delivery time",
                    f"{result['estimated_days']} days"
                )

                # Calculate savings compared with buying everything
                buy_option = next(
                    (
                        option
                        for option in result.get(
                            "options_compared", []
                        )
                        if option["recommendation"] == "BUY"
                    ),
                    None
                )

                if buy_option is not None:
                    savings = (
                        buy_option["estimated_cost"]
                        - result["estimated_cost"]
                    )

                    if savings > 0:
                        st.success(
                            f"💰 Estimated savings: ₹{savings:,.2f} "
                            "compared with buying everything."
                        )

                    elif savings == 0:
                        st.info(
                            "No cost savings compared with buying everything."
                        )

                    else:
                        st.warning(
                            f"The recommended option costs "
                            f"₹{abs(savings):,.2f} more than buying everything."
                        )

                # Compare all available options
                st.subheader("Compare available options")

                comparison_rows = []

                for option in result.get("options_compared", []):
                    comparison_rows.append({
                        "Option": option["recommendation"],
                        "Estimated Cost (₹)": option["estimated_cost"],
                        "Estimated Days": option["estimated_days"],
                        "Transfer Units": option["transfer_quantity"],
                        "Purchase Units": option["purchase_quantity"],
                    })

                if comparison_rows:
                    st.dataframe(
                        comparison_rows,
                        use_container_width=True,
                        hide_index=True
                    )

                else:
                    st.info(
                        "The recommendation was calculated successfully, "
                        "but detailed option comparisons are not available "
                        "from the current decision engine."
                    )

                st.info(
                    "This is a planning recommendation based on the "
                    "values entered. It does not reserve stock, place "
                    "a purchase order, or move inventory."
                )

            except (ValueError, KeyError, TypeError) as error:
                st.error(
                    f"Could not calculate recommendation: {error}"
                )

        # -----------------------------------------------------
        # EXECUTE A REAL WAREHOUSE TRANSFER
        # -----------------------------------------------------
        st.divider()
        st.subheader("Execute warehouse transfer")
        st.caption(
            "This action updates the database. Use a small test quantity first."
        )

        max_transfer = int(available_transfer_stock)
        transfer_quantity_to_execute = st.number_input(
            "Units to transfer",
            min_value=1,
            max_value=max(1, max_transfer),
            value=1,
            step=1,
            disabled=(source_product_id is None or max_transfer <= 0),
            key="execute_transfer_quantity"
        )

        confirm_transfer = st.checkbox(
            "I confirm that I want to update inventory for this transfer.",
            key="confirm_execute_transfer"
        )

        if st.button(
            "Execute Transfer",
            type="primary",
            disabled=(
                not confirm_transfer
                or source_product_id is None
                or max_transfer <= 0
                or int(transfer_quantity_to_execute) > max_transfer
            ),
            key="execute_transfer_button"
        ):
            try:
                transfer_stock(
                    source_product_id=source_product_id,
                    destination_product_id=destination_product_id,
                    quantity=int(transfer_quantity_to_execute)
                )

                audit_username = st.session_state.get("username", "Demo Admin")
                add_audit_log(
                    audit_username,
                    f"Transferred {int(transfer_quantity_to_execute)} units of "
                    f"{product_name} from {source_warehouse} to {current_warehouse}"
                )

                st.success(
                    f"Transfer completed: {int(transfer_quantity_to_execute)} units "
                    f"of {product_name} moved from {source_warehouse} "
                    f"to {current_warehouse}."
                )
                st.rerun()

            except (ValueError, KeyError, TypeError) as error:
                st.error(f"Transfer failed: {error}")

# =========================================================
# AI INVENTORY CO-PILOT
# =========================================================
elif page == "AI Inventory Co-Pilot":
    st.title("🤖 AI Inventory Co-Pilot")
    st.caption("Ask questions about the current demo inventory.")

    st.info(
        "This first version uses local rule-based responses. It does not "
        "connect to an external AI model."
    )

    prompt = st.chat_input("Ask: Which products need restocking?")

    if prompt:
        st.session_state.chat_history.append({
            "role": "user",
            "content": prompt
        })

        query = prompt.lower()
        live_df = prepare_inventory()

        if any(word in query for word in ["restock", "low stock", "shortage"]):
            subset = live_df[
                live_df["Stock"] <= live_df["Reorder Level"]
            ]
            if subset.empty:
                answer = "No products are currently at or below reorder level."
            else:
                names = ", ".join(subset["Product"].tolist())
                answer = f"Review these products for restocking: {names}."

        elif any(word in query for word in ["expir", "expiry", "fefo"]):
            answer = (
                "Open the Food Module to review expiry dates, batch priority, "
                "and near-expiry discount suggestions."
            )

        elif any(word in query for word in ["warranty", "serial", "electronics"]):
            answer = (
                "Open the Electronics Module to review serial numbers, "
                "warranty dates, and damage reports."
            )

        elif any(word in query for word in ["value", "worth", "inventory"]):
            answer = (
                f"The estimated total inventory value in this demo is "
                f"₹{live_df['Stock Value'].sum():,.2f}."
            )

        else:
            answer = (
                "Try asking about low stock, restocking, expiry, FEFO, "
                "warranty, electronics, or total inventory value."
            )

        st.session_state.chat_history.append({
            "role": "assistant",
            "content": answer
        })

    for message in st.session_state.chat_history:
        with st.chat_message(message["role"]):
            st.write(message["content"])


# =========================================================
# REPORTS & ANALYTICS
# =========================================================
elif page == "Reports & Analytics":
    st.title("📊 Reports & Analytics")

    report_df = prepare_inventory()

    heading("Category Summary")

    summary = report_df.groupby(
        "Category", as_index=False
    ).agg(
        Product_Types=("Product ID", "count"),
        Total_Units=("Stock", "sum"),
        Total_Value=("Stock Value", "sum")
    )

    st.dataframe(summary, use_container_width=True, hide_index=True)

    heading("📉 Product Stock Value")

    fig = px.bar(
        report_df,
        x="Product",
        y="Stock Value",
        color="Category",
        title="Estimated Stock Value by Product"
    )
    fig.update_layout(
        xaxis_tickangle=-35,
        plot_bgcolor="white",
        paper_bgcolor="white"
    )
    st.plotly_chart(fig, use_container_width=True)

    csv = report_df.to_csv(index=False).encode("utf-8")

    st.download_button(
        "⬇️ Download Inventory Report (CSV)",
        data=csv,
        file_name="smart_warehouse_inventory.csv",
        mime="text/csv"
    )


# =========================================================
# ADMIN & AUDIT
# =========================================================
elif page == "Admin & Audit":
    st.title("🔐 Admin & Audit Centre")

    st.warning(
        "This is a prototype, not a secure authentication system. "
        "Role-based access and persistent audit storage still need to be built."
    )

    heading("👤 Demo Workspace")

    username = st.text_input(
        "Demo user name",
        value=st.session_state.get("username", "Demo Admin")
    )

    if st.button("Set Demo User"):
        st.session_state.username = username.strip() or "Demo Admin"
        log_action("Changed demo username")
        st.success("Demo username updated.")

    heading("🧾 Audit Trail")

    if st.session_state.audit_logs:
        st.dataframe(
            pd.DataFrame(st.session_state.audit_logs),
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info(
            "No actions recorded yet. Add a product, update stock, or submit "
            "a damage report to create demo audit entries."
        )

    heading("🛠️ Damage Reports")

    if st.session_state.damage_reports:
        st.dataframe(
            pd.DataFrame(st.session_state.damage_reports),
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No damage reports have been submitted.")


# =========================================================
# DEMAND FORECASTING
# =========================================================
elif page == "Demand Forecasting":
    st.title("📈 AI Demand Forecasting")
    st.caption("Forecast expected demand from demand observations you provide.")
    st.info(
        "The current database does not store sales history yet. This page "
        "does not invent forecasts: enter real historical daily demand "
        "observations for a product to calculate a forecast."
    )

    engine_products = df.rename(columns={
        "Product ID": "product_id", "Product": "product",
        "Category": "category", "Warehouse": "warehouse",
        "Stock": "stock", "Reorder Level": "reorder_level",
        "Price": "price", "Expiry Date": "expiry_date",
        "Serial Number": "serial_number", "Warranty End": "warranty_end",
        "Batch": "batch", "Temperature": "temperature", "Status": "status"
    }).to_dict("records")

    forecast_days = st.slider("Forecast period (days)", 7, 90, 30, 1)
    forecast_product_name = st.selectbox(
        "Product to forecast", df["Product"].tolist(), key="forecast_product"
    )
    forecast_row = df[df["Product"] == forecast_product_name].iloc[0]
    st.write(
        f"Current stock: **{int(forecast_row['Stock'])}** units · "
        f"Reorder level: **{int(forecast_row['Reorder Level'])}**"
    )
    observations_text = st.text_input(
        "Historical daily demand quantities (comma-separated)",
        placeholder="Example: 2, 3, 1, 4, 2"
    )
    if st.button("Generate Forecast", type="primary"):
        try:
            observations = [
                float(value.strip()) for value in observations_text.split(",")
                if value.strip()
            ]
            if not observations:
                st.warning("Enter at least one historical daily demand observation.")
            elif any(value < 0 for value in observations):
                st.error("Demand observations cannot be negative.")
            else:
                selected_product = engine_products[
                    engine_products.index(next(
                        product for product in engine_products
                        if product["product"] == forecast_product_name
                    ))
                ]
                forecast = forecast_inventory(
                    [selected_product],
                    demand_history={selected_product["product_id"]: observations},
                    forecast_days=forecast_days
                )
                forecast_df = pd.DataFrame(forecast)
                st.dataframe(forecast_df, use_container_width=True, hide_index=True)
                st.caption("Forecast uses the observations entered above; it is a simple average-demand estimate, not a trained machine-learning model.")
        except ValueError:
            st.error("Enter valid numeric quantities separated by commas, for example: 2, 3, 1, 4.")

    st.divider()
    heading("Forecast status for current inventory")
    no_history_forecasts = pd.DataFrame(forecast_inventory(engine_products, {}, forecast_days))
    st.dataframe(no_history_forecasts, use_container_width=True, hide_index=True)

# =========================================================
# SMART REORDER RECOMMENDATIONS
# =========================================================
elif page == "Smart Reorder Recommendations":
    st.title("🛒 Smart Reorder Recommendations")
    st.caption("Suggested replenishment quantities based on stock thresholds and optional demand history.")
    st.info(
        "No historical sales table is connected yet. Without demand history, "
        "the engine safely falls back to each product's configured reorder level."
    )

    engine_products = df.rename(columns={
        "Product ID": "product_id", "Product": "product",
        "Category": "category", "Warehouse": "warehouse",
        "Stock": "stock", "Reorder Level": "reorder_level",
        "Price": "price", "Expiry Date": "expiry_date",
        "Serial Number": "serial_number", "Warranty End": "warranty_end",
        "Batch": "batch", "Temperature": "temperature", "Status": "status"
    }).to_dict("records")

    c1, c2 = st.columns(2)
    with c1:
        lead_time = st.number_input("Supplier lead time (days)", min_value=0, max_value=365, value=7)
    with c2:
        safety_days = st.number_input("Safety stock coverage (days)", min_value=0, max_value=365, value=3)

    recommendations = pd.DataFrame(recommend_inventory_reorders(
        engine_products, demand_history={}, lead_time_days=int(lead_time),
        safety_stock_days=int(safety_days)
    ))
    if not recommendations.empty:
        st.metric("Products needing replenishment", int((recommendations["Recommended Quantity"] > 0).sum()))
        st.dataframe(
            recommendations.sort_values(
                ["Recommended Quantity", "Current Stock"], ascending=[False, True]
            ),
            use_container_width=True, hide_index=True
        )
        csv_reorders = recommendations.to_csv(index=False).encode("utf-8")
        st.download_button(
            "⬇️ Download reorder recommendations (CSV)",
            data=csv_reorders, file_name="smartstock_reorder_recommendations.csv",
            mime="text/csv"
        )
    else:
        st.info("No inventory products are available to assess.")

# =========================================================
# EXPIRY AND INVENTORY RISK
# =========================================================
# ---------- Expiry & Inventory Risk ----------
elif page == "Expiry & Inventory Risk":
    st.title("Expiry & Inventory Risk")

    st.caption(
        "Identify expired products, approaching expiry dates, "
        "low stock, and potential excess stock."
    )

    risk_products = get_products()

    if not risk_products:
        st.info("No inventory products found.")

    else:
        expiry_warning_days = st.slider(
            "Expiry warning window (days)",
            min_value=1,
            max_value=180,
            value=30
        )

        excess_stock_multiplier = st.slider(
            "Excess stock threshold multiplier",
            min_value=1,
            max_value=10,
            value=3
        )

        # Assess inventory risks
        risk_results = assess_inventory_risks(
            risk_products,
            expiry_warning_days=expiry_warning_days,
            excess_stock_multiplier=excess_stock_multiplier
        )

        # Convert results into a DataFrame
        risk_df = pd.DataFrame(risk_results)

        # Calculate risk metrics
        attention_count = (
            risk_df["Overall Risk"] == "Attention Required"
        ).sum()

        expired_count = (
            risk_df["Expiry Risk"] == "Expired"
        ).sum()

        low_stock_count = risk_df["Stock Risk"].isin(
            ["Low Stock", "Out of Stock"]
        ).sum()

        excess_count = (
            risk_df["Excess Stock Risk"]
            == "Potential Excess Stock"
        ).sum()

        # Display metrics
        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "Products Requiring Attention",
            int(attention_count)
        )

        col2.metric(
            "Expired Products",
            int(expired_count)
        )

        col3.metric(
            "Low / Out of Stock",
            int(low_stock_count)
        )

        col4.metric(
            "Potential Excess Stock",
            int(excess_count)
        )

        # Display risk table
        st.subheader("Inventory Risk Details")

        st.dataframe(
            risk_df,
            use_container_width=True
        )

        # Download CSV report
        st.download_button(
            label="Download Risk Report (CSV)",
            data=risk_df.to_csv(index=False).encode("utf-8"),
            file_name="smartstock_inventory_risk_report.csv",
            mime="text/csv"
        )
# =========================================================
# FOOTER
# =========================================================
st.divider()

st.caption(
    "SmartStock AI • Smart Warehouse Management System • "
    "Educational prototype using sample data"
)
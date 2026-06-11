import streamlit as st
import pandas as pd
import time
import random
import json
import requests
from datetime import datetime

# ─── Page Config ────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="PricePilot AI",
    page_icon="🛒",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Custom CSS ─────────────────────────────────────────────────────────────
st.markdown("""
<style>
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Space+Grotesk:wght@500;700&display=swap');

  html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

  .main { background: #0d0f14; }

  .hero-title {
    font-family: 'Space Grotesk', sans-serif;
    font-size: 2.6rem; font-weight: 700;
    background: linear-gradient(135deg, #00d4ff 0%, #7b5ea7 60%, #ff6b35 100%);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    line-height: 1.15; margin-bottom: 0.2rem;
  }
  .hero-sub { color: #8b92a5; font-size: 1rem; margin-bottom: 1.5rem; }

  .metric-card {
    background: #161a24; border: 1px solid #1e2535;
    border-radius: 14px; padding: 1.2rem 1.4rem;
    text-align: center; transition: border-color .2s;
  }
  .metric-card:hover { border-color: #00d4ff44; }
  .metric-val {
    font-family: 'Space Grotesk', sans-serif;
    font-size: 2rem; font-weight: 700; color: #f0f2f5;
  }
  .metric-label { font-size: 0.78rem; color: #6b7280; text-transform: uppercase; letter-spacing: .06em; margin-top: .2rem; }
  .metric-delta-pos { font-size: 0.82rem; color: #22c55e; margin-top: .15rem; }
  .metric-delta-neg { font-size: 0.82rem; color: #ef4444; margin-top: .15rem; }

  .store-card {
    background: #161a24; border: 1px solid #1e2535;
    border-radius: 12px; padding: 1rem 1.2rem; margin-bottom: .75rem;
    display: flex; align-items: center; justify-content: space-between;
  }
  .store-name { font-weight: 600; color: #e2e8f0; font-size: .95rem; }
  .store-price { font-family: 'Space Grotesk', sans-serif; font-size: 1.3rem; font-weight: 700; }
  .price-best  { color: #22c55e; }
  .price-mid   { color: #f59e0b; }
  .price-worst { color: #ef4444; }

  .badge {
    display: inline-block; padding: .15rem .55rem;
    border-radius: 999px; font-size: .72rem; font-weight: 600; letter-spacing: .03em;
  }
  .badge-green  { background: #052e16; color: #22c55e; border: 1px solid #16a34a44; }
  .badge-yellow { background: #2d1f00; color: #f59e0b; border: 1px solid #d97706; }
  .badge-red    { background: #2d0a0a; color: #ef4444; border: 1px solid #dc264444; }

  .ai-box {
    background: linear-gradient(135deg, #0f172a 0%, #1a1040 100%);
    border: 1px solid #3730a3; border-radius: 14px; padding: 1.4rem 1.6rem;
  }
  .ai-box h4 { color: #818cf8; font-size: .85rem; text-transform: uppercase; letter-spacing: .08em; margin-bottom: .6rem; }
  .ai-body { color: #c7d2fe; font-size: .95rem; line-height: 1.7; }

  .section-title {
    font-family: 'Space Grotesk', sans-serif;
    font-size: 1.05rem; font-weight: 600; color: #94a3b8;
    text-transform: uppercase; letter-spacing: .1em;
    border-bottom: 1px solid #1e2535; padding-bottom: .5rem; margin-bottom: 1rem;
  }

  div[data-testid="stButton"] > button {
    background: linear-gradient(135deg, #00d4ff22, #7b5ea722);
    border: 1px solid #00d4ff55; color: #00d4ff;
    border-radius: 10px; font-weight: 600;
    transition: all .2s;
  }
  div[data-testid="stButton"] > button:hover {
    background: linear-gradient(135deg, #00d4ff33, #7b5ea733);
    border-color: #00d4ff; box-shadow: 0 0 18px #00d4ff22;
  }

  .progress-label { font-size: .82rem; color: #6b7280; margin-bottom: .3rem; }
</style>
""", unsafe_allow_html=True)

# ─── Mock Data Layer ─────────────────────────────────────────────────────────
STORE_DATA = {
    "Amazon": {"emoji": "📦", "base_discount": 0.85, "shipping": 0, "delivery": "1-2 days"},
    "Flipkart": {"emoji": "🛍️", "base_discount": 0.82, "shipping": 40, "delivery": "2-3 days"},
    "Meesho": {"emoji": "🌸", "base_discount": 0.78, "shipping": 0, "delivery": "4-6 days"},
    "Snapdeal": {"emoji": "💫", "base_discount": 0.80, "shipping": 49, "delivery": "3-5 days"},
    "Croma": {"emoji": "🔌", "base_discount": 0.92, "shipping": 0, "delivery": "Same day"},
    "Reliance Digital": {"emoji": "💡", "base_discount": 0.90, "shipping": 99, "delivery": "2-4 days"},
}

PRODUCT_CATALOG = {
    "iPhone 15": {"mrp": 79999, "category": "Smartphones"},
    "Samsung Galaxy S24": {"mrp": 74999, "category": "Smartphones"},
    "OnePlus 12": {"mrp": 64999, "category": "Smartphones"},
    "Sony WH-1000XM5": {"mrp": 29990, "category": "Headphones"},
    "Apple AirPods Pro": {"mrp": 24900, "category": "Headphones"},
    "Dell XPS 15": {"mrp": 149999, "category": "Laptops"},
    "MacBook Air M3": {"mrp": 114900, "category": "Laptops"},
    "iPad Air": {"mrp": 59900, "category": "Tablets"},
    "PlayStation 5": {"mrp": 54990, "category": "Gaming"},
    "Nike Air Max 270": {"mrp": 12995, "category": "Footwear"},
}

def simulate_scrape(product_name: str) -> list[dict]:
    """Simulate scraping prices from multiple stores."""
    product_info = PRODUCT_CATALOG.get(product_name, {"mrp": 50000, "category": "General"})
    mrp = product_info["mrp"]
    results = []
    random.seed(hash(product_name) % 10000)  # Deterministic per product

    for store, info in STORE_DATA.items():
        # Simulate realistic price variance
        variance = random.uniform(-0.05, 0.06)
        price = int(mrp * (info["base_discount"] + variance) / 10) * 10
        in_stock = random.random() > 0.15
        rating = round(random.uniform(3.8, 4.8), 1)
        reviews = random.randint(120, 45000)

        results.append({
            "store": store,
            "emoji": info["emoji"],
            "price": price,
            "mrp": mrp,
            "shipping": info["shipping"],
            "total_price": price + info["shipping"],
            "delivery": info["delivery"],
            "in_stock": in_stock,
            "rating": rating,
            "reviews": reviews,
            "discount_pct": round((1 - price / mrp) * 100, 1),
        })

    # Only return in-stock items, sorted by total price
    results = [r for r in results if r["in_stock"]]
    results.sort(key=lambda x: x["total_price"])
    return results

def get_ai_recommendation(product: str, results: list[dict], api_key: str = None) -> str:
    """Call Anthropic API for buying recommendation."""
    if not results:
        return "No results found to analyze."

    summary = "\n".join([
        f"- {r['store']}: ₹{r['total_price']:,} (base ₹{r['price']:,} + ₹{r['shipping']} shipping), "
        f"{r['delivery']} delivery, {r['rating']}★ ({r['reviews']:,} reviews), {r['discount_pct']}% off MRP"
        for r in results
    ])

    prompt = f"""You are PricePilot AI, a smart shopping advisor for Indian consumers.

Product: {product}
MRP: ₹{results[0]['mrp']:,}

Live price comparison:
{summary}

Give a concise, helpful buying recommendation (3-4 sentences). Cover:
1. Which store offers the best deal and why
2. Whether now is a good time to buy or wait
3. One smart tip (e.g., use a credit card cashback, check for combo deals, warranty advice)

Be direct, practical and use ₹ for prices."""

    if api_key:
        try:
            response = requests.post(
                "https://api.anthropic.com/v1/messages",
                headers={
                    "x-api-key": api_key,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                },
                json={
                    "model": "claude-sonnet-4-20250514",
                    "max_tokens": 300,
                    "messages": [{"role": "user", "content": prompt}],
                },
                timeout=20,
            )
            if response.status_code == 200:
                return response.json()["content"][0]["text"]
            else:
                return _fallback_recommendation(product, results)
        except Exception:
            return _fallback_recommendation(product, results)
    else:
        return _fallback_recommendation(product, results)

def _fallback_recommendation(product: str, results: list[dict]) -> str:
    best = results[0]
    worst = results[-1]
    savings = worst["total_price"] - best["total_price"]
    return (
        f"**{best['store']}** offers the best deal at ₹{best['total_price']:,} — saving you ₹{savings:,} "
        f"compared to the priciest option. The {best['delivery']} delivery is a bonus. "
        f"With a {best['discount_pct']}% discount off MRP and {best['rating']}★ ratings, this is a strong pick. "
        f"💡 Tip: Pay with an HDFC or SBI credit card for an extra 5-10% instant discount or no-cost EMI."
    )

# ─── Sidebar ─────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style='text-align:center; padding: 1rem 0 1.5rem;'>
      <div style='font-size:2.5rem'>🛒</div>
      <div style='font-family:Space Grotesk,sans-serif; font-size:1.3rem; font-weight:700;
                  background:linear-gradient(135deg,#00d4ff,#7b5ea7);
                  -webkit-background-clip:text; -webkit-text-fill-color:transparent;'>
        PricePilot AI
      </div>
      <div style='color:#4b5563; font-size:.78rem; margin-top:.2rem;'>Smart Price Intelligence</div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("#### 🔍 Search Product")
    search_mode = st.radio("Input mode", ["Select from catalog", "Type product name"], label_visibility="collapsed")

    if search_mode == "Select from catalog":
        product_query = st.selectbox("Choose product", list(PRODUCT_CATALOG.keys()))
    else:
        product_query = st.text_input("Product name", placeholder="e.g. Realme Narzo 60")

    st.markdown("---")
    st.markdown("#### ⚙️ Settings")
    show_ai = st.toggle("AI Recommendations", value=True)
    api_key = None
    if show_ai:
        api_key = st.text_input("Anthropic API Key (optional)", type="password",
                                help="Leave blank for demo recommendations")

    st.markdown("---")
    st.markdown("#### 🏪 Stores Monitored")
    for store, info in STORE_DATA.items():
        st.markdown(f"{info['emoji']} {store}")

    st.markdown("---")
    st.caption("Demo v1.0 · PricePilot AI · Data is simulated")

# ─── Main Area ───────────────────────────────────────────────────────────────
col_h1, col_h2 = st.columns([3, 1])
with col_h1:
    st.markdown('<div class="hero-title">PricePilot AI 🛒</div>', unsafe_allow_html=True)
    st.markdown('<div class="hero-sub">Real-time price comparison · AI buying recommendations · 6 stores tracked</div>', unsafe_allow_html=True)

with col_h2:
    st.markdown("<br>", unsafe_allow_html=True)
    search_btn = st.button("🔍  Compare Prices", use_container_width=True)

st.markdown("---")

# ─── Search & Results ────────────────────────────────────────────────────────
if search_btn or "results" in st.session_state:

    if search_btn:
        if not product_query or not product_query.strip():
            st.warning("Please enter or select a product first.")
            st.stop()

        with st.status("🤖 PricePilot AI is working...", expanded=True) as status:
            st.write(f"🌐 Connecting to 6 e-commerce stores...")
            time.sleep(0.6)
            st.write("📦 Amazon — scraping product page...")
            time.sleep(0.5)
            st.write("🛍️ Flipkart — extracting price data...")
            time.sleep(0.5)
            st.write("🌸 Meesho · 💫 Snapdeal · 🔌 Croma · 💡 Reliance Digital...")
            time.sleep(0.7)
            st.write("🧮 Calculating savings & comparing...")
            time.sleep(0.4)

            results = simulate_scrape(product_query)
            st.session_state["results"] = results
            st.session_state["product"] = product_query

            if show_ai:
                st.write("🤖 Generating AI recommendation...")
                time.sleep(0.3)
                rec = get_ai_recommendation(product_query, results, api_key)
                st.session_state["recommendation"] = rec

            status.update(label="✅ Analysis complete!", state="complete")

    results = st.session_state.get("results", [])
    product_query = st.session_state.get("product", product_query)

    if not results:
        st.error("No results found. All stores show out-of-stock for this product.")
        st.stop()

    best = results[0]
    worst = results[-1]
    mrp = best["mrp"]
    max_savings = worst["total_price"] - best["total_price"]
    avg_price = int(sum(r["total_price"] for r in results) / len(results))

    # ── Top Metrics ──────────────────────────────────────────────────────────
    st.markdown(f'<div class="section-title">📊 {product_query} — Price Intelligence</div>', unsafe_allow_html=True)

    c1, c2, c3, c4, c5 = st.columns(5)
    metrics = [
        (c1, f"₹{best['total_price']:,}", "Best Price", f"↓ {best['discount_pct']}% off MRP", "pos"),
        (c2, f"₹{mrp:,}", "MRP", "Manufacturer price", None),
        (c3, f"₹{max_savings:,}", "Max Savings", f"vs {worst['store']}", "pos"),
        (c4, f"₹{avg_price:,}", "Avg Price", f"Across {len(results)} stores", None),
        (c5, str(len(results)), "Stores Found", "In-stock today", None),
    ]
    for col, val, label, delta, dtype in metrics:
        with col:
            delta_html = ""
            if delta and dtype == "pos":
                delta_html = f'<div class="metric-delta-pos">▲ {delta}</div>'
            elif delta and dtype == "neg":
                delta_html = f'<div class="metric-delta-neg">▼ {delta}</div>'
            elif delta:
                delta_html = f'<div class="metric-label" style="margin-top:.15rem">{delta}</div>'
            st.markdown(f"""
            <div class="metric-card">
              <div class="metric-val">{val}</div>
              <div class="metric-label">{label}</div>
              {delta_html}
            </div>""", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Two-column layout ─────────────────────────────────────────────────────
    left, right = st.columns([1.1, 1], gap="large")

    with left:
        st.markdown('<div class="section-title">🏪 Store Comparison</div>', unsafe_allow_html=True)

        price_range = worst["total_price"] - best["total_price"]
        for i, r in enumerate(results):
            if i == 0:
                badge = '<span class="badge badge-green">BEST DEAL</span>'
                price_cls = "price-best"
            elif i == len(results) - 1:
                badge = '<span class="badge badge-red">PRICIEST</span>'
                price_cls = "price-worst"
            else:
                badge = '<span class="badge badge-yellow">AVERAGE</span>'
                price_cls = "price-mid"

            pct = ((r["total_price"] - best["total_price"]) / max(price_range, 1)) * 100

            st.markdown(f"""
            <div class="store-card">
              <div>
                <div class="store-name">{r['emoji']} {r['store']}  {badge}</div>
                <div style="color:#4b5563; font-size:.78rem; margin-top:.25rem">
                  {r['delivery']} · {r['rating']}★ ({r['reviews']:,} reviews)
                  {'· Free shipping' if r['shipping']==0 else f'· +₹{r["shipping"]} shipping'}
                </div>
              </div>
              <div style="text-align:right">
                <div class="store-price {price_cls}">₹{r['total_price']:,}</div>
                <div style="color:#4b5563; font-size:.75rem; text-decoration:line-through">₹{r['mrp']:,}</div>
              </div>
            </div>
            """, unsafe_allow_html=True)

            # Progress bar showing relative price
            st.markdown(f'<div class="progress-label">vs best deal</div>', unsafe_allow_html=True)
            st.progress(int(pct))

    with right:
        # ── AI Recommendation ─────────────────────────────────────────────────
        if show_ai and "recommendation" in st.session_state:
            st.markdown('<div class="section-title">🤖 AI Recommendation</div>', unsafe_allow_html=True)
            st.markdown(f"""
            <div class="ai-box">
              <h4>✦ PricePilot Analysis</h4>
              <div class="ai-body">{st.session_state['recommendation']}</div>
            </div>
            """, unsafe_allow_html=True)
            st.markdown("<br>", unsafe_allow_html=True)

        # ── Price Breakdown Chart ──────────────────────────────────────────────
        st.markdown('<div class="section-title">📈 Price Chart</div>', unsafe_allow_html=True)
        df = pd.DataFrame(results)[["store", "price", "shipping", "total_price", "discount_pct"]]
        df.columns = ["Store", "Base Price (₹)", "Shipping (₹)", "Total (₹)", "Discount (%)"]
        st.bar_chart(df.set_index("Store")[["Base Price (₹)", "Shipping (₹)"]], color=["#00d4ff", "#7b5ea7"])

        st.markdown("<br>", unsafe_allow_html=True)

        # ── Data Table ────────────────────────────────────────────────────────
        st.markdown('<div class="section-title">📋 Full Data Table</div>', unsafe_allow_html=True)
        display_df = pd.DataFrame(results)[[
            "store", "price", "shipping", "total_price", "discount_pct", "delivery", "rating"
        ]]
        display_df.columns = ["Store", "Price", "Shipping", "Total", "Discount%", "Delivery", "Rating"]
        st.dataframe(display_df, use_container_width=True, hide_index=True)

        # Download button
        csv = display_df.to_csv(index=False)
        st.download_button(
            "⬇️  Download CSV",
            csv,
            file_name=f"pricepilot_{product_query.replace(' ','_')}_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv",
            use_container_width=True,
        )

else:
    # ── Landing State ──────────────────────────────────────────────────────────
    st.markdown("""
    <div style="text-align:center; padding: 4rem 2rem; color: #374151;">
      <div style="font-size:4rem; margin-bottom:1rem">🔍</div>
      <div style="font-family:'Space Grotesk',sans-serif; font-size:1.4rem; font-weight:600; color:#4b5563;">
        Select a product and hit Compare Prices
      </div>
      <div style="color:#6b7280; margin-top:.5rem; font-size:.9rem">
        PricePilot will scan 6 stores, compare deals, and give you an AI-powered recommendation
      </div>
      <br>
      <div style="display:flex; justify-content:center; gap:2rem; flex-wrap:wrap; margin-top:1rem">
        <div style="background:#161a24; border:1px solid #1e2535; border-radius:12px; padding:1rem 1.5rem; min-width:140px">
          <div style="font-size:1.8rem">📦</div>
          <div style="color:#9ca3af; font-size:.82rem; margin-top:.4rem">Amazon</div>
        </div>
        <div style="background:#161a24; border:1px solid #1e2535; border-radius:12px; padding:1rem 1.5rem; min-width:140px">
          <div style="font-size:1.8rem">🛍️</div>
          <div style="color:#9ca3af; font-size:.82rem; margin-top:.4rem">Flipkart</div>
        </div>
        <div style="background:#161a24; border:1px solid #1e2535; border-radius:12px; padding:1rem 1.5rem; min-width:140px">
          <div style="font-size:1.8rem">🌸</div>
          <div style="color:#9ca3af; font-size:.82rem; margin-top:.4rem">Meesho</div>
        </div>
        <div style="background:#161a24; border:1px solid #1e2535; border-radius:12px; padding:1rem 1.5rem; min-width:140px">
          <div style="font-size:1.8rem">🔌</div>
          <div style="color:#9ca3af; font-size:.82rem; margin-top:.4rem">Croma</div>
        </div>
        <div style="background:#161a24; border:1px solid #1e2535; border-radius:12px; padding:1rem 1.5rem; min-width:140px">
          <div style="font-size:1.8rem">💡</div>
          <div style="color:#9ca3af; font-size:.82rem; margin-top:.4rem">Reliance Digital</div>
        </div>
        <div style="background:#161a24; border:1px solid #1e2535; border-radius:12px; padding:1rem 1.5rem; min-width:140px">
          <div style="font-size:1.8rem">💫</div>
          <div style="color:#9ca3af; font-size:.82rem; margin-top:.4rem">Snapdeal</div>
        </div>
      </div>
    </div>
    """, unsafe_allow_html=True)
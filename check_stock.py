"""Check a product page for restocks and send a phone alert via ntfy.

Reads the page's schema.org product data (JSON-LD) to get each size's
availability. Sends one alert when a watched size comes back in stock,
then stays quiet until it sells out and restocks again.
"""
import json
import os
import re
import sys
import urllib.request

PRODUCT_URL = os.environ.get("PRODUCT_URL") or "https://fuentes.store/product/winter-jacket"
# Comma-separated sizes to watch, e.g. "M,L". Empty = any size.
WATCH_SIZES = {s.strip().upper() for s in os.environ.get("WATCH_SIZES", "").split(",") if s.strip()}
NTFY_TOPIC = os.environ.get("NTFY_TOPIC", "")
STATE_FILE = os.environ.get("STATE_FILE", "state.json")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def sizes_in_stock(html):
    """Return (product_name, {size: in_stock_bool})."""
    name, stock = "Product", {}
    for block in re.findall(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', html, re.S):
        try:
            data = json.loads(block)
        except ValueError:
            continue
        nodes = data.get("@graph", [data]) if isinstance(data, dict) else data
        for node in nodes:
            if not isinstance(node, dict):
                continue
            variants = node.get("hasVariant") or ([node] if node.get("@type") == "Product" else [])
            if node.get("name"):
                name = node["name"]
            for v in variants:
                offers = v.get("offers", {})
                offers = offers[0] if isinstance(offers, list) else offers
                avail = str(offers.get("availability", ""))
                size = str(v.get("size") or v.get("sku") or "ONE SIZE").upper()
                stock[size] = avail.endswith(("InStock", "LimitedAvailability", "PreOrder"))
    if not stock:
        raise RuntimeError("No product stock data found on the page - the site layout may have changed.")
    return name, stock


def notify(title, message, click_url):
    if not NTFY_TOPIC:
        print("NTFY_TOPIC not set; would have sent:", title, "|", message)
        return
    req = urllib.request.Request(
        f"https://ntfy.sh/{NTFY_TOPIC}",
        data=message.encode(),
        headers={"Title": title, "Click": click_url, "Priority": "urgent", "Tags": "shopping_cart"},
    )
    urllib.request.urlopen(req, timeout=30).read()
    print("Alert sent:", message)


def main():
    if "--test-alert" in sys.argv:
        notify("Restock tracker test", "If you see this, alerts work.", PRODUCT_URL)
        return
    name, stock = sizes_in_stock(fetch(PRODUCT_URL))
    watched = {s: ok for s, ok in stock.items() if not WATCH_SIZES or s in WATCH_SIZES}
    print(name, "| all sizes:", stock, "| watching:", sorted(WATCH_SIZES) or "any")

    try:
        with open(STATE_FILE) as f:
            alerted = set(json.load(f).get("alerted", []))
    except (OSError, ValueError):
        alerted = set()

    in_stock = {s for s, ok in watched.items() if ok}
    new = in_stock - alerted
    if new:
        sizes = ", ".join(sorted(new))
        notify(f"{name} is back in stock!", f"Size {sizes} available now. Tap to buy.", PRODUCT_URL)

    with open(STATE_FILE, "w") as f:
        # Remember sizes we already alerted on; forget ones that sold out again.
        json.dump({"alerted": sorted(in_stock)}, f)


if __name__ == "__main__":
    main()

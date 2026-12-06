"""
Download the MonAmie product photos into static/products/ so the app shows them
without depending on monamie.kz (useful for the defence, even offline).

Run once:  python3 download_images.py
"""
import os
import sqlite3
import ssl
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "static", "products")
os.makedirs(OUT, exist_ok=True)

con = sqlite3.connect(os.path.join(HERE, "monamie.db"))
rows = con.execute("SELECT product_id, image_url FROM Products WHERE image_url <> ''").fetchall()
try:  # python.org Python on a Mac often has no certificates installed; certifi fixes that
    import certifi
    CTX = ssl.create_default_context(cafile=certifi.where())
except ImportError:
    CTX = ssl.create_default_context()
ok = failed = 0
for pid, url in rows:
    ext = os.path.splitext(url)[1] or ".jpg"
    path = os.path.join(OUT, f"{pid}{ext}")
    if os.path.exists(path):
        ok += 1
        continue
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Referer": "https://www.monamie.kz/"})
        with urllib.request.urlopen(req, timeout=20, context=CTX) as r, open(path, "wb") as f:
            f.write(r.read())
        ok += 1
        print(f"✓ {pid}")
    except Exception as e:
        failed += 1
        print(f"✗ {pid}: {e}")
    time.sleep(0.2)  # be polite to the website
print(f"Done: {ok} photos saved in static/products, {failed} failed.")

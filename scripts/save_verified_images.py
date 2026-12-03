import csv, os, re, subprocess
from pathlib import Path
from urllib.request import Request, urlopen

root = Path("source-images/verified")
root.mkdir(parents=True, exist_ok=True)
with open("data/verified_image_sources.csv", newline="", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))
saved = []
for row in rows:
    sku = re.sub(r"[^0-9A-Za-z_-]", "", row["sku"])
    req = Request(row["image_url"], headers={"User-Agent":"Mozilla/5.0 (compatible; RefGroupProductImageFetcher/1.0)"})
    try:
        with urlopen(req, timeout=40) as response:
            data = response.read()
            ctype = response.headers.get("Content-Type", "")
        if not ctype.startswith("image/") or len(data) < 2000:
            raise ValueError(f"Not a valid image response: {ctype}, {len(data)} bytes")
        ext = ".webp" if "webp" in ctype else ".png" if "png" in ctype else ".jpg"
        path = root / f"{sku}{ext}"
        path.write_bytes(data)
        saved.append((sku, row["product_name"], row["source_url"], str(path)))
        print(f"Saved {path} ({len(data)} bytes)")
    except Exception as e:
        print(f"FAILED {sku}: {e}")
with open(root / "image_sources.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["sku","product_name","source_page","saved_file"]); w.writerows(saved)
if not saved:
    raise SystemExit("No verified images downloaded")
subprocess.run(["git","config","user.name","github-actions[bot]"], check=True)
subprocess.run(["git","config","user.email","41898282+github-actions[bot]@users.noreply.github.com"], check=True)
subprocess.run(["git","add","source-images/verified"], check=True)
subprocess.run(["git","commit","-m","Add verified product images named by SKU"], check=True)
subprocess.run(["git","push"], check=True)
print(f"Committed {len(saved)} verified image(s).")

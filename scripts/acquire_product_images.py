#!/usr/bin/env python3
"""Download candidate product images; exact model and usage rights still require review."""
import csv, html, re, time, urllib.parse, urllib.request, xml.etree.ElementTree as ET
from pathlib import Path
from html.parser import HTMLParser

OUT=Path("source-images/candidates"); OUT.mkdir(parents=True,exist_ok=True)
UA="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36"
class Meta(HTMLParser):
 def __init__(self): super().__init__(); self.m={}; self.in_title=False; self.t=[]
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if tag=="meta":
   k=(a.get("property") or a.get("name") or "").lower()
   if k and a.get("content"): self.m[k]=a["content"]
  if tag=="title": self.in_title=True
 def handle_endtag(self,tag):
  if tag=="title": self.in_title=False
 def handle_data(self,d):
  if self.in_title: self.t.append(d)
def get(url):
 req=urllib.request.Request(url,headers={"User-Agent":UA})
 with urllib.request.urlopen(req,timeout=25) as r: return r.read(),r.headers.get("Content-Type","")
def ids_for(name):
 cpu=re.search(r"Xeon\s+(?:Gold|Platinum|Silver|Bronze)\s+\d{4}[A-Z]?",name,re.I)
 if cpu:return [cpu.group(0)]
 codes=re.findall(r"(?<![A-Z0-9])[A-Z0-9][A-Z0-9/-]{3,}(?![A-Z0-9])",name.upper())
 stop={"FCLGA3647","SAS","SATA","NVME","PCIE","QSFP","SFP","BASE","LFF","SFF","HDD","SSD","UTP","CAT6","2.5","3.5"}
 return [c for c in codes if c not in stop][:4]
def search(q):
 raw,_=get("https://www.bing.com/search?format=rss&q="+urllib.parse.quote(q))
 root=ET.fromstring(raw); out=[]
 for it in root.findall(".//item")[:8]:
  title=html.unescape(it.findtext("title","")); url=it.findtext("link",""); desc=html.unescape(it.findtext("description",""))
  if url.startswith("http"):out.append((title,url,desc))
 return out
def main():
 rows=list(csv.DictReader(open("data/products.csv",encoding="utf-8-sig")))
 log=[]
 for n,row in enumerate(rows,1):
  sku_num=int(row["sku"])
  row["sku"]=str(sku_num).zfill(5 if sku_num < 100000 else 8)
  name=row["product_name"]; ids=ids_for(name)
  rec={**row,"search_query":"","source_page":"","image_url":"","file":"","status":"No candidate","rights_status":"Unverified"}
  if not ids:
   rec["status"]="Manual search required: no unique model identifier";log.append(rec);continue
  q='"'+ids[0]+'" '+name;rec["search_query"]=q
  try:
   for title,page,desc in search(q):
    if not any(i.lower() in (title+" "+desc).lower() for i in ids):continue
    raw,ct=get(page)
    p=Meta();p.feed(raw.decode("utf-8","ignore"))
    page_text=" ".join([title,desc," ".join(p.t),*p.m.values()])
    if not any(i.lower() in page_text.lower() for i in ids):continue
    imgurl=p.m.get("og:image") or p.m.get("twitter:image")
    if not imgurl:continue
    imgurl=urllib.parse.urljoin(page,imgurl); data,ict=get(imgurl)
    if not (ict.startswith("image/") or data[:3]==b"\xff\xd8\xff" or data[:4]==b"\x89PNG" or data[:4]==b"RIFF"):
     continue
    ext=".jpg" if "jpeg" in ict or data[:3]==b"\xff\xd8\xff" else (".png" if "png" in ict else ".webp")
    f=OUT/(row["sku"]+ext);f.write_bytes(data)
    rec.update({"source_page":page,"image_url":imgurl,"file":str(f),"status":"Candidate downloaded; visual verification required"})
    break
   if rec["status"]=="No candidate":rec["status"]="No exact identifier candidate found"
  except Exception as e:rec["status"]="Acquisition error: "+str(e)[:160]
  log.append(rec);print(f"{n}/{len(rows)} {row['sku']}: {rec['status']}",flush=True);time.sleep(1)
 with open("source-images/acquisition_manifest.csv","w",newline="",encoding="utf-8") as f:
  w=csv.DictWriter(f,fieldnames=list(log[0]));w.writeheader();w.writerows(log)
 print("Downloaded",sum(bool(x["file"]) for x in log),"candidate images of",len(rows))
if __name__=="__main__":main()

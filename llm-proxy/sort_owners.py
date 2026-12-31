"""Sort AI-tool domains by type of owner. Usage: python sort_owners.py

1. Universities, public bodies and home labs by name, for all domains.
2. The rest: read the Impressum of a random sample of their public websites.
Only the type and the legal form are kept, never names or addresses of people.
Writes data/owners.csv.
"""
import csv
import html
import json
import random
import re
import ssl
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urljoin, urlparse

DATA = Path(__file__).parent / "data"
SAMPLE, SEED = 400, 1
BULK = {64135, 433629}  # issuers behind mass runs on parked domains, seen in 2026
RESEARCH = re.compile(r"^(uni|tu|th|fh|hs)-(?!dealz|itz|tier|goettin-gen)|^(tum|kit|lmu|mpg|dlr|dlr-pt|desy|dfki|fhg|"
                      r"fraunhofer|gwdg|fz-juelich|rwth-aachen|hu-berlin|fu-berlin|hhu|fau|ovgu|dkfz|dfn|rub|zib)\.de$|hochschule|helmholtz")
PUBLIC = re.compile(r"^bund\.de$|bundesamt|landkreis|^kreis-|^stadt-|^gemeinde|schule\.de$|gymnasium|^bwl?\.de$|^polizei")
HOME = re.compile(r"ddns|dyndns|ipv64|goip|spdns|podno|home64|selfhost|homelab|home-?server|-home\.de|home\.de$|-lab\.de|privat")
PARKED = re.compile(r"domain (steht zum verkauf|is for sale|kaufen|zu verkaufen)|sedo|domain ?parking|hier entsteht|"
                    r"parked|default (web )?page|welcome to nginx|apache2 .{0,20}default|noch keine inhalte|index of /", re.I)
STATE = re.compile(r"k(ö|oe)rperschaft des (ö|oe)ffentlichen rechts|anstalt des (ö|oe)ffentlichen", re.I)
CLUB = re.compile(r"\be\. ?V\.|eingetragener verein|gGmbH|gemeinn(ü|ue)tzig|stiftung", re.I)
FIRM = re.compile(r"\b(?:(?:GmbH|UG|AG|KG|OHG|SE|eG|GbR|PartG|Ltd)\b|e\. ?K\.)")
OTHERS = re.compile(r"hoster|hosting|versicherung|leasing|finance", re.I)  # firms named in passing
TRADER = re.compile(r"USt\.?-?Id|Umsatzsteuer-?Ident|Steuernummer|Einzelunternehm|\bInh(aber|\.)|\bDE ?\d{9}\b", re.I)
HEAD = re.compile(r"Angaben gem|Anbieter|Diensteanbieter|Verantwortlich|Impressum")
TLS = ssl._create_unverified_context()  # many small sites have broken certificates; nothing is sent


def base(name):
    return ".".join(name.lower().split(".")[-2:])


def domains():
    """Each domain with an ordinary certificate: first date seen per tool."""
    out = {}
    for tool in ("openwebui", "ollama"):
        first, issuers = {}, {}
        for path in (DATA / "history").glob(f"{tool}_*.json"):
            for name, date, _, issuer in json.loads(path.read_text()):
                d = base(name)
                first[d] = min(first.get(d, "9"), date[:10])
                issuers.setdefault(d, set()).add(issuer)
        for d, date in first.items():
            if issuers[d] - BULK:
                out.setdefault(d, {})[tool] = date
    return out


def get(url):
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (research; site owner type)"})
    with urllib.request.urlopen(request, timeout=7, context=TLS) as r:
        return r.geturl(), r.read(400_000).decode("utf-8", "replace")


def text(page):
    page = re.sub(r"(?is)<(script|style|noscript).*?</\1>", " ", page)
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", page)).split())


def look(domain):
    """Return (type, evidence) from the public website of a domain."""
    for url in (f"https://{domain}/", f"https://www.{domain}/", f"http://{domain}/"):
        try:
            final, page = get(url)
            break
        except Exception:
            continue
    else:
        return "no website", ""
    if base(urlparse(final).hostname or "") != domain:
        return "redirects elsewhere", ""
    link = re.search(r'(?is)<a[^>]+href=["\']([^"\']*(?:impressum|imprint|legal-notice)[^"\']*)', page)
    words = text(page)
    if not link:
        return ("parked or empty", "") if PARKED.search(words[:3000]) or len(words) < 200 else ("site, no Impressum", "")
    try:
        words = text(get(urljoin(final, html.unescape(link[1])))[1])
    except Exception:
        return "Impressum unreadable", ""
    heads = [m.start() for m in HEAD.finditer(words)]
    # Only the text right after a heading: hosts and Google are named further down.
    near = " ".join(words[h:h + 350] for h in heads[:6]) or words[:700]
    for label, pattern in (("public body", STATE), ("association", CLUB), ("company", FIRM)):
        for m in pattern.finditer(near):
            if label != "company" or not OTHERS.search(near[max(0, m.start() - 40):m.start()]):
                return label, m[0]
    return ("sole trader", "tax number") if TRADER.search(words) else ("private person or unclear", "")


def main():
    found = domains()
    kind = {}
    for d in found:
        for label, pattern in (("research", RESEARCH), ("public body", PUBLIC), ("home user", HOME)):
            if pattern.search(d):
                kind[d] = (label, "name")
                break
    rest = sorted(set(found) - set(kind))
    sample = random.Random(SEED).sample(rest, min(SAMPLE, len(rest)))
    with ThreadPoolExecutor(60) as pool:
        kind.update(zip(sample, pool.map(look, sample)))
    with open(DATA / "owners.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["domain", "openwebui_first", "ollama_first", "type", "evidence", "sampled"])
        for d in sorted(found):
            w.writerow([d, found[d].get("openwebui", ""), found[d].get("ollama", ""),
                        *kind.get(d, ("not checked", "")), int(d in sample)])
    print(len(found), "domains,", len(rest), "without a telling name,", len(sample), "sampled")


if __name__ == "__main__":
    main()

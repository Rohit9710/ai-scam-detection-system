"""Rule-based URL risk analyzer (no ML needed): scores common phishing-link traits."""
import re
from urllib.parse import urlparse

SHORTENERS = {"bit.ly", "tinyurl.com", "t.co", "goo.gl", "is.gd", "cutt.ly", "rb.gy", "shorturl.at", "ow.ly"}
BAD_TLDS = (".xyz", ".top", ".tk", ".ml", ".gq", ".cf", ".click", ".work", ".zip", ".loan")
KEYWORDS = ["verify", "kyc", "secure", "login", "update", "refund", "reward", "claim", "upi", "bank", "otp", "prize", "free"]


def analyze_url(raw: str) -> dict:
    url = raw.strip()
    has_scheme = "://" in url
    p = urlparse(url if has_scheme else "http://" + url)
    host = (p.hostname or "").lower()
    kw_hits = [k for k in KEYWORDS if k in url.lower()]
    checks = [
        ("not_using_https", has_scheme and p.scheme != "https", 20, "does not use HTTPS"),
        ("ip_address_host", bool(re.fullmatch(r"\d{1,3}(\.\d{1,3}){3}", host)), 30, "uses a raw IP address instead of a domain"),
        ("url_shortener", host in SHORTENERS, 20, "hides its destination behind a URL shortener"),
        ("risky_domain_ending", host.endswith(BAD_TLDS), 20, "uses a domain ending common in scams"),
        ("at_symbol_trick", "@" in url, 20, "contains an '@' that can disguise the real site"),
        ("many_hyphens", host.count("-") >= 2, 10, "has many hyphens in the domain"),
        ("lookalike_characters", bool(re.search(r"[a-z][0-9][a-z]", host.split(".")[0])), 15, "mixes digits into words (e.g. 'acc0unt')"),
        ("too_many_subdomains", host.count(".") >= 3, 10, "has many subdomains"),
        ("very_long_url", len(url) > 75, 10, "is unusually long"),
        ("scam_keywords", len(kw_hits) > 0, min(25, 10 * len(kw_hits)), f"contains scam-style words ({', '.join(kw_hits)})"),
    ]
    points = sum(pts for _, hit, pts, _ in checks if hit)
    prob = round(min(0.97, max(0.03, points / 70)), 4)
    risk = "High" if prob >= 0.7 else "Medium" if prob >= 0.35 else "Low"
    reasons = [why for _, hit, _, why in checks if hit]
    if reasons:
        explanation = f"This link {'; it '.join(reasons)}."
    else:
        explanation = "No common phishing traits found. Still confirm the site is the one you expect."
    return {
        "text": raw, "channel": "link", "is_scam": prob >= 0.5, "risk_level": risk,
        "scam_probability": prob, "legit_probability": round(1 - prob, 4),
        "red_flags": {name: hit for name, hit, _, _ in checks if hit},
        "explanation": explanation,
    }

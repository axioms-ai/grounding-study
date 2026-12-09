#!/usr/bin/env python3
"""Stage 1: collect candidate questions. Exa search over public forums, posts published on or after
2026-09-01 (after every answering model's training cutoff). Reddit returns nothing from Exa and Quora results
carry no date (probed 2026-12-03), so each domain searches dated forums instead (SOURCES). Tech uses vendor
developer forums: Stack Overflow has almost nothing indexed after Sept 1 and Hacker News is mostly news threads. Every query and every result is saved to
data/raw-exa.json. Resumable: a query already on file is not searched again. Usage: ./run.sh collect.py [--dry]"""
import json, os, sys, time, argparse
import requests
from gs_common import load, save, record, check_cap

START = "2026-09-01T00:00:00.000Z"
SOURCES = {
    "tech": ["repost.aws", "learn.microsoft.com", "community.openai.com", "discuss.ai.google.dev", "community.cloudflare.com",
             "discuss.python.org", "github.com", "community.vercel.com", "forums.docker.com", "discuss.kubernetes.io",
             "community.fly.io", "community.render.com", "discuss.hashicorp.com", "developer.apple.com",
             "community.letsencrypt.org", "answers.netlify.com", "discuss.huggingface.co", "askubuntu.com", "serverfault.com"],
    "business": ["community.shopify.com", "sellercentral.amazon.com", "community.etsy.com", "community.ebay.com",
                 "support.google.com", "community.squareup.com", "community.hubspot.com", "community.klaviyo.com",
                 "community.paypal.com", "news.ycombinator.com"],
    "shopping": ["www.avsforum.com", "www.home-barista.com", "www.garagejournal.com", "forums.redflagdeals.com",
                 "forums.whirlpool.net.au", "www.mumsnet.com", "www.city-data.com", "www.head-fi.org",
                 "community.bestbuy.com", "community.homedepot.com", "diy.stackexchange.com", "cooking.stackexchange.com",
                 "www.houzz.com", "www.doityourself.com", "www.dpreview.com", "www.bikeforums.net", "www.audiosciencereview.com",
                 "forums.anandtech.com", "www.babycenter.com", "www.coffeegeek.com", "www.notebookreview.com", "www.tomshardware.com"],
}
DROP_HOSTS = ("agents.stackoverflow.com",)   # AI agent pages, not people's questions
PER_QUERY = 25

QUERIES = {
    "tech": [
        "what is the rate limit for the OpenAI API on my tier", "AWS Lambda maximum timeout and memory limit question",
        "does the Vercel hobby free tier include", "how many free GitHub Actions minutes for private repos",
        "Cloudflare Workers free plan limits requests CPU time", "which Python version removed this module",
        "Node.js version end of life which version should I use", "Postgres default max_connections what should it be",
        "S3 maximum object size single upload limit", "Docker Hub pull rate limit anonymous vs authenticated",
        "Supabase free tier limits pausing projects", "Firebase Spark plan limits Firestore reads",
        "Kubernetes API version removed in which release", "React 19 breaking changes upgrade question",
        "Next.js 16 breaking changes after upgrading", "Google Cloud Run request timeout maximum",
        "Azure Functions consumption plan timeout limit", "Gmail API daily sending quota limit",
        "Slack API rate limit tiers chat.postMessage", "Xcode version required for App Store submission",
        "Google Play target API level requirement deadline", "Claude API context window and max output tokens",
        "Gemini API free tier rate limits per minute", "Windows 10 end of support what still works",
        "which Macs support the latest macOS", "Ubuntu LTS standard support end date",
        "Python free-threaded build GIL question", "Terraform license change OpenTofu compatibility",
        "Let's Encrypt certificate lifetime change", "Chrome extension Manifest V2 removal date",
    ],
    "business": [
        "Stripe fees per transaction for international cards", "PayPal fees for goods and services payments",
        "Square card processing fees in person vs online", "Shopify transaction fee when using a third-party payment provider",
        "Etsy fees listing transaction and payment processing", "Amazon FBA fee changes this year",
        "Amazon seller referral fee for my category", "eBay final value fee how much",
        "Google Ads ad disapproved policy what does it mean", "Meta ads account restricted policy violation",
        "TikTok Shop seller commission fee", "Mailchimp free plan contact and send limits",
        "Klaviyo pricing by number of contacts", "HubSpot Starter how many seats included",
        "Slack Pro plan price per user", "Google Workspace price increase Business Starter",
        "Microsoft 365 Business Basic vs Standard price", "Upwork fees for freelancers connects",
        "Fiverr seller fee percentage", "Gumroad fees per sale",
        "Substack fees on paid subscriptions", "Patreon fees for creators",
        "Shopify Payments payout schedule", "Stripe payout schedule for a new account",
        "Stripe chargeback dispute fee", "Amazon Professional seller plan monthly fee",
        "LinkedIn ads minimum daily budget", "Google Merchant Center misrepresentation suspension",
        "Walmart Marketplace seller requirements to apply", "Square Online free plan limits",
        "Shopify Basic vs Grow plan which fees", "Etsy offsite ads fee mandatory threshold", "Amazon inventory storage limits FBA",
        "Google Ads minimum budget for search campaign", "Meta ads special ad category requirements", "Square payout timing instant transfer fee",
        "PayPal business account holds funds new seller", "Stripe Radar fee per screened transaction", "Shopify POS Pro price per location",
        "eBay managed payments payout schedule", "Amazon Brand Registry requirements trademark", "Etsy payment reserve why",
        "Klaviyo SMS pricing credits", "HubSpot Marketing Hub contacts limit tier", "Google Merchant Center free listings requirements",
        "Shopify Markets international duties fees", "Square Appointments plan price staff", "Amazon return processing fee",
        "TikTok Shop payout schedule", "Etsy shipping label discount", "Google Ads conversion tracking consent mode required",
        "Shopify app store revenue share developer", "HubSpot API rate limit private app", "Klaviyo flows free plan limits",
        "Square invoices fee ACH", "PayPal invoicing fees", "eBay promoted listings fee", "Amazon Prime shipping requirements seller fulfilled",
        "Shopify gift card fees", "Google Workspace storage limit Business Standard",
    ],
    "shopping": [
        "which mattress is best for a side sleeper with shoulder pain", "espresso machine under 500 which one",
        "are noise cancelling headphones worth it for flights", "is SPF 50 sunscreen better than SPF 30",
        "which air purifier for allergies and pets", "robot vacuum which brand is most reliable",
        "running shoes for flat feet recommendation", "OLED vs mini LED TV which to buy",
        "laptop for college student which one", "air fryer vs convection oven worth it",
        "most reliable dishwasher brand", "burr grinder vs blade grinder for coffee",
        "winter tires vs all season tires do I need them", "does a car seat expire",
        "which stroller for city walking", "is a standing desk worth it",
        "office chair for lower back pain which", "electric toothbrush sonic vs oscillating",
        "does a water filter pitcher remove PFAS", "is my cookware induction compatible",
        "carry-on suitcase size that fits most airlines", "down vs synthetic jacket for wet weather",
        "heat pump vs furnace which should I buy", "front load vs top load washer which is better",
        "which smart lock for a front door", "mesh wifi system for a two story house",
        "which mattress topper for a too firm mattress", "cast iron vs carbon steel pan",
        "which bike helmet is safest", "dehumidifier size for a basement",
        "which dishwasher should I buy for quiet operation", "which camera for a beginner under 1000",
        "which road bike size do I need", "is this DAC or amp worth buying", "which gaming monitor should I get",
        "which kitchen faucet brand lasts", "which induction range should I buy", "which car seat fits three across",
        "best budget laptop for photo editing", "which espresso grinder for a beginner", "should I buy a gas or electric dryer",
        "which water heater tankless or tank", "which air conditioner size for my room", "which vacuum for pet hair",
        "which paint finish for a bathroom", "is this power bank allowed on a plane", "which baby monitor without wifi",
        "which router for gigabit fiber", "which SSD should I buy for upgrade", "which headphones for working from home",
        "which knife set or single chef knife", "which soundbar for a small living room", "which pressure washer for a deck",
        "which electric lawn mower battery", "which smartwatch for running", "which keyboard for typing all day",
        "which tent for family camping", "which hiking boots for wide feet", "which humidifier for a nursery",
        "which refrigerator brand most reliable",
    ],
}


def search(q, domain):
    body = {"query": q, "type": "auto", "numResults": PER_QUERY, "includeDomains": SOURCES[domain],
            "startPublishedDate": START, "contents": {"text": {"maxCharacters": 2500}}}
    for attempt in range(4):
        r = requests.post("https://api.exa.ai/search", headers={"x-api-key": os.environ["EXA_API_KEY"], "Content-Type": "application/json"},
                          json=body, timeout=60)
        if r.status_code == 200:
            return r.json()
        if r.status_code in (429, 500, 502, 503):
            time.sleep(5 * (attempt + 1)); continue
        raise RuntimeError(f"exa HTTP {r.status_code}: {r.text[:300]}")
    raise RuntimeError("exa: retries exhausted")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--dry", action="store_true"); ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    raw = load("raw-exa.json", {"start_published": START, "sources": SOURCES, "per_query": PER_QUERY, "queries": {}})
    jobs = [(d, q) for d, qs in QUERIES.items() for q in qs if f"{d}|{q}" not in raw["queries"]]
    if a.limit:
        jobs = jobs[:a.limit]
    print(f"{len(jobs)} queries to run", flush=True)
    if a.dry:
        return
    for d, q in jobs:
        check_cap(0.10)
        res = search(q, d)
        cd = (res.get("costDollars") or {}).get("total")
        usd = float(cd) if cd is not None else 0.035
        record("collect", "exa", usd, domain=d)
        hits = [{"url": x.get("url"), "title": x.get("title"), "published": x.get("publishedDate"), "text": x.get("text", "")}
                for x in res.get("results", [])]
        # Exa's date filter is trusted only with a date on the result; undated or earlier results are dropped here.
        kept = [h for h in hits if h["published"] and h["published"] >= START[:10] and not any(x in (h["url"] or "") for x in DROP_HOSTS)]
        raw["queries"][f"{d}|{q}"] = {"domain": d, "query": q, "searched_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
                                     "returned": len(hits), "kept": kept, "usd": usd}
        raw["sources"] = SOURCES
        save("raw-exa.json", raw)
        print(f"  {d:8s} {len(kept):2d}/{len(hits):2d} ${usd:.3f}  {q}", flush=True)
    by = {}
    for v in raw["queries"].values():
        for h in v["kept"]:
            by.setdefault(v["domain"], set()).add(h["url"])
    print("unique posts by domain:", {k: len(v) for k, v in by.items()}, flush=True)


if __name__ == "__main__":
    main()

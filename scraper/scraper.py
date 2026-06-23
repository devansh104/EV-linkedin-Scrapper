from __future__ import annotations

import argparse
import asyncio
import csv
import hashlib
import json
import os
import random
import re
import sys
import urllib.request
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote_plus, unquote, urljoin, urlsplit, urlunsplit

from dotenv import load_dotenv
from playwright.async_api import TimeoutError, async_playwright


ROOT = Path(__file__).resolve().parent
if os.name == "nt":
    DATA_DIR = Path("C:/Users/devan/.n8n-files")
else:
    DATA_DIR = Path.home() / ".n8n-files"
PROFILE_DIR = ROOT / ".linkedin_profile"


HIRING_TERMS = [
    "hiring",
    "we are hiring",
    "we're hiring",
    "looking for",
    "open position",
    "open positions",
    "opening",
    "openings",
    "job",
    "jobs",
    "vacancy",
    "apply",
    "resume",
    "cv",
    "send your resume",
    "share your resume",
    "immediate joiner",
    "immediate joiners",
    "interested candidates",
]

EV_TERMS = [
    "ev",
    "electric vehicle",
    "electric vehicles",
    "electric mobility",
    "bms",
    "battery",
    "battery pack",
    "battery energy storage",
    "bess",
    "cell",
    "power electronics",
    "motor control",
    "charging",
    "charging infrastructure",
    "charger",
    "evse",
    "battery swapping",
    "embedded",
    "firmware",
    "autosar",
    "can",
    "hil",
    "validation",
    "vcu",
    "powertrain",
    "automotive",
    "inverter",
    "dc-dc",
    "obc",
    "rtos",
    "pcb",
    "hardware",
    "thermal",
    "energy storage",
    "renewable energy",
    "solar storage",
    "green infrastructure",
]

NOISE_TERMS = [
    "promoted",
    "follow us",
    "privacy & terms",
    "linkedin corporation",
    "are these results helpful",
    "try premium",
    "about accessibility help center",
]

SEEKER_TERMS = [
    "open to work",
    "opentowork",
    "looking for opportunities",
    "looking for new opportunities",
    "looking for opportunity",
    "looking for new opportunity",
    "open to opportunities",
    "open to new opportunities",
    "open to new opportunity",
    "open for opportunities",
    "open for new opportunities",
    "open for new opportunity",
    "looking for a job",
    "looking for job",
    "looking for jobs",
    "seeking new opportunities",
    "seeking opportunities",
    "seeking opportunity",
    "seeking new opportunity",
    "seeking a job",
    "seeking job",
    "seeking a role",
    "seeking new roles",
    "seeking new role",
    "seeking a new role",
    "please share my profile",
    "please share my resume",
    "please refer me",
    "looking for a new role",
    "looking for new roles",
    "looking for a job change",
    "looking for job change",
    "looking for a change",
    "looking for change",
    "looking for a new opportunity",
    "looking for a new opportunities",
    "sharing my resume",
    "attached my resume",
    "my resume is attached",
    "find my resume",
    "here is my resume",
    "here's my resume",
    "please review my resume",
    "in search of new opportunities",
    "in search of opportunities",
    "in search of a job",
    "in search of a role",
    "looking out for new opportunities",
    "looking out for opportunities",
    "looking out for a new role",
    "looking out for new roles",
    "looking out for a job",
    "job hunting",
    "actively hunting",
    "here is my profile",
    "here's my profile",
    "open to new roles",
    "open to new role",
    "open to new job",
    "open to new jobs",
    "interested in new opportunities",
    "interested in opportunities",
    "actively looking",
    "actively seeking",
    "seeking entry level",
    "seeking internship",
    "seeking internships",
    "looking for internship",
    "looking for internships",
    "looking for entry level",
    "open to entry level",
    "open to internship",
    "open to internships",
    "open for internship",
    "open for internships",
    "share my resume",
    "review my resume",
    "refer me",
    "recommend me",
    "attached my cv",
    "my cv is attached",
    "find my cv",
    "sharing my cv",
    "here is my cv",
    "here's my cv",
    "please review my cv",
    "open to new challenges",
    "open to challenges",
    "actively seeking new opportunities",
    "actively seeking opportunities",
    "actively seeking opportunity",
    "actively seeking new opportunity",
    "actively seeking a job",
    "actively seeking a role",
    "actively seeking new roles",
    "actively seeking a new role",
    "actively looking for new opportunities",
    "actively looking for opportunities",
    "actively looking for opportunity",
    "actively looking for new opportunity",
    "actively looking for a job",
    "actively looking for job",
    "actively looking for jobs",
    "actively looking for a new role",
    "actively looking for new role",
    "actively looking for new roles",
    "actively looking for a change",
    "actively looking for change",
    "actively hunting for",
    "in search of opportunity",
    "in search of a new role",
    "in search of new roles",
    "looking out for opportunity",
    "looking out for jobs",
    "interested in opportunity",
    "interested in new opportunity",
    "interested in a new role",
    "interested in new roles",
    "interested in a change",
    "please recommend me",
    "seeking next opportunity",
    "seeking next opportunities",
    "looking for my next",
    "looking for next",
    "looking for my next professional challenge",
    "looking for next challenge",
    "seeking next challenge",
]


SKILLS = [
    "BMS",
    "Battery Pack",
    "BESS",
    "Power Electronics",
    "Embedded C",
    "Firmware",
    "RTOS",
    "AUTOSAR",
    "CAN",
    "CANoe",
    "HIL",
    "MATLAB",
    "Simulink",
    "Python",
    "C++",
    "PCB",
    "FPGA",
    "VCU",
    "EVSE",
    "Charging Infrastructure",
    "Battery Swapping",
    "ISO 26262",
]

INDIA_LOCATION_TERMS = [
    "india",
    "pan india",
    "bengaluru",
    "bangalore",
    "pune",
    "mumbai",
    "navi mumbai",
    "thane",
    "delhi",
    "new delhi",
    "noida",
    "greater noida",
    "gurgaon",
    "gurugram",
    "faridabad",
    "ghaziabad",
    "hyderabad",
    "chennai",
    "coimbatore",
    "hosur",
    "ahmedabad",
    "vadodara",
    "surat",
    "rajkot",
    "jaipur",
    "kolkata",
    "lucknow",
    "indore",
    "bhopal",
    "nagpur",
    "nashik",
    "aurangabad",
    "mysuru",
    "mysore",
    "kochi",
    "ernakulam",
    "trivandrum",
    "thiruvananthapuram",
    "vijayawada",
    "visakhapatnam",
    "vizag",
    "bhubaneswar",
    "chandigarh",
    "mohali",
    "manesar",
    "sanand",
    "halol",
    "rudrapur",
    "haridwar",
    "dehradun",
    "kanpur",
    "jamshedpur",
    "raipur",
    "guwahati",
]

NON_INDIA_LOCATION_TERMS = [
    "united states",
    "usa",
    "canada",
    "germany",
    "france",
    "uk",
    "united kingdom",
    "europe",
    "dubai",
    "uae",
    "abu dhabi",
    "saudi",
    "riyadh",
    "jeddah",
    "makkah",
    "qatar",
    "doha",
    "kuwait",
    "oman",
    "singapore",
    "malaysia",
    "indonesia",
    "vietnam",
    "thailand",
    "japan",
    "korea",
    "australia",
]


@dataclass
class VisiblePost:
    scraped_at: str
    query: str
    source_url: str
    post_url: str
    author_guess: str
    timestamp_text: str
    age_minutes: int | None
    text: str
    emails: list[str] = field(default_factory=list)
    links: list[str] = field(default_factory=list)
    hiring_terms: list[str] = field(default_factory=list)
    ev_terms: list[str] = field(default_factory=list)
    skills: list[str] = field(default_factory=list)
    score: int = 0


def clean_text(text: str | None) -> str:
    if not text:
        return ""
    text = text.replace("\u200b", " ").replace("\ufeff", " ")
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", " ", text)
    text = re.sub(r"[ \t\r\f\v]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def norm(text: str) -> str:
    text = clean_text(text).lower()
    text = re.sub(r"https?://\S+", " ", text)
    text = re.sub(r"[^a-z0-9+#.\- ]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def stable_hash(text: str) -> str:
    return hashlib.sha256(norm(text).encode("utf-8", errors="ignore")).hexdigest()[:20]


def canonical_url(url: str) -> str:
    if not url:
        return ""
    url = unquote(url)
    if url.startswith("/"):
        url = urljoin("https://www.linkedin.com", url)
    parts = urlsplit(url)
    return urlunsplit((parts.scheme, parts.netloc.lower(), parts.path.rstrip("/"), "", ""))


def dedupe_url_key(url: str) -> str:
    return canonical_url(url).lower()


def dedupe_text_key(text: str) -> str:
    text = norm(text)
    text = re.sub(r"\b\d+\s*(m|min|mins|minute|minutes|h|hr|hrs|hour|hours)\b", " ", text)
    text = re.sub(r"\b(now|just now)\b", " ", text)
    text = re.sub(r"\b\d+\s*(votes?|likes?|comments?)\b", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return hashlib.sha256(text.encode("utf-8", errors="ignore")).hexdigest()[:20]


def post_json(url: str, payload: dict) -> tuple[int, str]:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.status, response.read().decode("utf-8", errors="replace")


def hits(text: str, terms: list[str]) -> list[str]:
    low = norm(text)
    found = []
    for term in terms:
        if re.search(rf"(?<![a-z0-9]){re.escape(term.lower())}(?![a-z0-9])", low):
            found.append(term)
    return sorted(set(found))


def has_india_location(text: str) -> bool:
    return bool(hits(text, INDIA_LOCATION_TERMS))


def has_non_india_location(text: str) -> bool:
    return bool(hits(text, NON_INDIA_LOCATION_TERMS))


def build_queries(country: str, max_queries: int) -> list[str]:
    country = country or "India"
    base = [
        f'EV hiring {country}',
        f'EV jobs {country}',
        f'electric vehicle hiring {country}',
        f'"electric vehicle" hiring {country}',
        f'EV engineer hiring {country}',
        f'EV startup hiring {country}',
        f'BMS engineer hiring {country}',
        f'BMS validation engineer hiring {country}',
        f'battery pack engineer hiring {country}',
        f'battery management system hiring {country}',
        f'cell engineering hiring {country}',
        f'lithium battery hiring {country}',
        f'embedded EV engineer hiring {country}',
        f'embedded C EV hiring {country}',
        f'EV firmware engineer hiring {country}',
        f'power electronics EV hiring {country}',
        f'motor control engineer EV hiring {country}',
        f'inverter EV engineer hiring {country}',
        f'EV charging infrastructure hiring {country}',
        f'EVSE engineer hiring {country}',
        f'battery swapping hiring {country}',
        f'energy storage hiring {country}',
        f'BESS engineer hiring {country}',
        f'HIL validation EV hiring {country}',
        f'EV testing engineer hiring {country}',
        f'VCU engineer EV hiring {country}',
        f'AUTOSAR EV hiring {country}',
        f'CAN automotive EV hiring {country}',
        f'EV thermal systems hiring {country}',
        f'EV powertrain hiring {country}',
        f'EV manufacturing hiring {country}',
        f'green infrastructure hiring {country}',
        f'renewable energy storage hiring {country}',
    ]
    return base[:max_queries]


def search_urls(query: str) -> list[str]:
    encoded = quote_plus(query)
    return [
        f"https://www.linkedin.com/search/results/content/?keywords={encoded}&origin=GLOBAL_SEARCH_HEADER&sortBy=%22date_posted%22&f_TPR=r86400",
    ]


def timestamp_age_minutes(text: str) -> int | None:
    # Only search for the age in the first 250 characters of the card text
    # to avoid matching random units (e.g. 10m, 1h) in the post body.
    header_text = text[:250]
    low = norm(header_text)
    if re.search(r"\b(now|just now)\b", low):
        return 0

    match = re.search(r"\b(\d+)\s*(m|min|mins|minute|minutes)\b", low)
    if match:
        return int(match.group(1))

    match = re.search(r"\b(\d+)\s*(h|hr|hrs|hour|hours)\b", low)
    if match:
        return int(match.group(1)) * 60

    match = re.search(r"\b(\d+)\s*(d|day|days)\b", low)
    if match:
        return int(match.group(1)) * 24 * 60

    match = re.search(r"\b(\d+)\s*(w|wk|wks|week|weeks)\b", low)
    if match:
        return int(match.group(1)) * 7 * 24 * 60

    match = re.search(r"\b(\d+)\s*(mo|mos|month|months)\b", low)
    if match:
        return int(match.group(1)) * 30 * 24 * 60

    match = re.search(r"\b(\d+)\s*(y|yr|yrs|year|years)\b", low)
    if match:
        return int(match.group(1)) * 365 * 24 * 60

    return None


def is_recent_today_text(text: str) -> bool:
    age = timestamp_age_minutes(text)
    if age is None:
        return True  # Trust LinkedIn's 24h URL filter if we can't parse it
    return age <= 24 * 60  # Only up to 24 hours (1 day) to filter out older posts


def extract_timestamp_text(text: str) -> str:
    # Search for the timestamp text in the first 250 characters of the card text
    header_text = text[:250]
    patterns = [
        r"\b\d+\s*(?:m|min|mins|minute|minutes)\b",
        r"\b\d+\s*(?:h|hr|hrs|hour|hours)\b",
        r"\b\d+\s*(?:d|day|days)\b",
        r"\b\d+\s*(?:w|wk|wks|week|weeks)\b",
        r"\b\d+\s*(?:mo|mos|month|months)\b",
        r"\b\d+\s*(?:y|yr|yrs|year|years)\b",
        r"\b(?:now|just now)\b",
    ]
    for pattern in patterns:
        match = re.search(pattern, header_text, re.I)
        if match:
            return match.group(0)
    return ""


async def is_logged_in(context) -> bool:
    cookies = await context.cookies("https://www.linkedin.com")
    return any(c.get("name") == "li_at" and c.get("value") for c in cookies)


def process_is_running(pid: int) -> bool:
    if pid <= 0 or pid > 2_147_483_647:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OverflowError:
        return False
    return True


def lock_pid(lock_path: Path) -> int | None:
    try:
        if lock_path.is_symlink():
            raw = os.readlink(lock_path)
        else:
            raw = lock_path.read_text(encoding="utf-8", errors="ignore")[:250]
    except OSError:
        return None

    matches = re.findall(r"\d{2,}", raw)
    if not matches:
        return None
    for value in reversed(matches):
        try:
            pid = int(value)
        except ValueError:
            continue
        if 0 < pid <= 2_147_483_647:
            return pid
    return None


def remove_path(path: Path) -> None:
    try:
        if path.is_dir() and not path.is_symlink():
            path.rmdir()
        else:
            path.unlink()
    except FileNotFoundError:
        return


def cleanup_stale_profile_locks() -> None:
    lock_names = ["SingletonLock", "SingletonSocket", "SingletonCookie"]
    active_locks: list[str] = []
    stale_locks: list[Path] = []

    for name in lock_names:
        lock_path = PROFILE_DIR / name
        if not os.path.lexists(lock_path):
            continue

        pid = lock_pid(lock_path)
        if pid and process_is_running(pid):
            active_locks.append(f"{lock_path} (pid={pid})")
        else:
            stale_locks.append(lock_path)

    if active_locks:
        locks = "\n".join(f"- {x}" for x in active_locks)
        raise RuntimeError(
            "LinkedIn browser profile is already in use.\n"
            "Close the old Chromium/Playwright browser window or stop the old scraper/n8n run, then run again.\n"
            f"Active lock(s):\n{locks}"
        )

    for lock_path in stale_locks:
        remove_path(lock_path)
        print(f"Removed stale browser profile lock: {lock_path}")


async def login(headless: bool = False) -> None:
    load_dotenv()
    storage_state_path = os.getenv("LINKEDIN_STORAGE_STATE", "linkedin_storage_state.json")
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=headless,
            args=["--disable-gpu", "--no-sandbox", "--disable-dev-shm-usage"]
        )
        context_args = {"viewport": {"width": 1440, "height": 1200}}
        if os.path.exists(storage_state_path):
            context_args["storage_state"] = storage_state_path
            
        context = await browser.new_context(**context_args)
        page = context.pages[0] if context.pages else await context.new_page()
        await page.goto("https://www.linkedin.com/login", wait_until="domcontentloaded")
        print("Login in the opened LinkedIn browser. Press Enter only after feed/search is visible.")
        await asyncio.to_thread(sys.stdin.readline)
        ok = await is_logged_in(context)
        if ok:
            await context.storage_state(path=storage_state_path)
            print(f"Login saved to JSON file: {storage_state_path}")
        else:
            print("Login was not saved. LinkedIn auth cookie was not found.")
        await context.close()
        await browser.close()


async def extract_visible_blocks(page, query: str, source_url: str) -> list[VisiblePost]:
    raw_blocks = await page.evaluate(
        """
        () => {
          const blocks = [];
          const isVisible = (el) => {
            const r = el.getBoundingClientRect();
            const style = window.getComputedStyle(el);
            return r.width >= 300 && r.width <= 1000 && r.height >= 50 &&
              r.bottom > 50 && r.top < window.innerHeight + 500 &&
              style.visibility !== 'hidden' && style.display !== 'none' &&
              style.opacity !== '0';
          };
          const linkFrom = (el) => {
            const urls = [];
            let cur = el;
            for (let depth = 0; cur && depth < 8; depth++, cur = cur.parentElement) {
              cur.querySelectorAll('a[href]').forEach(a => urls.push(a.href));
              ['data-urn', 'data-id', 'data-activity-urn', 'data-chameleon-result-urn'].forEach(k => {
                const v = cur.getAttribute(k);
                if (v) urls.push(v);
              });
            }
            return [...new Set(urls)].slice(0, 20);
          };
          const nodes = [...document.querySelectorAll('main div, main li, main article')];
          let id = 0;
          for (const el of nodes) {
            if (!isVisible(el)) continue;
            const text = (el.innerText || '').trim();
            const words = text.split(/\\s+/).filter(Boolean).length;
            if (words < 5 || words > 500) continue;
            const lower = text.toLowerCase();
            if (!/(\\d+\\s*(m|h|d|min|hr|hrs|day|days|minute|minutes|hour|hours)\\b|just now|now)/i.test(text)) continue;
            if (!/(hiring|apply|resume|cv|job|opening|openings|vacancy|vacancies|looking for|we are hiring|position|positions|joiner|joiners)/i.test(text)) continue;
            if (/(privacy & terms|linkedin corporation|try premium|are these results helpful)/i.test(text)) continue;

            const r = el.getBoundingClientRect();
            let parent = el.parentElement;
            let nestedInSimilar = false;
            while (parent && parent !== document.body) {
              const pr = parent.getBoundingClientRect();
              const ptext = (parent.innerText || '').trim();
              const sameCard = Math.abs(pr.width - r.width) < 35 && pr.height < r.height + 220 && ptext.includes(text);
              if (sameCard && parent.matches('main div, main li, main article')) nestedInSimilar = true;
              parent = parent.parentElement;
            }
            if (nestedInSimilar && r.height < 180) continue;

            const cardId = `eco-card-${Date.now()}-${id++}`;
            el.setAttribute('data-eco-card-id', cardId);
            blocks.push({ cardId, text, links: linkFrom(el), top: r.top, height: r.height });
          }
          blocks.sort((a, b) => a.top - b.top);
          return blocks;
        }
        """
    )

    posts: list[VisiblePost] = []
    seen_text: set[str] = set()
    for block in raw_blocks:
        text = clean_text(block.get("text", ""))
        low = norm(text)
        if any(n in low for n in NOISE_TERMS):
            continue
        if not is_recent_today_text(text):
            continue

        hiring = hits(text, HIRING_TERMS)
        ev = hits(text, EV_TERMS)
        if not hiring:
            continue
        if not ev:
            continue
        if not has_india_location(text):
            continue
        if has_non_india_location(text):
            continue
        if any(term in low for term in SEEKER_TERMS):
            continue

        key = dedupe_text_key(text)
        if key in seen_text:
            continue
        seen_text.add(key)

        links = [canonical_url(x) for x in block.get("links", [])]
        links = sorted({x for x in links if x and ("linkedin.com" in x or x.startswith("http"))})
        post_url = best_post_url(links)
        if not post_url:
            post_url = await copy_post_link_from_card(page, block.get("cardId", ""))
        if not post_url:
            continue
        emails = sorted(set(re.findall(r"[\w.+-]+@[\w-]+\.[\w.-]+", text)))
        skills = hits(text, SKILLS)
        first_lines = [line.strip() for line in text.splitlines() if line.strip()]
        author_guess = first_lines[0][:120] if first_lines else ""

        posts.append(
            VisiblePost(
                scraped_at=datetime.now(timezone.utc).isoformat(),
                query=query,
                source_url=source_url,
                post_url=post_url,
                author_guess=author_guess,
                timestamp_text=extract_timestamp_text(text),
                age_minutes=timestamp_age_minutes(text),
                text=clean_text(text.replace("\n", " ")),
                emails=emails,
                links=links[:10],
                hiring_terms=hiring,
                ev_terms=ev,
                skills=skills,
                score=len(hiring) * 3 + len(ev) * 2 + len(skills) + (3 if emails else 0),
            )
        )
    return posts


def best_post_url(links: list[str]) -> str:
    for link in links:
        m = re.search(r"urn:li:activity:\d+", link)
        if m:
            return f"https://www.linkedin.com/feed/update/{m.group(0)}"
    for token in ["/feed/update/", "/posts/"]:
        for link in links:
            if token in link:
                return link
    return ""


async def copy_post_link_from_card(page, card_id: str) -> str:
    if not card_id:
        return ""
    try:
        clicked = await page.evaluate(
            """
            (cardId) => {
              const card = document.querySelector(`[data-eco-card-id="${cardId}"]`);
              if (!card) return false;
              const cr = card.getBoundingClientRect();
              const visible = (el) => {
                const r = el.getBoundingClientRect();
                const s = window.getComputedStyle(el);
                return r.width > 0 && r.height > 0 && s.display !== 'none' && s.visibility !== 'hidden';
              };
              const buttons = [...card.querySelectorAll('button')].filter(visible);
              const scored = buttons.map((button) => {
                const r = button.getBoundingClientRect();
                const label = `${button.innerText || ''} ${button.getAttribute('aria-label') || ''}`.toLowerCase();
                let score = 0;
                if (label.includes('more') || label.includes('control') || label.includes('actions')) score += 10;
                if (r.left > cr.right - 130 && r.top < cr.top + 90) score += 8;
                if ((button.innerText || '').includes('…') || (button.innerText || '').includes('...')) score += 5;
                return { button, score };
              }).sort((a, b) => b.score - a.score);
              if (!scored.length || scored[0].score < 6) return false;
              scored[0].button.click();
              return true;
            }
            """,
            card_id,
        )
        if not clicked:
            return ""

        await page.wait_for_timeout(800)
        menu_clicked = await page.evaluate(
            """
            () => {
              const visible = (el) => {
                const r = el.getBoundingClientRect();
                const s = window.getComputedStyle(el);
                return r.width > 0 && r.height > 0 && s.display !== 'none' && s.visibility !== 'hidden';
              };
              const nodes = [...document.querySelectorAll('button, div[role="menuitem"], li, span')];
              const item = nodes.find((el) => {
                if (!visible(el)) return false;
                const label = `${el.innerText || ''} ${el.getAttribute('aria-label') || ''}`.toLowerCase();
                return label.includes('copy link to post') || label === 'copy link' || label.includes('copy link');
              });
              if (!item) return false;
              item.click();
              return true;
            }
            """
        )
        if not menu_clicked:
            await page.keyboard.press("Escape")
            return ""

        await page.wait_for_timeout(900)
        copied = await page.evaluate("navigator.clipboard ? navigator.clipboard.readText().catch(() => '') : ''")
        await page.keyboard.press("Escape")
        copied = canonical_url(copied)
        if "linkedin.com" in copied and ("/feed/update/" in copied or "/posts/" in copied):
            return copied
    except Exception:
        try:
            await page.keyboard.press("Escape")
        except Exception:
            pass
    return ""


async def run(args) -> None:
    DATA_DIR.mkdir(exist_ok=True)
    load_dotenv()
    cleanup_stale_profile_locks()
    country = os.getenv("COUNTRY_HINT", "India")
    n8n_webhook_url = os.getenv("N8N_WEBHOOK_URL", "").strip()
    queries = build_queries(country, args.max_queries)
    accepted: list[VisiblePost] = []
    
    history_file = DATA_DIR / "seen_history.json"
    if history_file.exists():
        try:
            seen = set(json.loads(history_file.read_text(encoding="utf-8")))
        except Exception:
            seen = set()
    else:
        seen = set()

    storage_state_path = os.getenv("LINKEDIN_STORAGE_STATE", "linkedin_storage_state.json")

    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=not args.headed,
            args=["--disable-gpu", "--no-sandbox", "--disable-dev-shm-usage"]
        )
        context_args = {
            "viewport": {"width": 1440, "height": 1200},
            "locale": "en-US",
            "timezone_id": "Asia/Kolkata",
        }
        if os.path.exists(storage_state_path):
            context_args["storage_state"] = storage_state_path
            
        context = await browser.new_context(**context_args)
        await context.grant_permissions(["clipboard-read", "clipboard-write"], origin="https://www.linkedin.com")
        page = context.pages[0] if context.pages else await context.new_page()

        if not await is_logged_in(context):
            print("LinkedIn is not logged in. Running login first.")
            if not args.headed:
                print("ERROR: Running in headless mode (n8n), but not logged in!")
                print("Please check if LI_AT in .env is correct (no quotes), or run `python scraper.py login` in a local terminal.")
                await context.close()
                return
            await page.goto("https://www.linkedin.com/login", wait_until="domcontentloaded")
            print("Login in browser, then press Enter here.")
            await asyncio.to_thread(sys.stdin.readline)
            if not await is_logged_in(context):
                print("Still not logged in. Stopping.")
                await context.close()
                return

        for qi, query in enumerate(queries, 1):
            print(f"[{qi}/{len(queries)}] {query}")
            for url in search_urls(query):
                try:
                    await page.goto(
                        url, 
                        wait_until="domcontentloaded", 
                        timeout=90000
                    )
                except Exception as e:
                    print(f"Failed URL: {url}")
                    print(e)
                    continue
                try:
                    await page.wait_for_load_state("networkidle", timeout=8000)
                except TimeoutError:
                    pass
                await page.wait_for_timeout(1500)

                stagnant_scrolls = 0
                last_accepted_count = len(accepted)
                try:
                    await page.mouse.move(700, 600)
                except Exception:
                    pass

                for scroll in range(args.max_scrolls):
                    try:
                        posts = await extract_visible_blocks(page, query, url)
                    except Exception as e:
                        if "Execution context was destroyed" in str(e) or "TargetClosed" in str(e):
                            print("  Page navigating, skipping scroll...")
                            await page.wait_for_timeout(2000)
                            continue
                        raise e
                    print(f"  scroll {scroll + 1}: visible candidates={len(posts)} accepted={len(accepted)}")
                    for post in posts:
                        key = dedupe_url_key(post.post_url)
                        if key in seen:
                            continue
                        seen.add(key)
                        accepted.append(post)
                        if len(accepted) >= args.max_posts:
                            break
                    if len(accepted) >= args.max_posts:
                        break
                    try:
                        await page.evaluate("window.scrollBy(0, 1000)")
                        await page.wait_for_timeout(200)
                        await page.mouse.wheel(0, random.randint(800, 1200))
                    except Exception:
                        pass
                    await page.wait_for_timeout(random.randint(600, 1200))

                    if len(accepted) == last_accepted_count:
                        stagnant_scrolls += 1
                        if stagnant_scrolls >= 6:
                            print("  No new posts found for 6 scrolls, stopping early to save time.")
                            break
                    else:
                        stagnant_scrolls = 0
                        last_accepted_count = len(accepted)

                if len(accepted) >= args.max_posts:
                    break

        if await is_logged_in(context):
            await context.storage_state(path=storage_state_path)
        await context.close()
        await browser.close()
    
    rows = [
        asdict(x)
        for x in sorted(
            accepted,
            key=lambda p: (
                p.age_minutes if p.age_minutes is not None else 10**9,
                -p.score,
            ),
        )
    ]
    json_path = DATA_DIR /"latest_posts.json"
    csv_path = DATA_DIR /"latest_posts.csv"
    json_path.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    with csv_path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(VisiblePost.__dataclass_fields__.keys()))
        writer.writeheader()
        for row in rows:
            writer.writerow({k: json.dumps(v, ensure_ascii=False) if isinstance(v, list) else v for k, v in row.items()})
    print(f"Saved {len(rows)} posts")
    print(csv_path)
    print(json_path)

    # Save history to prevent duplicates across runs
    try:
        seen_list = list(seen)
        if len(seen_list) > 20000:
            seen_list = seen_list[-20000:]
        history_file.write_text(json.dumps(seen_list), encoding="utf-8")
    except Exception as e:
        print(f"Failed to save history: {e}")

    if n8n_webhook_url and rows:
        payload = {
            "source": "ecoconnects_linkedin_visible_scraper",
            "scraped_at": datetime.now(timezone.utc).isoformat(),
            "count": len(rows),
            "posts": rows,
        }
        try:
            status, response_text = post_json(n8n_webhook_url, payload)
            print(f"Sent posts to n8n webhook: status={status}")
            if response_text:
                print(response_text[:1000])
        except Exception as exc:
            print(f"n8n webhook failed: {exc}")


def parse_args():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd")
    sub.add_parser("login")
    run_p = sub.add_parser("run")
    run_p.add_argument("--headed", action="store_true")
    run_p.add_argument("--max-queries", type=int, default=30)
    run_p.add_argument("--max-posts", type=int, default=10000)
    run_p.add_argument("--max-scrolls", "--max-scrolls-per-query", type=int, default=80)
    args = parser.parse_args()
    if not args.cmd:
        args.cmd = "run"
        args.headed = True
        args.max_queries = 30
        args.max_posts = 100
        args.max_scrolls = 80
    return args


async def main() -> None:
    args = parse_args()
    if args.cmd == "login":
        await login(headless=False)
    else:
        await run(args)


if __name__ == "__main__":
    asyncio.run(main())

"""
Seed script: generate 50 synthetic treatment programs resembling SAMHSA facility data,
load into Postgres, and index into ChromaDB.

Usage (from backend/):
  python -m scripts.seed
"""
from __future__ import annotations

import random
import sys
from pathlib import Path

# Allow running as module or script
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.database import Base, SessionLocal, engine
from app.models import Program, Referral
from app.services.chroma_service import chroma_service

random.seed(42)

CITIES = [
    ("Chicago", "IL", ["60601", "60614", "60622", "60640", "60657"]),
    ("Aurora", "IL", ["60505", "60506"]),
    ("Naperville", "IL", ["60540", "60563"]),
    ("Milwaukee", "WI", ["53202", "53211", "53215"]),
    ("Madison", "WI", ["53703", "53711"]),
    ("Indianapolis", "IN", ["46202", "46220", "46227"]),
    ("Detroit", "MI", ["48201", "48226"]),
    ("Minneapolis", "MN", ["55401", "55408"]),
    ("St. Louis", "MO", ["63101", "63108"]),
    ("Columbus", "OH", ["43215", "43201"]),
]

SERVICE_TYPES = [
    "outpatient",
    "intensive outpatient",
    "inpatient",
    "residential",
    "detox",
    "MAT",
    "counseling",
    "group therapy",
    "family therapy",
    "telehealth",
    "peer support",
]

POPULATIONS = [
    "adults",
    "adolescents",
    "veterans",
    "pregnant women",
    "LGBTQ+",
    "older adults",
    "co-occurring disorders",
    "criminal justice involved",
]

SUBSTANCES = [
    "opioids",
    "alcohol",
    "stimulants",
    "cannabis",
    "benzodiazepines",
    "tobacco",
    "polysubstance",
]

INSURANCE = [
    "Medicaid",
    "Medicare",
    "private",
    "sliding scale",
    "uninsured",
    "Tricare",
]

LANGUAGES = [
    "English",
    "Spanish",
    "Mandarin",
    "Polish",
    "Arabic",
    "ASL",
    "Hindi",
    "Vietnamese",
]

STREET_NAMES = [
    "Oak", "Maple", "State", "Michigan", "Clark", "Halsted", "Broadway",
    "Lake", "River", "Park", "Main", "Center", "Hope", "Wellness", "Unity",
]

ORG_PREFIXES = [
    "Hope", "Horizon", "Pathway", "Bridge", "Harbor", "Summit", "Beacon",
    "Northside", "Lakeside", "Midwest", "Unity", "New Day", "Recovery First",
    "Clearwater", "Oakwood", "Riverbend", "Sunrise", "Anchor", "Crossroads",
    "Evergreen", "Safe Harbor", "Turning Point", "Open Door", "Second Chance",
]

ORG_SUFFIXES = [
    "Behavioral Health", "Recovery Center", "Treatment Services",
    "Counseling Clinic", "Wellness Institute", "Addiction Services",
    "Community Care", "Substance Use Program", "Health Partners",
    "Outpatient Clinic", "Residential Program", "MAT Clinic",
]

# Intentionally varied / messy description templates
DESC_TEMPLATES = [
    "{name} provides {services} for individuals seeking support with {subs}. We serve {pops}. Accepts {ins}. Staff speak {langs}. Located in {city}.",
    "Serving the {city} area since {year}. Offerings include {services}. Focus areas: {subs}. Populations: {pops}. Payment: {ins}. Languages available: {langs}. Call for intake.",
    "{city}-based program — {services}. We work with people dealing with {subs}. Particularly experienced with {pops}. Insurance/payment options: {ins}. Bilingual capacity: {langs}. Hours vary; verify availability.",
    "Community resource offering {services}. Messy notes from intake referral sheet: client needs {subs} support, prefer {langs}, insurance {ins}. Site also lists {pops}. Address on file for {city} campus.",
    "INTAKE SUMMARY: Facility specializes in {subs}. Modalities — {services}. Eligible groups approx {pops}. Payers known: {ins}. Interpreter/language access: {langs}. Walk-ins limited; appointment preferred at {city} location.",
    "{name} — continuum of care including {services}. Treats {subs}. Welcomes {pops}. Sliding-fee and insurance details: {ins}. Language services: {langs}. Some descriptions outdated; confirm services before referral.",
    "Peer-recommended outpatient option in {city}. Core services: {services}. Substance focus historically {subs}. Good fit for {pops}. Known to take {ins}. Front desk reports {langs} available some days.",
    "Residential / clinic hybrid notes: {services} on campus. Substance use disorders treated: {subs}. Population priorities: {pops}. Billing: {ins}. Languages: {langs}. Waitlist possible for inpatient beds.",
]

NOTES_POOL = [
    "Evening groups available Tue/Thu.",
    "MAT induction same-week when capacity allows.",
    "Childcare not available on site.",
    "Wheelchair accessible entrance on west side.",
    "Referral form required from case manager.",
    "Telehealth hybrid for rural clients in-state only.",
    "Spanish-speaking counselor Mon–Wed only.",
    "Veteran peer specialist on staff Fridays.",
    None,
    None,
    "Parking validated for first visit.",
    "No walk-in detox — medical clearance required.",
]


def _phone() -> str:
    return f"({random.randint(200, 999)}) {random.randint(200, 999)}-{random.randint(1000, 9999)}"


def _email(name: str) -> str:
    slug = "".join(c for c in name.lower() if c.isalnum())[:18]
    return f"intake@{slug}.example.org"


def _website(name: str) -> str:
    slug = "".join(c for c in name.lower() if c.isalnum() or c == " ")[:24].replace(" ", "-")
    return f"https://www.{slug}.example.org"


def _hours() -> str:
    options = [
        "Mon–Fri 8:00 AM – 5:00 PM",
        "Mon–Thu 9:00 AM – 7:00 PM; Fri 9:00 AM – 3:00 PM",
        "Mon–Fri 7:00 AM – 6:00 PM; Sat 9:00 AM – 1:00 PM",
        "24/7 residential; outpatient Mon–Fri 8 AM – 8 PM",
        "Mon–Fri 8:30 AM – 4:30 PM (closed holidays)",
        "Tue–Sat 10:00 AM – 6:00 PM",
    ]
    return random.choice(options)


def generate_programs(n: int = 50) -> list[dict]:
    programs: list[dict] = []
    used_names: set[str] = set()

    # Guaranteed high-signal programs for eval queries
    guaranteed = [
        {
            "name": "Lakeside Spanish MAT Clinic",
            "city": "Chicago",
            "state": "IL",
            "zip": "60622",
            "address": "2140 N Milwaukee Ave",
            "service_types": ["outpatient", "MAT", "counseling", "group therapy"],
            "populations_served": ["adults", "co-occurring disorders"],
            "substances_treated": ["opioids", "alcohol"],
            "insurance_accepted": ["Medicaid", "Medicare", "sliding scale"],
            "languages": ["Spanish", "English"],
            "description": (
                "Chicago outpatient clinic specializing in medication-assisted treatment for opioid "
                "use disorder. Bilingual Spanish/English clinical staff. Accepts Medicaid and Medicare. "
                "Group counseling and individual sessions for adults with co-occurring MH needs."
            ),
            "notes": "Spanish-speaking counselor Mon–Wed only.",
        },
        {
            "name": "Horizon Adolescent IOP Milwaukee",
            "city": "Milwaukee",
            "state": "WI",
            "zip": "53211",
            "address": "890 E North Ave",
            "service_types": ["intensive outpatient", "group therapy", "family therapy", "counseling"],
            "populations_served": ["adolescents"],
            "substances_treated": ["cannabis", "alcohol", "stimulants"],
            "insurance_accepted": ["private", "Medicaid"],
            "languages": ["English"],
            "description": (
                "Intensive outpatient program for teens (ages 13–17) in Milwaukee. Family therapy "
                "required. Focus on cannabis, alcohol, and stimulant use. Private insurance and "
                "Medicaid accepted. English-language groups."
            ),
            "notes": "Parent orientation mandatory before start.",
        },
        {
            "name": "Veterans Anchor Residential Detroit",
            "city": "Detroit",
            "state": "MI",
            "zip": "48201",
            "address": "1200 Woodward Ave",
            "service_types": ["residential", "counseling", "peer support", "group therapy"],
            "populations_served": ["veterans", "adults", "co-occurring disorders"],
            "substances_treated": ["alcohol", "opioids", "polysubstance"],
            "insurance_accepted": ["Tricare", "VA", "Medicaid", "uninsured"],
            "languages": ["English"],
            "description": (
                "Residential treatment program prioritizing veterans in Detroit. Peer support from "
                "veteran specialists. Treats alcohol, opioids, and polysubstance use with co-occurring "
                "disorder capacity. Tricare and VA billing; Medicaid and uninsured sliding options."
            ),
            "notes": "Veteran peer specialist on staff Fridays.",
            # Note: "VA" not in INSURANCE list normally — keep as string for realism; we'll use Tricare primarily
        },
        {
            "name": "Riverbend Pregnant Women Program Indy",
            "city": "Indianapolis",
            "state": "IN",
            "zip": "46202",
            "address": "455 N Meridian St",
            "service_types": ["outpatient", "MAT", "counseling", "telehealth"],
            "populations_served": ["pregnant women", "adults"],
            "substances_treated": ["opioids", "stimulants"],
            "insurance_accepted": ["Medicaid", "sliding scale", "uninsured"],
            "languages": ["English", "Spanish"],
            "description": (
                "Outpatient MAT and counseling tailored for pregnant women in Indianapolis. "
                "Opioid and stimulant focus. Medicaid and sliding-scale options. Spanish available. "
                "Telehealth follow-ups after medical clearance."
            ),
            "notes": "OB coordination letter required.",
        },
        {
            "name": "Northside Detox & Stabilization Chicago",
            "city": "Chicago",
            "state": "IL",
            "zip": "60640",
            "address": "5100 N Broadway",
            "service_types": ["detox", "inpatient", "counseling"],
            "populations_served": ["adults"],
            "substances_treated": ["alcohol", "benzodiazepines", "opioids"],
            "insurance_accepted": ["private", "Medicare", "Medicaid"],
            "languages": ["English", "Polish"],
            "description": (
                "Medical detox and short-stay inpatient stabilization on Chicago's north side. "
                "Alcohol, benzo, and opioid withdrawal protocols. Private, Medicare, Medicaid. "
                "Polish interpreter available. Not an outpatient MAT clinic."
            ),
            "notes": "No walk-in detox — medical clearance required.",
        },
        {
            "name": "Open Door Mandarin Counseling Minneapolis",
            "city": "Minneapolis",
            "state": "MN",
            "zip": "55408",
            "address": "2800 Lyndale Ave S",
            "service_types": ["outpatient", "counseling", "group therapy", "telehealth"],
            "populations_served": ["adults", "older adults"],
            "substances_treated": ["alcohol", "opioids", "tobacco"],
            "insurance_accepted": ["Medicare", "private", "sliding scale"],
            "languages": ["Mandarin", "English"],
            "description": (
                "Outpatient counseling in Minneapolis with Mandarin-speaking clinicians. "
                "Alcohol, opioid, and tobacco cessation support for adults and older adults. "
                "Medicare and private insurance; sliding scale for eligible clients."
            ),
            "notes": None,
        },
        {
            "name": "Crossroads LGBTQ+ IOP Columbus",
            "city": "Columbus",
            "state": "OH",
            "zip": "43215",
            "address": "33 N High St",
            "service_types": ["intensive outpatient", "group therapy", "counseling", "peer support"],
            "populations_served": ["LGBTQ+", "adults", "co-occurring disorders"],
            "substances_treated": ["alcohol", "stimulants", "cannabis"],
            "insurance_accepted": ["private", "Medicaid", "sliding scale"],
            "languages": ["English"],
            "description": (
                "Affirming intensive outpatient in Columbus for LGBTQ+ adults. Groups address "
                "alcohol, stimulants, and cannabis with co-occurring mental health support. "
                "Private insurance, Medicaid, sliding scale."
            ),
            "notes": None,
        },
        {
            "name": "Beacon Uninsured Walk-In St Louis",
            "city": "St. Louis",
            "state": "MO",
            "zip": "63108",
            "address": "4400 Lindell Blvd",
            "service_types": ["outpatient", "counseling", "peer support", "group therapy"],
            "populations_served": ["adults", "criminal justice involved"],
            "substances_treated": ["opioids", "alcohol", "stimulants", "polysubstance"],
            "insurance_accepted": ["uninsured", "sliding scale", "Medicaid"],
            "languages": ["English", "Spanish"],
            "description": (
                "Low-barrier outpatient in St. Louis welcoming uninsured and justice-involved adults. "
                "Sliding scale and Medicaid. Opioid, alcohol, stimulant, polysubstance. Spanish spoken. "
                "Peer support navigation."
            ),
            "notes": "Walk-in assessment Wed mornings.",
        },
    ]

    # Fix VA → keep Tricare only in structured field for Veterans program
    for g in guaranteed:
        if "VA" in g.get("insurance_accepted", []):
            g["insurance_accepted"] = [i for i in g["insurance_accepted"] if i != "VA"]
            if "Tricare" not in g["insurance_accepted"]:
                g["insurance_accepted"].append("Tricare")
        g["hours"] = _hours()
        g["phone"] = _phone()
        g["email"] = _email(g["name"])
        g["website"] = _website(g["name"])
        used_names.add(g["name"])
        programs.append(g)

    while len(programs) < n:
        prefix = random.choice(ORG_PREFIXES)
        suffix = random.choice(ORG_SUFFIXES)
        name = f"{prefix} {suffix}"
        if name in used_names:
            name = f"{prefix} {suffix} {random.randint(1, 99)}"
        if name in used_names:
            continue
        used_names.add(name)

        city, state, zips = random.choice(CITIES)
        zip_code = random.choice(zips)
        street = f"{random.randint(100, 9999)} {random.choice(STREET_NAMES)} {'St' if random.random() > 0.5 else 'Ave'}"

        services = random.sample(SERVICE_TYPES, k=random.randint(2, 5))
        pops = random.sample(POPULATIONS, k=random.randint(1, 3))
        subs = random.sample(SUBSTANCES, k=random.randint(1, 4))
        ins = random.sample(INSURANCE, k=random.randint(1, 4))
        langs = ["English"] + random.sample(
            [l for l in LANGUAGES if l != "English"], k=random.randint(0, 2)
        )
        langs = list(dict.fromkeys(langs))

        # Bias: Chicago Spanish programs somewhat rarer so matching is non-trivial
        if city == "Chicago" and random.random() < 0.25 and "Spanish" not in langs:
            langs.append("Spanish")

        desc = random.choice(DESC_TEMPLATES).format(
            name=name,
            city=city,
            year=random.randint(1995, 2020),
            services=", ".join(services),
            subs=", ".join(subs),
            pops=", ".join(pops),
            ins=", ".join(ins),
            langs=", ".join(langs),
        )
        # Occasionally make description incomplete / messy
        if random.random() < 0.2:
            desc = desc.split(".")[0] + ". (Additional service details incomplete on directory scrape.)"
        if random.random() < 0.15:
            desc += " NOTE: Confirm current insurance panel before referral."

        programs.append(
            {
                "name": name,
                "description": desc,
                "address": street,
                "city": city,
                "state": state,
                "zip": zip_code,
                "service_types": services,
                "populations_served": pops,
                "substances_treated": subs,
                "insurance_accepted": ins,
                "languages": langs,
                "hours": _hours(),
                "phone": _phone(),
                "email": _email(name),
                "website": _website(name),
                "notes": random.choice(NOTES_POOL),
            }
        )

    return programs


def program_to_dict(p: Program) -> dict:
    return {
        "id": p.id,
        "name": p.name,
        "description": p.description,
        "address": p.address,
        "city": p.city,
        "state": p.state,
        "zip": p.zip,
        "service_types": list(p.service_types or []),
        "populations_served": list(p.populations_served or []),
        "substances_treated": list(p.substances_treated or []),
        "insurance_accepted": list(p.insurance_accepted or []),
        "languages": list(p.languages or []),
        "hours": p.hours,
        "phone": p.phone,
        "email": p.email,
        "website": p.website,
        "notes": p.notes,
    }


def seed(n: int = 50, reindex: bool = True) -> None:
    print("Creating tables...")
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        existing = db.query(Program).count()
        if existing > 0:
            print(f"Clearing {existing} existing programs and referrals...")
            db.query(Referral).delete()
            db.query(Program).delete()
            db.commit()

        raw = generate_programs(n)
        print(f"Inserting {len(raw)} synthetic programs...")
        for row in raw:
            db.add(Program(**row))
        db.commit()

        programs = db.query(Program).order_by(Program.id).all()
        print(f"Seeded {len(programs)} programs into Postgres.")

        if reindex:
            print("Indexing into ChromaDB...")
            docs = [program_to_dict(p) for p in programs]
            count = chroma_service.index_programs(docs, reset=True)
            print(f"Indexed {count} programs into ChromaDB.")
        print("Done. All data is synthetic — for resource routing only.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()

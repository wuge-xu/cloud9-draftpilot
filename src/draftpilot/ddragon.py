"""Riot Data Dragon champion loader, deterministic role mapper, and synthetic fallback."""

from __future__ import annotations

import certifi
import hashlib
import json
import ssl
import urllib.request
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .fallback_data import SYNTHETIC_FALLBACK_RAW, SYNTHETIC_FALLBACK_SOURCE

ROLES: tuple[str, ...] = ("TOP", "JUNGLE", "MID", "ADC", "SUPPORT")

DDRAGON_VERSIONS_URL = "https://ddragon.leagueoflegends.com/api/versions.json"

# Deterministic pro/solo-queue role mapping for all 173 Riot Data Dragon 16.24.1 champions.
# Primary role listed first; secondary entries indicate realistic flex-pick viability.
CHAMPION_ROLES: dict[str, list[str]] = {
    "Aatrox": ["TOP"],
    "Ahri": ["MID"],
    "Akali": ["MID", "TOP"],
    "Akshan": ["MID", "TOP"],
    "Alistar": ["SUPPORT"],
    "Ambessa": ["TOP", "JUNGLE"],
    "Amumu": ["JUNGLE", "SUPPORT"],
    "Anivia": ["MID"],
    "Annie": ["MID", "SUPPORT"],
    "Aphelios": ["ADC"],
    "Ashe": ["ADC", "SUPPORT"],
    "AurelionSol": ["MID"],
    "Aurora": ["MID", "TOP"],
    "Azir": ["MID"],
    "Bard": ["SUPPORT"],
    "Belveth": ["JUNGLE"],
    "Blitzcrank": ["SUPPORT"],
    "Brand": ["SUPPORT", "JUNGLE"],
    "Braum": ["SUPPORT"],
    "Briar": ["JUNGLE"],
    "Caitlyn": ["ADC"],
    "Camille": ["TOP", "SUPPORT"],
    "Cassiopeia": ["MID", "TOP"],
    "Chogath": ["TOP", "MID"],
    "Corki": ["MID", "ADC"],
    "Darius": ["TOP"],
    "Diana": ["JUNGLE", "MID"],
    "DrMundo": ["TOP", "JUNGLE"],
    "Draven": ["ADC"],
    "Ekko": ["JUNGLE", "MID"],
    "Elise": ["JUNGLE", "SUPPORT"],
    "Evelynn": ["JUNGLE"],
    "Ezreal": ["ADC"],
    "Fiddlesticks": ["JUNGLE", "SUPPORT"],
    "Fiora": ["TOP"],
    "Fizz": ["MID"],
    "Galio": ["MID", "SUPPORT"],
    "Gangplank": ["TOP"],
    "Garen": ["TOP"],
    "Gnar": ["TOP"],
    "Gragas": ["TOP", "JUNGLE", "MID"],
    "Graves": ["JUNGLE"],
    "Gwen": ["TOP", "JUNGLE"],
    "Hecarim": ["JUNGLE"],
    "Heimerdinger": ["MID", "SUPPORT", "TOP"],
    "Hwei": ["MID", "SUPPORT"],
    "Illaoi": ["TOP"],
    "Irelia": ["TOP", "MID"],
    "Ivern": ["JUNGLE"],
    "Janna": ["SUPPORT"],
    "JarvanIV": ["JUNGLE"],
    "Jax": ["TOP", "JUNGLE"],
    "Jayce": ["TOP", "MID"],
    "Jhin": ["ADC"],
    "Jinx": ["ADC"],
    "KSante": ["TOP"],
    "Kaisa": ["ADC"],
    "Kalista": ["ADC"],
    "Karma": ["SUPPORT", "MID"],
    "Karthus": ["JUNGLE"],
    "Kassadin": ["MID"],
    "Katarina": ["MID"],
    "Kayle": ["TOP"],
    "Kayn": ["JUNGLE"],
    "Kennen": ["TOP"],
    "Khazix": ["JUNGLE"],
    "Kindred": ["JUNGLE"],
    "Kled": ["TOP"],
    "KogMaw": ["ADC"],
    "Leblanc": ["MID"],
    "LeeSin": ["JUNGLE"],
    "Leona": ["SUPPORT"],
    "Lillia": ["JUNGLE"],
    "Lissandra": ["MID"],
    "Locke": ["JUNGLE", "MID"],
    "Lucian": ["ADC", "MID"],
    "Lulu": ["SUPPORT"],
    "Lux": ["SUPPORT", "MID"],
    "Malphite": ["TOP", "SUPPORT"],
    "Malzahar": ["MID"],
    "Maokai": ["JUNGLE", "SUPPORT", "TOP"],
    "MasterYi": ["JUNGLE"],
    "Mel": ["MID", "SUPPORT"],
    "Milio": ["SUPPORT"],
    "MissFortune": ["ADC"],
    "MonkeyKing": ["JUNGLE", "TOP"],
    "Mordekaiser": ["TOP"],
    "Morgana": ["SUPPORT", "JUNGLE"],
    "Naafiri": ["MID", "JUNGLE"],
    "Nami": ["SUPPORT"],
    "Nasus": ["TOP"],
    "Nautilus": ["SUPPORT", "JUNGLE"],
    "Neeko": ["SUPPORT", "MID"],
    "Nidalee": ["JUNGLE"],
    "Nilah": ["ADC"],
    "Nocturne": ["JUNGLE"],
    "Nunu": ["JUNGLE"],
    "Olaf": ["TOP", "JUNGLE"],
    "Orianna": ["MID"],
    "Ornn": ["TOP"],
    "Pantheon": ["JUNGLE", "TOP", "SUPPORT"],
    "Poppy": ["JUNGLE", "SUPPORT", "TOP"],
    "Pyke": ["SUPPORT"],
    "Qiyana": ["JUNGLE", "MID"],
    "Quinn": ["TOP"],
    "Rakan": ["SUPPORT"],
    "Rammus": ["JUNGLE"],
    "RekSai": ["JUNGLE", "TOP"],
    "Rell": ["SUPPORT", "JUNGLE"],
    "Renata": ["SUPPORT"],
    "Renekton": ["TOP"],
    "Rengar": ["JUNGLE", "TOP"],
    "Riven": ["TOP"],
    "Rumble": ["TOP", "JUNGLE"],
    "Ryze": ["MID"],
    "Samira": ["ADC"],
    "Sejuani": ["JUNGLE"],
    "Senna": ["SUPPORT", "ADC"],
    "Seraphine": ["SUPPORT", "ADC"],
    "Sett": ["TOP", "SUPPORT"],
    "Shaco": ["JUNGLE", "SUPPORT"],
    "Shen": ["TOP", "SUPPORT"],
    "Shyvana": ["JUNGLE"],
    "Singed": ["TOP"],
    "Sion": ["TOP"],
    "Sivir": ["ADC"],
    "Skarner": ["JUNGLE", "TOP"],
    "Smolder": ["ADC", "MID"],
    "Sona": ["SUPPORT"],
    "Soraka": ["SUPPORT"],
    "Swain": ["SUPPORT", "MID"],
    "Sylas": ["MID", "TOP"],
    "Syndra": ["MID"],
    "TahmKench": ["SUPPORT", "TOP"],
    "Taliyah": ["MID", "JUNGLE"],
    "Talon": ["JUNGLE", "MID"],
    "Taric": ["SUPPORT"],
    "Teemo": ["TOP"],
    "Thresh": ["SUPPORT"],
    "Tristana": ["ADC", "MID"],
    "Trundle": ["JUNGLE", "TOP"],
    "Tryndamere": ["TOP"],
    "TwistedFate": ["MID", "TOP"],
    "Twitch": ["ADC"],
    "Udyr": ["JUNGLE", "TOP"],
    "Urgot": ["TOP"],
    "Varus": ["ADC"],
    "Vayne": ["ADC", "TOP"],
    "Veigar": ["MID"],
    "Velkoz": ["SUPPORT", "MID"],
    "Vex": ["MID"],
    "Vi": ["JUNGLE"],
    "Viego": ["JUNGLE"],
    "Viktor": ["MID"],
    "Vladimir": ["MID", "TOP"],
    "Volibear": ["JUNGLE", "TOP"],
    "Warwick": ["JUNGLE", "TOP"],
    "Xayah": ["ADC"],
    "Xerath": ["SUPPORT", "MID"],
    "XinZhao": ["JUNGLE"],
    "Yasuo": ["MID", "TOP"],
    "Yone": ["MID", "TOP"],
    "Yorick": ["TOP"],
    "Yunara": ["ADC"],
    "Yuumi": ["SUPPORT"],
    "Zaahen": ["TOP", "JUNGLE"],
    "Zac": ["JUNGLE", "TOP"],
    "Zed": ["MID", "JUNGLE"],
    "Zeri": ["ADC"],
    "Ziggs": ["ADC", "MID"],
    "Zilean": ["SUPPORT", "MID"],
    "Zoe": ["MID"],
    "Zyra": ["JUNGLE", "SUPPORT"],
}

# Heuristic tournament priority tiers ($0.00 rule-engine baseline; NOT live match winrates)
S_TIER_IDS = {
    "KSante", "Ambessa", "Rumble", "Gnar", "Renekton", "Jax",
    "Vi", "Sejuani", "Maokai", "Skarner", "Viego", "XinZhao", "Poppy", "Nocturne",
    "Azir", "Orianna", "Ahri", "Taliyah", "Aurora", "Yone", "Sylas", "Corki",
    "Jinx", "Kaisa", "Ezreal", "Varus", "Ashe", "Kalista", "Xayah",
    "Nautilus", "Rell", "Alistar", "Rakan", "Leona", "Braum", "Renata",
}
A_TIER_IDS = {
    "Aatrox", "Ornn", "Gwen", "Camille", "Jayce", "Gragas", "Sion", "Galio",
    "LeeSin", "JarvanIV", "Lillia", "Nidalee", "Pantheon", "Zyra", "Wukong", "MonkeyKing",
    "Syndra", "Hwei", "Viktor", "Leblanc", "Smolder", "Tristana", "Ryze", "TwistedFate",
    "Caitlyn", "Jhin", "Lucian", "Sivir", "Zeri", "Ziggs", "Aphelios", "Draven", "Yunara",
    "Thresh", "Lulu", "Nami", "Bard", "Milio", "Neeko", "Karma", "Pyke", "TahmKench",
}

AP_MARKSMAN_OR_HYBRID = {"Kaisa", "Corki", "Ezreal", "Varus", "Zeri", "Kayle", "Jax", "Udyr", "Shyvana", "Volibear"}
ENGAGE_IDS = {
    "Alistar", "Amumu", "Camille", "Galio", "Gnar", "Gragas", "Hecarim", "JarvanIV",
    "KSante", "Leona", "Lissandra", "Malphite", "Maokai", "Nautilus", "Neeko",
    "Nocturne", "Ornn", "Poppy", "Rakan", "Rell", "Sejuani", "Sion", "Skarner",
    "Vi", "Wukong", "MonkeyKing", "XinZhao", "Zac",
}
PEEL_IDS = {"Braum", "Janna", "Lulu", "Milio", "Nami", "Renata", "Shen", "Soraka", "Taric", "Thresh", "Yuumi", "Zilean"}


@dataclass(frozen=True)
class ChampionProfile:
    id: str
    key: str
    name: str
    tags: list[str]
    roles: list[str]
    primary_role: str
    damage_type: str
    archetypes: list[str]
    heuristic_tier: str
    is_flex: bool

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _infer_roles(champ_id: str, tags: list[str]) -> list[str]:
    if champ_id in CHAMPION_ROLES:
        return list(CHAMPION_ROLES[champ_id])
    # Deterministic fallback if Riot adds a brand-new champion beyond 16.24.1
    primary = tags[0] if tags else "Fighter"
    if primary == "Marksman":
        return ["ADC"]
    if primary == "Support":
        return ["SUPPORT"]
    if primary == "Mage":
        return ["MID"]
    if primary == "Assassin":
        return ["JUNGLE", "MID"]
    if primary == "Tank":
        return ["TOP", "JUNGLE"]
    return ["TOP"]


def _infer_damage_type(champ_id: str, tags: list[str], info: dict[str, Any]) -> str:
    if champ_id in AP_MARKSMAN_OR_HYBRID:
        return "HYBRID"
    if "Tank" in tags and "Support" in tags:
        return "UTILITY"
    atk = int(info.get("attack", 0))
    mag = int(info.get("magic", 0))
    if "Tank" in tags and atk <= 5 and mag <= 6:
        return "TANK"
    if mag >= atk + 2 or ("Mage" in tags and "Marksman" not in tags):
        return "AP"
    if "Support" in tags and atk < 6:
        return "UTILITY"
    return "AD"


def _infer_archetypes(champ_id: str, tags: list[str], roles: list[str], damage_type: str) -> list[str]:
    arches: list[str] = []
    if champ_id in ENGAGE_IDS:
        arches.append("Engage")
    if champ_id in PEEL_IDS:
        arches.append("Peel")
    if "Tank" in tags:
        arches.append("Frontline")
    if "Marksman" in tags:
        arches.append("DPS")
    if "Mage" in tags:
        arches.append("Control")
    if "Assassin" in tags:
        arches.append("Dive")
    if "Fighter" in tags and "Frontline" not in arches:
        arches.append("Skirmish")
    if len(roles) >= 2:
        arches.append("Flex")
    if not arches:
        arches.append(damage_type)
    return arches


def _build_profile(raw: dict[str, Any]) -> ChampionProfile:
    cid = str(raw["id"])
    tags = [str(t) for t in raw.get("tags", [])]
    info = dict(raw.get("info", {}))
    roles = _infer_roles(cid, tags)
    dmg = _infer_damage_type(cid, tags, info)
    arches = _infer_archetypes(cid, tags, roles, dmg)
    if cid in S_TIER_IDS:
        tier = "S"
    elif cid in A_TIER_IDS:
        tier = "A"
    elif "Fighter" in tags or "Mage" in tags or "Marksman" in tags or "Tank" in tags:
        tier = "B"
    else:
        tier = "C"
    return ChampionProfile(
        id=cid,
        key=str(raw.get("key", "0")),
        name=str(raw.get("name", cid)),
        tags=tags,
        roles=roles,
        primary_role=roles[0],
        damage_type=dmg,
        archetypes=arches,
        heuristic_tier=tier,
        is_flex=len(roles) >= 2,
    )


def fetch_live_ddragon_bundle(timeout: float = 15.0) -> dict[str, Any]:
    """Fetch latest Riot Data Dragon versions.json and champion.json over read-only HTTPS ($0.00)."""
    ctx = ssl.create_default_context(cafile=certifi.where())

    def _get(url: str) -> tuple[int, bytes, str]:
        req = urllib.request.Request(url, headers={"User-Agent": "DraftPilot/0.1"})
        with urllib.request.urlopen(req, context=ctx, timeout=timeout) as resp:
            raw = resp.read()
            return resp.status, raw, hashlib.sha256(raw).hexdigest()

    v_status, v_raw, v_sha = _get(DDRAGON_VERSIONS_URL)
    versions = json.loads(v_raw.decode("utf-8"))
    latest = str(versions[0])
    c_url = f"https://ddragon.leagueoflegends.com/cdn/{latest}/data/en_US/champion.json"
    c_status, c_raw, c_sha = _get(c_url)
    champion_payload = json.loads(c_raw.decode("utf-8"))
    return {
        "fetched_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "latest_version": latest,
        "versions_http_status": v_status,
        "versions_sha256": v_sha,
        "champion_url": c_url,
        "champion_http_status": c_status,
        "champion_sha256": c_sha,
        "champion_payload": champion_payload,
    }


def load_champion_catalog(
    *,
    ddragon_json_path: Path | None = None,
    use_synthetic_fallback: bool = False,
) -> dict[str, Any]:
    """Load champion catalog from Data Dragon JSON or explicit synthetic offline fallback."""
    if not use_synthetic_fallback and ddragon_json_path is not None and ddragon_json_path.exists():
        raw_bytes = ddragon_json_path.read_bytes()
        payload = json.loads(raw_bytes.decode("utf-8"))
        version = str(payload.get("version", "unknown"))
        data_map = payload.get("data", {})
        profiles = [_build_profile(data_map[k]) for k in sorted(data_map.keys())]
        return {
            "data_source": "RIOT_DATA_DRAGON_CACHED",
            "is_synthetic": False,
            "ddragon_version": version,
            "source_sha256": hashlib.sha256(raw_bytes).hexdigest(),
            "champion_count": len(profiles),
            "champions": profiles,
            "by_id": {c.id: c for c in profiles},
        }

    profiles = [_build_profile(item) for item in SYNTHETIC_FALLBACK_RAW]
    profiles.sort(key=lambda c: c.id)
    return {
        "data_source": SYNTHETIC_FALLBACK_SOURCE,
        "is_synthetic": True,
        "ddragon_version": "synthetic-fallback-v1",
        "source_sha256": hashlib.sha256(
            json.dumps(SYNTHETIC_FALLBACK_RAW, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest(),
        "champion_count": len(profiles),
        "champions": profiles,
        "by_id": {c.id: c for c in profiles},
    }

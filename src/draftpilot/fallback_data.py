"""Explicitly labeled synthetic offline fallback catalog for DraftPilot ($0.00)."""

from __future__ import annotations

SYNTHETIC_FALLBACK_SOURCE = "SYNTHETIC_OFFLINE_FALLBACK"

# Balanced 55-champion offline subset (11 primary picks per role) used ONLY if
# live/cached Riot Data Dragon JSON is unavailable.
SYNTHETIC_FALLBACK_RAW: list[dict[str, object]] = [
    # TOP (11)
    {"id": "KSante", "key": "897", "name": "K'Sante", "tags": ["Tank", "Fighter"], "info": {"attack": 8, "defense": 8, "magic": 7, "difficulty": 9}},
    {"id": "Aatrox", "key": "266", "name": "Aatrox", "tags": ["Fighter"], "info": {"attack": 8, "defense": 4, "magic": 3, "difficulty": 4}},
    {"id": "Renekton", "key": "58", "name": "Renekton", "tags": ["Fighter", "Tank"], "info": {"attack": 8, "defense": 5, "magic": 2, "difficulty": 3}},
    {"id": "Gnar", "key": "150", "name": "Gnar", "tags": ["Fighter", "Tank"], "info": {"attack": 6, "defense": 5, "magic": 5, "difficulty": 8}},
    {"id": "Rumble", "key": "68", "name": "Rumble", "tags": ["Fighter", "Mage"], "info": {"attack": 3, "defense": 6, "magic": 8, "difficulty": 10}},
    {"id": "Jax", "key": "24", "name": "Jax", "tags": ["Fighter"], "info": {"attack": 7, "defense": 5, "magic": 7, "difficulty": 5}},
    {"id": "Ornn", "key": "516", "name": "Ornn", "tags": ["Tank"], "info": {"attack": 5, "defense": 9, "magic": 3, "difficulty": 5}},
    {"id": "Ambessa", "key": "799", "name": "Ambessa", "tags": ["Fighter", "Assassin"], "info": {"attack": 9, "defense": 2, "magic": 0, "difficulty": 10}},
    {"id": "Gwen", "key": "887", "name": "Gwen", "tags": ["Fighter"], "info": {"attack": 7, "defense": 4, "magic": 5, "difficulty": 5}},
    {"id": "Camille", "key": "164", "name": "Camille", "tags": ["Fighter", "Assassin"], "info": {"attack": 8, "defense": 6, "magic": 3, "difficulty": 4}},
    {"id": "Sion", "key": "14", "name": "Sion", "tags": ["Tank", "Fighter"], "info": {"attack": 5, "defense": 9, "magic": 3, "difficulty": 5}},
    # JUNGLE (11)
    {"id": "Vi", "key": "254", "name": "Vi", "tags": ["Fighter", "Assassin"], "info": {"attack": 8, "defense": 5, "magic": 3, "difficulty": 4}},
    {"id": "Sejuani", "key": "113", "name": "Sejuani", "tags": ["Tank"], "info": {"attack": 5, "defense": 7, "magic": 6, "difficulty": 4}},
    {"id": "Maokai", "key": "57", "name": "Maokai", "tags": ["Tank", "Support"], "info": {"attack": 3, "defense": 8, "magic": 6, "difficulty": 3}},
    {"id": "LeeSin", "key": "64", "name": "Lee Sin", "tags": ["Fighter", "Assassin"], "info": {"attack": 8, "defense": 5, "magic": 3, "difficulty": 6}},
    {"id": "Viego", "key": "234", "name": "Viego", "tags": ["Fighter", "Assassin"], "info": {"attack": 6, "defense": 4, "magic": 2, "difficulty": 5}},
    {"id": "XinZhao", "key": "5", "name": "Xin Zhao", "tags": ["Fighter", "Tank"], "info": {"attack": 8, "defense": 6, "magic": 3, "difficulty": 2}},
    {"id": "Skarner", "key": "72", "name": "Skarner", "tags": ["Tank", "Fighter"], "info": {"attack": 7, "defense": 8, "magic": 5, "difficulty": 5}},
    {"id": "Nocturne", "key": "56", "name": "Nocturne", "tags": ["Fighter", "Assassin"], "info": {"attack": 9, "defense": 5, "magic": 2, "difficulty": 4}},
    {"id": "JarvanIV", "key": "59", "name": "Jarvan IV", "tags": ["Fighter", "Tank"], "info": {"attack": 6, "defense": 8, "magic": 3, "difficulty": 5}},
    {"id": "Lillia", "key": "876", "name": "Lillia", "tags": ["Fighter", "Mage"], "info": {"attack": 0, "defense": 2, "magic": 10, "difficulty": 8}},
    {"id": "Nidalee", "key": "76", "name": "Nidalee", "tags": ["Assassin", "Mage"], "info": {"attack": 5, "defense": 4, "magic": 7, "difficulty": 8}},
    # MID (11)
    {"id": "Azir", "key": "268", "name": "Azir", "tags": ["Mage", "Marksman"], "info": {"attack": 6, "defense": 3, "magic": 8, "difficulty": 9}},
    {"id": "Orianna", "key": "61", "name": "Orianna", "tags": ["Mage", "Support"], "info": {"attack": 4, "defense": 3, "magic": 9, "difficulty": 7}},
    {"id": "Ahri", "key": "103", "name": "Ahri", "tags": ["Mage", "Assassin"], "info": {"attack": 3, "defense": 4, "magic": 8, "difficulty": 5}},
    {"id": "Taliyah", "key": "163", "name": "Taliyah", "tags": ["Mage", "Support"], "info": {"attack": 1, "defense": 7, "magic": 8, "difficulty": 5}},
    {"id": "Sylas", "key": "517", "name": "Sylas", "tags": ["Mage", "Assassin"], "info": {"attack": 3, "defense": 4, "magic": 8, "difficulty": 5}},
    {"id": "Yone", "key": "777", "name": "Yone", "tags": ["Fighter", "Assassin"], "info": {"attack": 8, "defense": 4, "magic": 4, "difficulty": 8}},
    {"id": "Aurora", "key": "893", "name": "Aurora", "tags": ["Mage", "Assassin"], "info": {"attack": 3, "defense": 4, "magic": 8, "difficulty": 5}},
    {"id": "Syndra", "key": "134", "name": "Syndra", "tags": ["Mage"], "info": {"attack": 2, "defense": 3, "magic": 9, "difficulty": 8}},
    {"id": "Hwei", "key": "910", "name": "Hwei", "tags": ["Mage", "Support"], "info": {"attack": 7, "defense": 1, "magic": 8, "difficulty": 9}},
    {"id": "Corki", "key": "42", "name": "Corki", "tags": ["Marksman", "Mage"], "info": {"attack": 8, "defense": 3, "magic": 6, "difficulty": 6}},
    {"id": "Viktor", "key": "112", "name": "Viktor", "tags": ["Mage"], "info": {"attack": 2, "defense": 4, "magic": 10, "difficulty": 9}},
    # ADC (11)
    {"id": "Jinx", "key": "222", "name": "Jinx", "tags": ["Marksman"], "info": {"attack": 9, "defense": 2, "magic": 4, "difficulty": 6}},
    {"id": "Kaisa", "key": "145", "name": "Kai'Sa", "tags": ["Marksman", "Mage"], "info": {"attack": 8, "defense": 5, "magic": 3, "difficulty": 6}},
    {"id": "Ezreal", "key": "81", "name": "Ezreal", "tags": ["Marksman", "Mage"], "info": {"attack": 7, "defense": 2, "magic": 6, "difficulty": 7}},
    {"id": "Varus", "key": "110", "name": "Varus", "tags": ["Marksman", "Mage"], "info": {"attack": 7, "defense": 3, "magic": 4, "difficulty": 2}},
    {"id": "Ashe", "key": "22", "name": "Ashe", "tags": ["Marksman", "Support"], "info": {"attack": 7, "defense": 3, "magic": 2, "difficulty": 4}},
    {"id": "Kalista", "key": "429", "name": "Kalista", "tags": ["Marksman"], "info": {"attack": 8, "defense": 2, "magic": 4, "difficulty": 7}},
    {"id": "Xayah", "key": "498", "name": "Xayah", "tags": ["Marksman"], "info": {"attack": 10, "defense": 6, "magic": 1, "difficulty": 5}},
    {"id": "Caitlyn", "key": "51", "name": "Caitlyn", "tags": ["Marksman"], "info": {"attack": 8, "defense": 2, "magic": 2, "difficulty": 6}},
    {"id": "Jhin", "key": "202", "name": "Jhin", "tags": ["Marksman", "Mage"], "info": {"attack": 10, "defense": 2, "magic": 6, "difficulty": 6}},
    {"id": "Lucian", "key": "236", "name": "Lucian", "tags": ["Marksman", "Assassin"], "info": {"attack": 8, "defense": 5, "magic": 3, "difficulty": 6}},
    {"id": "Sivir", "key": "15", "name": "Sivir", "tags": ["Marksman"], "info": {"attack": 9, "defense": 3, "magic": 1, "difficulty": 4}},
    # SUPPORT (11)
    {"id": "Nautilus", "key": "111", "name": "Nautilus", "tags": ["Tank", "Support"], "info": {"attack": 4, "defense": 6, "magic": 6, "difficulty": 6}},
    {"id": "Rell", "key": "526", "name": "Rell", "tags": ["Tank", "Support"], "info": {"attack": 0, "defense": 0, "magic": 0, "difficulty": 0}},
    {"id": "Alistar", "key": "12", "name": "Alistar", "tags": ["Tank", "Support"], "info": {"attack": 6, "defense": 9, "magic": 5, "difficulty": 7}},
    {"id": "Rakan", "key": "497", "name": "Rakan", "tags": ["Support"], "info": {"attack": 2, "defense": 4, "magic": 8, "difficulty": 5}},
    {"id": "Leona", "key": "89", "name": "Leona", "tags": ["Tank", "Support"], "info": {"attack": 4, "defense": 8, "magic": 3, "difficulty": 4}},
    {"id": "Braum", "key": "201", "name": "Braum", "tags": ["Tank", "Support"], "info": {"attack": 3, "defense": 9, "magic": 4, "difficulty": 3}},
    {"id": "Thresh", "key": "412", "name": "Thresh", "tags": ["Support", "Tank"], "info": {"attack": 5, "defense": 6, "magic": 6, "difficulty": 7}},
    {"id": "Renata", "key": "888", "name": "Renata Glasc", "tags": ["Support", "Mage"], "info": {"attack": 2, "defense": 6, "magic": 9, "difficulty": 8}},
    {"id": "Lulu", "key": "117", "name": "Lulu", "tags": ["Support", "Mage"], "info": {"attack": 4, "defense": 5, "magic": 7, "difficulty": 5}},
    {"id": "Poppy", "key": "78", "name": "Poppy", "tags": ["Tank", "Fighter"], "info": {"attack": 6, "defense": 7, "magic": 2, "difficulty": 6}},
    {"id": "Nami", "key": "267", "name": "Nami", "tags": ["Support", "Mage"], "info": {"attack": 4, "defense": 3, "magic": 7, "difficulty": 5}},
]

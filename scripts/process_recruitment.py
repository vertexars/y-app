"""
Process Arknights game data into recruitment_data.json.

Sources:
  - character_table.json  (operator stats, tags, profession, position)
  - gacha_table.json      (recruitDetail – list of recruitable operators)

Output:
  recruitment_data.json   (compact array for the recruitment tag calculator)

Usage:
  python process_recruitment.py <character_table> <gacha_table> <output>
"""
import json
import re
import sys

# ── Profession code → display tag name ────────────────────────────────
PROFESSION_MAP = {
    "WARRIOR": "Guard",
    "SNIPER": "Sniper",
    "CASTER": "Caster",
    "MEDIC": "Medic",
    "SUPPORT": "Supporter",
    "SPECIAL": "Specialist",
    "TANK": "Defender",
    "PIONEER": "Vanguard",
}

# ── Position normalization ────────────────────────────────────────────
POSITION_MAP = {
    "MELEE": "Melee",
    "RANGED": "Ranged",
    "ALL": "Melee",
}


def extract_recruitable_names(gacha_data: dict) -> set | None:
    """Parse recruitDetail from gacha_table to get recruitable operator names."""
    recruit_detail = gacha_data.get("recruitDetail", "")
    if not recruit_detail:
        for key in gacha_data:
            if isinstance(gacha_data[key], str) and "★" in gacha_data[key]:
                recruit_detail = gacha_data[key]
                break

    if not recruit_detail:
        print("WARNING: Could not find recruitDetail.", file=sys.stderr)
        return None

    cleaned = re.sub(r'<[^>]*>', '', recruit_detail)
    names = set()
    for part in re.split(r'[/\n]', cleaned):
        name = part.strip().strip('★').strip()
        if name and not name.startswith('★') and len(name) > 1:
            names.add(name)
    return names


def process(char_path: str, gacha_path: str, output_path: str):
    with open(char_path, 'r', encoding='utf-8') as f:
        char_data = json.load(f)
    with open(gacha_path, 'r', encoding='utf-8') as f:
        gacha_data = json.load(f)

    recruitable_names = extract_recruitable_names(gacha_data)
    results = []

    for char_id, char in char_data.items():
        if not isinstance(char, dict):
            continue
        name = char.get("name", "")
        if not name:
            continue
        if recruitable_names is not None and name not in recruitable_names:
            continue

        rarity_raw = char.get("rarity", -1)
        if isinstance(rarity_raw, str):
            match = re.search(r'(\d+)', rarity_raw)
            rarity = int(match.group(1)) if match else -1
        else:
            rarity = rarity_raw + 1

        if rarity < 1 or rarity > 6:
            continue

        profession_tag = PROFESSION_MAP.get(char.get("profession", ""), "")
        if not profession_tag:
            continue
        position_tag = POSITION_MAP.get(char.get("position", ""), "")
        if not position_tag:
            continue

        tag_list = char.get("tagList") or []
        tags = [profession_tag, position_tag] + list(tag_list)

        if rarity == 6:
            tags.append("Top Operator")
        elif rarity == 5:
            tags.append("Senior Operator")
        elif rarity == 1:
            tags.append("Robot")

        results.append({"name": name, "rarity": rarity, "tags": tags})

    results.sort(key=lambda x: (-x["rarity"], x["name"]))

    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    rarity_counts = {}
    for op in results:
        rarity_counts[op["rarity"]] = rarity_counts.get(op["rarity"], 0) + 1

    print(f"Generated {len(results)} recruitable operators:")
    for r in sorted(rarity_counts.keys(), reverse=True):
        print(f"  {r}★: {rarity_counts[r]}")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        print(f"Usage: {sys.argv[0]} <character_table.json> <gacha_table.json> <output.json>")
        sys.exit(1)
    process(sys.argv[1], sys.argv[2], sys.argv[3])

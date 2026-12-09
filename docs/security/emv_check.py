"""ЛЗ 7. RAID журналындағы EMV қосындысын тексереді.

Пайдалану: python docs/security/emv_check.py
"""

from pathlib import Path

# Ықтималдық × әсер сағат. Әр жол RAID-тегі R жазбасымен бірдей болуы керек.
RISKS = {
    "R01": (0.20, 16),
    "R02": (0.60, 20),
    "R03": (0.45, 16),
    "R04": (0.50, 18),
    "R05": (0.35, 8),
    "R06": (0.15, 12),
    "R07": (0.55, 12),
    "R08": (0.25, 8),
    "R09": (0.30, 6),
    "R10": (0.35, 10),
    "R11": (0.30, 10),
    "R12": (0.20, 12),
    "R13": (0.50, 4),
    "R14": (0.30, 8),
    "R15": (0.10, 6),
    "R16": (0.55, 6),
    "R17": (0.25, 4),
    "R18": (0.70, 6),
    "R19": (0.25, 8),
    "R20": (0.50, 10),
    "R21": (0.40, 10),
    "R22": (0.20, 6),
    "R23": (0.30, 8),
}

LAB5_RESERVE = 54.0
ROOT = Path(__file__).resolve().parent
RAID = ROOT / "raid.md"


def emv(probability, impact):
    return round(probability * impact + 1e-9, 2)


def main():
    total = 0.0
    text = RAID.read_text(encoding="utf-8")
    ranked = []
    for risk_id, (probability, impact) in RISKS.items():
        value = emv(probability, impact)
        total += value
        needle = f"{risk_id}: ықтималдық {probability:.2f}, әсер {impact} сағат, EMV {value:.2f} сағат"
        if needle not in text:
            raise SystemExit(f"RAID ішінде жол жоқ: {needle}")
        ranked.append((value, risk_id))
    total = round(total, 2)
    if f"Жалпы EMV: {total:.2f} сағат" not in text:
        raise SystemExit(f"Жалпы EMV жазылмаған: {total:.2f}")
    gap = round(total - LAB5_RESERVE, 2)
    if f"Айырма: {gap:.2f} сағат" not in text:
        raise SystemExit(f"Айырма жазылмаған: {gap:.2f}")
    ranked.sort(reverse=True)
    print(f"Тәуекел: {len(RISKS)}")
    print(f"Жалпы EMV: {total:.2f} сағат")
    print(f"ЛЗ 5 резерві: {LAB5_RESERVE:.2f} сағат")
    print(f"Айырма: {gap:.2f} сағат")
    print("Топ-5:")
    for value, risk_id in ranked[:5]:
        print(f"  {risk_id} {value:.2f}")


if __name__ == "__main__":
    main()

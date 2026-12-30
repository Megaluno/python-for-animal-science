"""Simulate the practice herd used in the book. Everything here is invented (seed 2026)."""
import csv
import json
import random
from datetime import date, timedelta
from pathlib import Path

random.seed(2026)
OUT = Path(__file__).resolve().parent.parent / "data"
BREEDS = {"Holstein": (41, 215, 8200), "Angus": (36, 230, 2100), "N'Dama": (20, 110, 900)}
N_SNP = 60

snps = []
for i in range(N_SNP):
    chrom = i // 20 + 1
    a1, a2 = random.choice(["AG", "CT", "AC", "GT", "GA", "TC"])
    snps.append([f"snp{i + 1:03}", chrom, 500_000 + (i % 20) * 2_400_000 + random.randint(0, 900_000), a1, a2])
freq = {b: [min(.95, max(.03, random.betavariate(1.4, 1.4))) for _ in range(N_SNP)] for b in BREEDS}
for b, p in zip(BREEDS, (.65, .40, .12)):
    freq[b][6] = p          # snp007 is the planted growth marker
effect = {6: 9.0, 24: 4.0, 47: -5.0}   # kg of weaning weight per copy

animals, geno = [], {}
def add(aid, breed, sex, sire, dam, born, g):
    bw, ww, milk = BREEDS[breed]
    genetic = sum(e * g[k] for k, e in effect.items())
    birth = round(random.gauss(bw + (2 if sex == "M" else 0), 3), 1)
    wean = round(random.gauss(ww + genetic + (14 if sex == "M" else 0), 9), 1)
    y = round(random.gauss(milk, milk * .12)) if sex == "F" and born.year < 2023 else ""
    animals.append([aid, breed, sex, sire, dam, born.isoformat(), birth, wean, y])
    geno[aid] = g

n = 1
for breed in BREEDS:
    founders = {"M": [], "F": []}
    for sex, k in (("M", 4), ("F", 12)):
        for _ in range(k):
            aid = f"BT{n:03}"; n += 1
            g = [sum(random.random() < p for _ in "ab") for p in freq[breed]]
            add(aid, breed, sex, "", "", date(2019, 1, 1) + timedelta(random.randint(0, 700)), g)
            founders[sex].append(aid)
    for d, dam in enumerate(founders["F"] * 2):
        sire = founders["M"][d % 4 if d < 12 else (d + 1) % 4]
        g = [(random.random() < geno[sire][j] / 2) + (random.random() < geno[dam][j] / 2) for j in range(N_SNP)]
        aid = f"BT{n:03}"; n += 1
        add(aid, breed, random.choice("MF"), sire, dam, date(2022 if d < 12 else 2023, 2, 1) + timedelta(random.randint(0, 80)), g)

def write(name, header, rows):
    with open(OUT / name, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(header); w.writerows(rows)

H = ["animal_id", "breed", "sex", "sire", "dam", "birth_date", "birth_weight", "weaning_weight", "milk_yield"]
write("herd.csv", H, animals)
write("snps.csv", ["snp_id", "chrom", "pos", "allele1", "allele2"], snps)
G = [[a[0]] + [("" if random.random() < (.15 if j == 11 else .01) else x) for j, x in enumerate(geno[a[0]])] for a in animals]
write("genotypes.csv", ["animal_id"] + [s[0] for s in snps], G)

messy = [list(r) for r in random.sample(animals, 40)]
for r in random.sample(messy, 5): r[1] = {"Holstein": "holstein ", "Angus": "ANGUS", "N'Dama": "NDama"}[r[1]]
for r in random.sample(messy, 4): r[7] = random.choice(["NA", "-9", "missing"])
messy[3][6] = 420.0        # decimal point lost
messy += [list(messy[5]), list(messy[9])]
write("herd_messy.csv", H, messy)

rows = []
for a in animals:
    if a[8] != "" and a[1] == "Holstein":
        peak = a[8] / 230
        for month in range(1, 11):
            t = month * 30
            rows.append([a[0], month, round(max(2, peak * (t / 45) ** .2 * 2.718 ** (.2 - .0028 * (t - 45)) + random.gauss(0, 1.1)), 1)])
write("milk_tests.csv", ["animal_id", "month", "milk_kg"], rows)

def orf(codons):
    sense = [a + b + c for a in "ACGT" for b in "ACGT" for c in "ACGT" if a + b + c not in ("TAA", "TAG", "TGA")]
    return "ATG" + "".join(random.choice(sense) for _ in range(codons)) + random.choice(["TAA", "TAG", "TGA"])
with open(OUT / "genes.fasta", "w") as f:
    for i, k in enumerate((40, 55, 32, 70, 25), 1):
        s = "".join(random.choice("ACGT") for _ in range(12)) + orf(k) + "".join(random.choice("ACGT") for _ in range(9))
        f.write(f">toy_gene{i} simulated cattle gene {i}\n" + "\n".join(s[j:j + 60] for j in range(0, len(s), 60)) + "\n")
(OUT / "insulin.fasta").write_text(">INS_BOVIN Insulin, Bos taurus (UniProt P01317)\nMALWTRLRPLLALLALWPPPPARAFVNQHLCGSHLVEALYLVCGERGFFYTPKARREVEG\nPQVGALELAGGPGAGGLEGPPQKRGIVEQCCASVCSLYQLENYCN\n")
with open(OUT / "small.vcf", "w") as f:
    ids = [a[0] for a in animals[:6]]
    f.write("##fileformat=VCFv4.2\n##source=simulated\n#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\t" + "\t".join(ids) + "\n")
    for j, s in enumerate(snps[:20]):
        gt = [["0/0", "0/1", "1/1"][geno[i][j]] if random.random() > .04 else "./." for i in ids]
        q = random.randint(12, 99)
        f.write(f"{s[1]}\t{s[2]}\t{s[0]}\t{s[3]}\t{s[4]}\t{q}\t{'PASS' if q >= 30 else 'LowQual'}\t.\tGT\t" + "\t".join(gt) + "\n")
(OUT / "field_notes.txt").write_text("""2024-03-04 BT017 calved, calf BT081, 38.5 kg
2024-03-06 BT022 lame, left hind foot
2024-03-06 BT019 calved, calf BT085, 41.0 kg
2024-04-11 BT033 sold to farm 12
2024-04-15 BT021 calved, calf BT090, 36.2 kg
2024-05-02 BT022 recovered
""")
files = sorted(p.name for p in OUT.iterdir() if p.name != "files.json")
(OUT / "files.json").write_text(json.dumps(files))
print(len(animals), "animals;", files)

# ---------- Part II ----------
rnd = random.Random(77)
feeds = {"control": 0.0, "legume": 0.06, "mineral": 0.01, "protein": 0.10}
rows = []
for block in range(1, 13):
    pen = rnd.gauss(0, 0.12)
    order = list(feeds); rnd.shuffle(order)
    for f in order:
        rows.append([f"P{block:02}", f, round(0.95 + pen + feeds[f] + rnd.gauss(0, 0.05), 3)])
write("feeding_trial.csv", ["block", "feed", "gain"], rows)

import math
rows, level = [], 0.0
for d in range(3 * 365 + 1):
    day = date(2023, 1, 1) + timedelta(d)
    temp = 9 - 11 * math.cos(2 * math.pi * (d - 20) / 365.25) + rnd.gauss(0, 3)
    level = 0.8 * level + rnd.gauss(0, 6)
    milk = 1050 + 0.06 * d + 45 * math.sin(2 * math.pi * (d - 60) / 365.25) - 5 * max(0, temp - 20) + level
    rows.append([day.isoformat(), round(milk, 1) if rnd.random() > 0.012 else "", round(temp, 1)])
write("herd_milk_daily.csv", ["date", "milk_kg", "temp_c"], rows)

farms = []
for i in range(1, 61):
    lat, lon = 9.2 + 1.6 * rnd.random(), 7.1 + 2.0 * rnd.random()
    far = math.hypot((lat - 10.2) * 110.6, (lon - 8.5) * 109.6)
    n = rnd.randint(20, 160)
    risk = 0.03 + 0.45 * math.exp(-(far / 22) ** 2)
    farms.append([f"F{i:02}", round(lat, 4), round(lon, 4), n, sum(rnd.random() < risk for _ in range(n))])
write("farms.csv", ["farm", "lat", "lon", "animals", "cases"], farms)
trade = {}
for f in farms:
    near = sorted((g for g in farms if g is not f), key=lambda g: math.hypot(f[1] - g[1], f[2] - g[2]))
    for g in rnd.sample(near[:8], rnd.randint(0, 2)) + (rnd.sample(farms, 1) if rnd.random() < .15 else []) + ([farms[6]] if rnd.random() < .3 else []):
        if g is not f: trade[(f[0], g[0])] = trade.get((f[0], g[0]), 0) + rnd.randint(1, 15)
write("trade.csv", ["seller", "buyer", "animals"], [[a, b, n] for (a, b), n in sorted(trade.items())])
files = sorted(p.name for p in OUT.iterdir() if p.name != "files.json")
(OUT / "files.json").write_text(json.dumps(files))

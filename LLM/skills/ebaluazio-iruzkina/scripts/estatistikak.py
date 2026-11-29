"""Noten estatistikak kalkulatzen ditu.

Erabilera: python estatistikak.py 7 8.5 6 9
Irteera: JSON (batez bestekoa, min, max, desbideratzea, kopurua)
"""
import json
import statistics
import sys

try:
    notak = [float(n.replace(",", ".")) for n in sys.argv[1:]]
except ValueError:
    print(json.dumps({"errorea": "Notek zenbakiak izan behar dute"}))
    sys.exit(1)

if not notak:
    print(json.dumps({"errorea": "Ez da notarik eman"}))
    sys.exit(1)

if any(n < 0 or n > 10 for n in notak):
    print(json.dumps({"errorea": "Notek 0 eta 10 artean egon behar dute"}))
    sys.exit(1)

print(json.dumps({
    "kopurua": len(notak),
    "batez_bestekoa": round(statistics.mean(notak), 2),
    "min": min(notak),
    "max": max(notak),
    "desbideratzea": round(statistics.pstdev(notak), 2),
}, ensure_ascii=False))

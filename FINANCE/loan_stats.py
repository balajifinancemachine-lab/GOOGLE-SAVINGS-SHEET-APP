import json

with open(r"C:\Users\JMD\Documents\google savings\FINANCE\consolidated_loans.json", encoding="utf-8") as f:
    data = json.load(f)

loans = data["all_loans"]
print(f"Total loans: {len(loans)}")

active_loans = [l for l in loans if l["balance"] > 0]
closed_loans = [l for l in loans if l["balance"] <= 0]
total_disbursed = sum(l["given"] for l in loans)
total_repayment = sum(l["total"] for l in loans)
total_balance = sum(l["balance"] for l in loans)

print(f"Active loans: {len(active_loans)}")
print(f"Closed loans: {len(closed_loans)}")
print(f"Total Disbursed: ₹{total_disbursed:,.2f}")
print(f"Total Repayment Target: ₹{total_repayment:,.2f}")
print(f"Total Outstanding Balance: ₹{total_balance:,.2f}")

# Agents breakdown
agents = {}
for l in loans:
    ag = l["agent"] or "UNASSIGNED"
    agents[ag] = agents.get(ag, 0) + 1
print("Agents distribution:", agents)

# Line breakdown
lines = {}
for l in loans:
    ln = l["line"] or "UNKNOWN"
    lines[ln] = lines.get(ln, 0) + 1
print("Line (A/B) distribution:", lines)

# Type breakdown
types = {}
for l in loans:
    tp = l["type"] or "D"
    types[tp] = types.get(tp, 0) + 1
print("Type (D/M) distribution:", types)

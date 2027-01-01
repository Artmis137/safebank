#!/usr/bin/env bash
# Démo des trois décisions anti-fraude. Usage : bash scripts/demo_fraud.sh [URL de la gateway]
URL=${1:-http://localhost:8080}
compte() { curl -s -X POST $URL/accounts -H 'Content-Type: application/json' -d "{\"owner\":\"$1\",\"initial_balance\":\"$2\"}" | python3 -c 'import sys,json;print(json.load(sys.stdin)["id"])'; }
virement() { printf '%-28s' "$4"; curl -s -X POST $URL/transfers -H 'Content-Type: application/json' -d "{\"from_account_id\":\"$1\",\"to_account_id\":\"$2\",\"amount\":\"$3\"}" | python3 -c 'import sys,json;d=json.load(sys.stdin);print(d["amount"],d["status"],"score =",d["fraud_score"])'; }
solde() { curl -s $URL/accounts/$1 | python3 -c 'import sys,json;d=json.load(sys.stdin);print("Solde",d["owner"],":",d["balance"])'; }
A=$(compte Alice 10000.00); B=$(compte Bob 0); C=$(compte Chloe 1600.00)
virement $A $B 50.00   "Petit virement"
virement $A $C 1500.00 "Gros montant, nouveau"
virement $C $B 1500.00 "Gros montant, compte vidé"
solde $A; solde $B; solde $C

# SafeBank

Mini-banque en ligne en microservices : ouvrir des comptes, faire des virements, consulter l'historique. Chaque virement est contrôlé par un service anti-fraude avant d'être exécuté.

Projet de Programmation distribuée, M1 MLSD, Université Paris Cité, par Mamadou Nimaga et Billal El Hachlaf.

## Architecture

```text
Client
  │
  ▼
Istio Gateway                 seule entrée du cluster
  │
  ▼
account-service (8000) ─────► fraud-service (8001)     REST, POST /score
  │            │
  │            └────────────► PostgreSQL (5432)        volume persistant
  │
  └ ─ ─ ─ ► Redis ─ ─ ► notification-service           en local seulement
```

| Service | Rôle |
| --- | --- |
| `account-service` | Comptes, soldes, virements, historique. Seul service exposé par la gateway. |
| `fraud-service` | Calcule un score de risque et décide : accepter, mettre en attente ou refuser. |
| `notification-service` | Lit les événements de virement dans Redis et les affiche. |

**Technologies** : Python 3.12, FastAPI, uv, PostgreSQL 16, Redis, Docker, Kubernetes (minikube et GKE), Istio.

## Ce qui est réalisé

| Étape du sujet | Réalisation | Preuve |
| --- | --- | --- |
| Un service (10/20) | Images non root sur Docker Hub, Deployment et Service | [pods](docs/captures/k8s-all-runing.png) |
| Gateway (12/20) | Istio Gateway et VirtualService | [virement par la gateway](docs/captures/gateway-transfer-accepted.png) |
| Deux services reliés (14/20) | Appel REST, adresse dans une ConfigMap, erreur 503 si `fraud-service` est arrêté | [décisions](docs/captures/fraud-rules-demo.png), [503](docs/captures/gateway-fraud-down-503.png) |
| Base de données (16/20) | PostgreSQL avec volume persistant, virement dans une seule transaction | [persistance](docs/captures/postgres-transfers.png) |
| Sécurité (18/20) | mTLS strict, RBAC, Secrets hors de Git, double authentification Docker Hub | [cluster](docs/captures/k8s-security.png), [Docker Hub](docs/captures/docker-hub-security.png) |
| Cloud (20/20) | Déploiement sur GKE, accessible par une IP publique | [cluster](docs/captures/gke-console.png), [virement](docs/captures/gke-public-ip-itransfert.png) |

Le cluster GKE a été supprimé après les tests. Le virement sur GKE date d'avant l'ajout des règles anti-fraude, d'où son score de 0.

## Lancer le projet sur minikube

Prérequis : Docker, minikube, kubectl et istioctl.

```bash
# 1. Cluster et service mesh
minikube start --cpus=2 --memory=5000 --driver=docker
istioctl install --set profile=demo -y

# 2. Namespace et mot de passe de la base (secret.yaml est ignoré par Git)
kubectl apply -f k8s/namespace.yaml
sed 's/<A_REMPLACER>/choisir-un-mot-de-passe/' k8s/postgres/secret.example.yaml > k8s/postgres/secret.yaml
kubectl apply -f k8s/postgres/secret.yaml

# 3. Sécurité, base de données, services, gateway
kubectl apply -f k8s/security/
kubectl apply -f k8s/postgres/pvc.yaml -f k8s/postgres/deployment.yaml -f k8s/postgres/service.yaml
kubectl apply -f k8s/fraud-service/ -f k8s/account-service/ -f k8s/gateway/
kubectl wait --for=condition=Ready pod --all -n safebank --timeout=300s
```

Ne pas appliquer le dossier `k8s/postgres/` en entier : le fichier d'exemple écraserait le vrai Secret.

Ouvrir l'accès à la gateway dans un premier terminal :

```bash
kubectl port-forward -n istio-system svc/istio-ingressgateway 8080:80
```

Puis jouer la démonstration dans un second :

```bash
bash scripts/demo_fraud.sh http://localhost:8080
```

```text
Petit virement              50.00 ACCEPTED score = 20
Gros montant, nouveau       1500.00 PENDING_REVIEW score = 60
Gros montant, compte vidé   1500.00 REJECTED score = 80
Solde Alice : 9950.00
Solde Bob : 50.00
Solde Chloe : 1600.00
```

La documentation interactive de l'API est sur <http://localhost:8080/docs>.

## Lancer les services sans Kubernetes

Chaque service se lance depuis la racine du dépôt, dans son propre terminal, avec [uv](https://docs.astral.sh/uv/). Sans `DATABASE_URL`, les données restent en mémoire.

```bash
cd services/fraud-service && uv run uvicorn app.main:app --port 8001
cd services/account-service && uv run uvicorn app.main:app --port 8000
```

Pour voir aussi les notifications :

```bash
docker run --rm -p 6379:6379 redis:7-alpine
cd services/notification-service && uv run python main.py
```

## API

| Route | Rôle |
| --- | --- |
| `GET /health` | État du service |
| `POST /accounts` | Ouvrir un compte |
| `GET /accounts`, `GET /accounts/{id}` | Consulter les comptes |
| `POST /transfers` | Faire un virement |
| `GET /accounts/{id}/transfers` | Historique d'un compte |

`POST /transfers` renvoie :

- **201** avec le statut `ACCEPTED`, `PENDING_REVIEW` ou `REJECTED` ; seul `ACCEPTED` bouge l'argent ;
- **404** si un compte n'existe pas ;
- **422** si le montant est invalide, le solde insuffisant ou les deux comptes identiques ;
- **503** si `fraud-service` ne répond pas.

Les règles de score sont décrites dans le [README de fraud-service](services/fraud-service/README.md).

## Tests

```bash
cd services/account-service && uv run pytest    # 36 tests, 4 ignorés sans PostgreSQL
cd services/fraud-service && uv run pytest      # 17 tests
```

Les 4 tests restants vérifient la transaction et les virements simultanés sur un vrai PostgreSQL :

```bash
docker run --rm -d --name pg-test -p 5433:5432 -e POSTGRES_PASSWORD=test postgres:16-alpine
cd services/account-service
TEST_DATABASE_URL=postgresql://postgres:test@localhost:5433/postgres uv run pytest
docker stop pg-test
```

## Organisation du dépôt

```text
services/   code des trois services
k8s/        fichiers Kubernetes : services, postgres, gateway, security
scripts/    démonstration des trois décisions anti-fraude
docs/       sujet, documents de cadrage et captures
```

## Limites

- L'API n'a pas d'authentification et la gateway est en HTTP.
- Redis et `notification-service` ne sont pas déployés dans le cluster.
- Un virement en attente ne peut pas encore être validé ou refusé à la main.

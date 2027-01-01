<h1 align="center">Quote of the Day</h1>

<p align="center"><strong>One quote a day. A whole Kubernetes cluster to deliver it.</strong></p>

![The Quote of the Day page showing a quote by Albert Einstein](docs/screenshot.png)

<br>

Showing one sentence a day could be a text file. Here it gets a FastAPI app, a PostgreSQL database, an autoscaler and a job that wakes up at midnight to turn the page.

> [!NOTE]
> The app itself is vibe coded, so it may have some bugs and rough edges. The Docker, Docker Compose and Kubernetes setup is all built by hand.
>
> Found a problem in either part, or see something to improve? Feel free to open an issue, or fix it and send a pull request.

<br>

<h3 align="center">Choose your show</h3>

<table align="center">
  <tr>
    <td align="center" width="270">
      <br>
      <strong>The Rehearsal</strong>
      <br><br>
      Work on the code
      <br><br>
      <a href="#run-locally-for-development">Local Python</a>
      <br><br>
    </td>
    <td align="center" width="270">
      <br>
      <strong>Preview Night</strong>
      <br><br>
      See it working quickly
      <br><br>
      <a href="#run-with-docker-compose">Docker Compose</a>
      <br><br>
    </td>
    <td align="center" width="270">
      <br>
      <strong>Opening Night</strong>
      <br><br>
      Run the full setup
      <br><br>
      <a href="#deploy-to-kubernetes">Kubernetes</a>
      <br><br>
    </td>
  </tr>
</table>

<br><br>

## Architecture

![Architecture diagram. Visitors reach the web pods through a NodePort Service. The autoscaler keeps the Deployment between 2 and 5 pods using CPU readings from Metrics Server. The web pods and a nightly CronJob reach PostgreSQL through a headless Service.](docs/architecture.svg)

<br><br>

## Project structure

```text
.
├── app/                  # FastAPI app: routes, models, database, settings
├── data/quotes.yaml      # The 365 quotes
├── docs/                 # Images used in this README
├── k8s/                  # Kubernetes manifests
├── scripts/              # Database seeding and quote rotation
├── templates/index.html  # Web page
├── Dockerfile
├── docker-compose.yaml
├── requirements.txt
└── .env.example          # Settings for local development
```

<br><br>

## Run with Docker Compose

You need Docker with Compose, and ports 80 and 5432 free.

```sh
git clone https://github.com/ParthVitnor/quote-of-the-day-k8s.git
cd quote-of-the-day-k8s
docker compose up -d
```

Open <http://localhost>.

<br>

To stop it:

```sh
docker compose down
```

<br>

Compose uses the published image `parth2109/quote-of-the-day:1.0`, and its database has no named volume, so data does not carry over after `docker compose down`.

<br><br>

## Deploy to Kubernetes

You need `kubectl` and a cluster running Kubernetes 1.27 or newer (the CronJob uses `timeZone`), with a default StorageClass.

Get the code, then run all the commands from this folder:

```sh
git clone https://github.com/ParthVitnor/quote-of-the-day-k8s.git
cd quote-of-the-day-k8s
```

<br>

### 1. Create the namespace and credentials

```sh
kubectl apply -f k8s/namespace.yaml

kubectl create secret generic postgres-secret \
  --namespace quote-of-the-day-ns \
  --from-literal=DB_USER=quoteuser \
  --from-literal=DB_PASSWORD=changeme
```

- `changeme` is only suitable for local testing.
- To use different credentials, also update `DATABASE_URL` in `k8s/configmap.yaml`. PostgreSQL is set up from the Secret, but the app connects with `DATABASE_URL`, so the two must match.

<br>

### 2. Deploy the database

```sh
kubectl apply -f k8s/configmap.yaml

kubectl apply -f k8s/postgres-service.yaml -f k8s/postgres-statefulset.yaml

kubectl rollout status statefulset/postgres-statefulset -n quote-of-the-day-ns
```

<br>

### 3. Deploy the app

```sh
kubectl apply -f k8s/deployment.yaml -f k8s/frontend-service.yaml

kubectl apply -f k8s/cronjob.yaml -f k8s/hpa.yaml

kubectl rollout status deployment/quotes-deployment -n quote-of-the-day-ns
```

<br>

### 4. Open the app

On a cluster that exposes NodePorts on your machine, open <http://localhost:31000>.

<br>

Otherwise, forward a port and open <http://localhost:8080>:

```sh
kubectl port-forward -n quote-of-the-day-ns service/quote-web-app-service 8080:80
```

<br>

### 5. Turn on autoscaling

The autoscaler can't see CPU usage without [Metrics Server](https://github.com/kubernetes-sigs/metrics-server).

Check whether your cluster already has it:

```sh
kubectl get deployment metrics-server -n kube-system
```

<br>

If it's not found, install the latest release from its official download link, [components.yaml](https://github.com/kubernetes-sigs/metrics-server/releases/latest/download/components.yaml):

```sh
kubectl apply -f https://github.com/kubernetes-sigs/metrics-server/releases/latest/download/components.yaml
```

<br>

On a local cluster such as Docker Desktop or kind, Metrics Server may not become ready because it doesn't trust the cluster's self-signed certificates.

This turns that check off. Use it only for local testing:

```sh
kubectl patch deployment metrics-server -n kube-system --type=json \
  -p '[{"op":"add","path":"/spec/template/spec/containers/0/args/-","value":"--kubelet-insecure-tls"}]'
```

<br>

Wait a minute or two, then check the autoscaler:

```sh
kubectl get hpa -n quote-of-the-day-ns
```

`TARGETS` should show a percentage, such as `cpu: 5%/70%`. If it stays at `<unknown>`, Metrics Server isn't working yet.

<br>

### Meet the cast

| File in `k8s/`              | Role                                                                                      |
| --------------------------- | ----------------------------------------------------------------------------------------- |
| `namespace.yaml`            | **The venue.** The `quote-of-the-day-ns` namespace, where everything lives.               |
| `deployment.yaml`           | **The performers.** The web app pods, which wait for PostgreSQL before going on.          |
| `frontend-service.yaml`     | **The front door.** A NodePort Service on port 31000.                                     |
| `hpa.yaml`                  | **The casting director.** Runs 2 to 5 pods, aiming for 70% CPU utilization.               |
| `cronjob.yaml`              | **The night shift.** Changes the quote at midnight, `Asia/Kolkata` time.                  |
| `postgres-statefulset.yaml` | **The memory.** PostgreSQL with a 1Gi persistent volume.                                  |
| `postgres-service.yaml`     | **The address book.** A headless Service that gives the database the hostname `postgres`. |
| `configmap.yaml`            | **The script notes.** Database connection settings and timezone.                          |
| `secrets.example.yaml`      | **The understudy.** A Secret template, if you prefer a file to the command in step 1.     |

<br>

### Remove everything

This deletes the whole namespace, including the database and its volume claim:

```sh
kubectl delete namespace quote-of-the-day-ns
```

<br><br>

## Run locally for development

You need Python 3.12 and Docker, which is used here only for the database.

```sh
git clone https://github.com/ParthVitnor/quote-of-the-day-k8s.git
cd quote-of-the-day-k8s

python3.12 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
docker compose up -d postgres

uvicorn app.main:app --reload
```

Open <http://localhost:8000>.

The `.env` file is required, because the built-in default for `DATABASE_URL` uses a database driver that is not in `requirements.txt`.

<br><br>

## License

Released under the [MIT License](LICENSE).

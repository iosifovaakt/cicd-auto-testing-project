# CI/CD Automated Testing Demo

Project topic: integration of automated testing into a CI/CD pipeline.

Pipeline:

GitHub → Jenkins → pytest → Docker Build

## Local run

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Open: http://localhost:5000

## Tests

```bash
pytest -v
```

## Docker

```bash
docker build -t cicd-task-manager:1.0 .
docker run -d --name cicd-task-manager -p 5000:5000 cicd-task-manager:1.0
```

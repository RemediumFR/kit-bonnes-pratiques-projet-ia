# Image de développement du backend.
# Construite et lancée par docker-compose.yml (service `backend`), et vérifiée
# par la CI (ci-backend.yml, dernière étape).

# Version de Python figée (CLAUDE.md : Python 3.12), image Debian minimale.
# <à adapter : dernière version corrective de Python 3.12, à vérifier au moment
# de l'installation.>
FROM python:3.12.16-slim-bookworm

# Pas de fichiers .pyc ; journaux affichés sans délai.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    # Environnement Python hors de /app : le dossier du code peut être monté
    # depuis le poste sans masquer les dépendances installées.
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    # uv utilise le Python de l'image, il n'en télécharge pas d'autre.
    UV_PYTHON_DOWNLOADS=never \
    UV_LINK_MODE=copy \
    PATH="/opt/venv/bin:$PATH"

# uv en version figée (même version qu'en CI).
RUN pip install --no-cache-dir uv==0.13.5

WORKDIR /app

# Dépendances d'abord, exactement celles de uv.lock (--frozen) : cette étape
# n'est refaite que si elles changent. Sans les outils de développement
# (--no-dev) : tests et vérifications se lancent avec uv sur le poste et en CI.
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-cache

COPY . .

# L'application ne tourne pas en administrateur (root) dans le conteneur.
RUN useradd --create-home --uid 1000 app
USER app

EXPOSE 8000

# RACCOURCI (avant MVP stress-testé) : serveur de développement de Django,
# inadapté à la production ; le serveur de production sera choisi plus tard.
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]

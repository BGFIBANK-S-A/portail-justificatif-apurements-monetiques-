#!/bin/sh
set -e

python manage.py migrate --noinput
python manage.py collectstatic --noinput

# Verification quotidienne des echeances BEAC (mise en demeure / suspension),
# en l'absence de Celery/Redis : une boucle simple en arriere-plan, plutot
# qu'une dependance a un cron systeme externe au conteneur.
(
  while true; do
    sleep 86400
    python manage.py verifier_echeances_beac || true
  done
) &

exec gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 3 --timeout 300 --graceful-timeout 300

#!/usr/bin/env bash
###############################################################################
# MDXB Membership — Debian 12 (bookworm) deployment script
#
# Usage (as root or with sudo):
#   sudo bash install.sh
#
# What it does:
#   1. Installs system packages (Python, PostgreSQL, Redis, Nginx, Certbot)
#   2. Creates the `mdxb` system user
#   3. Sets up the application directory in /opt/mdxb-membership
#   4. Creates a Python virtualenv and installs requirements
#   5. Creates and migrates the PostgreSQL database
#   6. Installs systemd units for Gunicorn + Celery worker + Celery beat
#   7. Configures Nginx and obtains a Let's Encrypt SSL certificate
###############################################################################
set -euo pipefail

APP_USER=mdxb
APP_DIR=/opt/mdxb-membership
DOMAIN=membership.almerrikh-uae.com
PG_DB=mdxb_membership
PG_USER=mdxb_user
PG_PASS="$(openssl rand -hex 16)"

echo "==> 1. System packages"
apt-get update
apt-get install -y \
    python3 python3-venv python3-dev build-essential \
    postgresql postgresql-contrib \
    redis-server \
    nginx certbot python3-certbot-nginx \
    git curl libpq-dev libjpeg-dev zlib1g-dev \
    libfreetype6-dev libcairo2 libpango-1.0-0 libpangoft2-1.0-0 \
    fonts-dejavu fonts-noto fonts-amiri

echo "==> 2. App user"
id -u $APP_USER &>/dev/null || useradd -r -m -d $APP_DIR -s /bin/bash $APP_USER

echo "==> 3. App directory"
mkdir -p $APP_DIR /var/log/mdxb
chown -R $APP_USER:$APP_USER $APP_DIR /var/log/mdxb

echo "==> 4. PostgreSQL database"
sudo -u postgres psql <<SQL
CREATE USER $PG_USER WITH PASSWORD '$PG_PASS';
CREATE DATABASE $PG_DB OWNER $PG_USER ENCODING 'UTF8';
ALTER ROLE $PG_USER SET client_encoding TO 'utf8';
ALTER ROLE $PG_USER SET timezone TO 'Asia/Dubai';
SQL
echo "Database created. PG password: $PG_PASS  (saved to /root/.mdxb-pg-pass)"
echo "$PG_PASS" > /root/.mdxb-pg-pass
chmod 600 /root/.mdxb-pg-pass

echo "==> 5. Code (clone or sync)"
if [ ! -d "$APP_DIR/.git" ]; then
    echo "    → Place your code in $APP_DIR or use:"
    echo "        sudo -u $APP_USER git clone <YOUR-REPO-URL> $APP_DIR"
    exit 1
fi

echo "==> 6. Virtualenv + requirements"
sudo -u $APP_USER python3 -m venv $APP_DIR/venv
sudo -u $APP_USER $APP_DIR/venv/bin/pip install --upgrade pip wheel
sudo -u $APP_USER $APP_DIR/venv/bin/pip install -r $APP_DIR/requirements.txt

echo "==> 7. .env file"
if [ ! -f "$APP_DIR/.env" ]; then
    cp $APP_DIR/.env.example $APP_DIR/.env
    sed -i "s|DB_PASSWORD=.*|DB_PASSWORD=$PG_PASS|" $APP_DIR/.env
    sed -i "s|SECRET_KEY=.*|SECRET_KEY=$(openssl rand -hex 50)|" $APP_DIR/.env
    chown $APP_USER:$APP_USER $APP_DIR/.env
    chmod 640 $APP_DIR/.env
    echo "    → Edit $APP_DIR/.env to add Stripe + email credentials."
fi

echo "==> 8. Django migrations + collectstatic"
sudo -u $APP_USER $APP_DIR/venv/bin/python $APP_DIR/manage.py migrate --noinput
sudo -u $APP_USER $APP_DIR/venv/bin/python $APP_DIR/manage.py collectstatic --noinput
sudo -u $APP_USER $APP_DIR/venv/bin/python $APP_DIR/manage.py compilemessages || true

echo "==> 9. Systemd units"
cp $APP_DIR/deployment/gunicorn.socket /etc/systemd/system/mdxb-gunicorn.socket
cp $APP_DIR/deployment/gunicorn.service /etc/systemd/system/mdxb-gunicorn.service
cp $APP_DIR/deployment/celery-worker.service /etc/systemd/system/mdxb-celery-worker.service
cp $APP_DIR/deployment/celery-beat.service /etc/systemd/system/mdxb-celery-beat.service
systemctl daemon-reload
systemctl enable --now mdxb-gunicorn.socket mdxb-gunicorn.service
systemctl enable --now mdxb-celery-worker.service mdxb-celery-beat.service

echo "==> 10. Nginx + SSL"
cp $APP_DIR/deployment/nginx.conf /etc/nginx/sites-available/mdxb-membership
ln -sf /etc/nginx/sites-available/mdxb-membership /etc/nginx/sites-enabled/mdxb-membership
rm -f /etc/nginx/sites-enabled/default
nginx -t && systemctl reload nginx

echo "==> 11. Let's Encrypt"
certbot --nginx -d $DOMAIN -d www.$DOMAIN --non-interactive --agree-tos \
        -m admin@almerrikh-uae.com --redirect

echo
echo "✅  Done. Visit https://$DOMAIN"
echo "    Create a superuser: sudo -u $APP_USER $APP_DIR/venv/bin/python $APP_DIR/manage.py createsuperuser"

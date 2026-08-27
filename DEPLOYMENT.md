# 🚀 DairyFlow — Universal Deployment Guide

DairyFlow is fully prepared for universal deployment across all major cloud providers and container platforms.

---

## 📋 Quick Platform Selector

| Platform | Best For | Free Tier | Deploy Method |
| :--- | :--- | :--- | :--- |
| **Render** | Fast, zero-config full stack + PostgreSQL | ✅ Yes | Git Push (`render.yaml`) |
| **Railway** | Developer-friendly PaaS with auto-deploy | ✅ Yes ($5 credit) | Git Push / Railway CLI |
| **Fly.io** | Global edge hosting & minimal latency | ✅ Yes | `fly launch` / `fly deploy` |
| **Docker / VPS** | Full control (AWS, DigitalOcean, Hetzner, Linode) | VPS ($4-6/mo) | `docker compose up -d` |

---

## 1. 🌐 Deploy to Render (Recommended & Configured)

Render will automatically provision your web service and managed PostgreSQL database using [render.yaml](file:///c:/Users/Admin/Desi%20diary/render.yaml).

### Steps:
1. Push your repository to **GitHub** or **GitLab**:
   ```bash
   git init
   git add .
   git commit -m "Initial commit for deployment"
   git remote add origin https://github.com/your-username/dairyflow.git
   git push -u origin main
   ```
2. Open the [Render Dashboard](https://dashboard.render.com/).
3. Click **New +** → **Blueprint**.
4. Connect your GitHub repository.
5. Render detects `render.yaml` automatically:
   - It will create a managed **PostgreSQL Database** (`dairyflow-db`).
   - It will create a **Web Service** (`dairyflow`) with Python 3.11.
   - It will automatically set `DATABASE_URL`, `SECRET_KEY`, and `FLASK_ENV=production`.
6. (Optional) Set your Google OAuth environment variables in the Render dashboard:
   - `GOOGLE_CLIENT_ID`
   - `GOOGLE_CLIENT_SECRET`
   - `OAUTH_REDIRECT_URI` = `https://<your-render-subdomain>.onrender.com/auth/google/callback`
7. Click **Apply**. Your app is live!

---

## 2. 🚂 Deploy to Railway

1. Install the Railway CLI (optional) or use [railway.app](https://railway.app).
2. Click **New Project** → **Deploy from GitHub repo**.
3. Add a **PostgreSQL** plugin from the Railway dashboard (+ New → Database → Add PostgreSQL).
4. In your Web Service **Variables** tab:
   - Set `DATABASE_URL` = `${{Postgres.DATABASE_URL}}` (Railway references this automatically)
   - Set `SECRET_KEY` = `generate-a-strong-random-key`
   - Set `FLASK_ENV` = `production`
5. Railway uses the included [Dockerfile](file:///c:/Users/Admin/Desi%20diary/Dockerfile) and [railway.json](file:///c:/Users/Admin/Desi%20diary/railway.json) to build and deploy.

---

## 3. 🪽 Deploy to Fly.io

1. Install the [Fly CLI](https://fly.io/docs/hands-on/install-flyctl/).
2. Run:
   ```bash
   fly launch
   ```
3. When prompted to create a Postgres database, select **Yes**.
4. Set production secrets:
   ```bash
   fly secrets set SECRET_KEY="your-secret-key" FLASK_ENV="production"
   ```
5. Deploy:
   ```bash
   fly deploy
   ```

---

## 4. 🐳 Deploy to Any VPS / Cloud Server (Docker Compose)

Deploy to AWS EC2, DigitalOcean Droplet, Linode, Hetzner, or any Linux server in 1 command:

1. SSH into your server:
   ```bash
   ssh root@your-server-ip
   ```
2. Clone your repository:
   ```bash
   git clone https://github.com/your-username/dairyflow.git /opt/dairyflow
   cd /opt/dairyflow
   ```
3. Set your production environment variables:
   ```bash
   cp .env.example .env
   nano .env  # Update SECRET_KEY, passwords, and OAuth credentials
   ```
4. Start the stack in background:
   ```bash
   docker compose up -d --build
   ```
5. Check status:
   ```bash
   docker compose ps
   docker compose logs -f web
   ```

---

## 🔑 Production Checklist & Best Practices

1. **Secret Key**: Generate a 32-character random string for production:
   ```python
   python -c "import secrets; print(secrets.token_hex(32))"
   ```
2. **Google OAuth Authorized Redirect URIs**:
   - In the [Google Cloud Console](https://console.cloud.google.com/apis/credentials), add your production callback URL under **Authorized redirect URIs**:
     `https://<your-live-domain>/auth/google/callback`
3. **Database Migrations & Table Creation**:
   - The included [entrypoint.sh](file:///c:/Users/Admin/Desi%20diary/entrypoint.sh) and [app/init_db.py](file:///c:/Users/Admin/Desi%20diary/app/init_db.py) automatically ensure all schemas and tables exist upon container boot.

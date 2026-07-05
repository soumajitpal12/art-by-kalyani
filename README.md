# 🎨 ArtByKalyani — Complete Business Website v3

**Handmade Art · Punjabi Fabrics · Custom Tailoring · Bridal Mehendi**

> Modern, mobile-first redesign with refined luxury aesthetic, new typography, and fully fixed responsive layout.

---

## 🆕 What's New in v3

### 🎨 Modern Theme Redesign
- **New fonts**: Cormorant Garamond (display/headings) + Outfit (body text) — elegant and distinctive
- **Refined color system**: Warm terra cotta & sand palette with CSS custom properties for easy theming
- **Glassmorphism navbar**: Frosted glass effect with backdrop-filter for a premium look
- **Smooth animations**: Improved micro-interactions, hover states, scroll reveals, hero card float animations
- **Polished cards**: Larger border radii, refined shadows, better spacing throughout
- **Hero slider enhancement**: Ken Burns zoom effect on slide images, smoother transitions

### 📱 Mobile Version — Fully Fixed
- **Hamburger menu animation**: Animated X transform when menu opens/closes
- **Mobile overlay**: Dark backdrop when side menu is open
- **Inline mobile dropdowns**: Shop/Services dropdowns work as accordion inside mobile menu
- **Responsive slider**: Optimized heights and content padding at every breakpoint
- **Cart on mobile**: Proper single-column card layout, no broken grid
- **Forms on mobile**: All grids collapse to single column correctly
- **Newsletter form**: Stacks vertically on mobile with clean joined style
- **UPI copy box**: Stacks properly on small screens with full-width copy button
- **Flash messages**: Full-width on small screens, properly positioned
- **Footer**: Single column on mobile with centered bottom bar
- **Track order stepper**: Scrollable on very small screens
- **Complete breakpoints**: 1100px / 768px / 480px / 360px coverage

---

## 🔐 Admin Login
| Field | Value |
|---|---|
| URL | http://yourdomain.com/admin |
| Email | soumajit.bca@gmail.com |
| Password | Admin@1234 |

---

## ✨ Features
- UPI QR Code payment (auto-generated per order)
- Email confirmation (order placed, payment verified, booking received)
- Verified buyer reviews only — admin approval queue
- Services: Punjabi Fabrics, Custom Tailoring, Bridal Mehendi booking
- Full admin panel: products, orders, verify payments, reviews, bookings, services
- WhatsApp integration for customers & bookings
- Coupon/discount system
- Wishlist with AJAX toggle
- Banner slider with auto-play and touch support
- Fully responsive — tested at 320px to 1440px+

---

## 🚀 STEP 1 — Run Locally

### Install Python
Download from https://python.org/downloads (Python 3.10 or 3.11 recommended)

### Install dependencies
```bash
pip install -r requirements.txt
```

### Start the app
```bash
python run.py
```

### Open in browser
- Shop: http://127.0.0.1:5000
- Admin: http://127.0.0.1:5000/admin

---

## ⚙️ STEP 2 — Configure .env File

Copy `.env.example` to `.env` and fill in your details:

```bash
cp .env.example .env
```

Then edit `.env`:

```
SECRET_KEY=any-long-random-string-here-make-it-strong

# Your Gmail for sending order emails
MAIL_USERNAME=youremail@gmail.com
MAIL_PASSWORD=your-16-char-app-password
MAIL_DEFAULT_SENDER=youremail@gmail.com

# Your UPI ID where customers pay
OWNER_UPI_ID=yourname@paytm
OWNER_UPI_NAME=ArtByKalyani
OWNER_PHONE=9876543210
```

### How to get Gmail App Password:
1. Go to myaccount.google.com
2. Security → 2-Step Verification → turn ON
3. Security → App passwords → Select "Mail" → Generate
4. Copy the 16-character password into MAIL_PASSWORD

---

## ⚡ STEP 3 — Deploy to Vercel (FREE, recommended for selling live)

Vercel Functions have **no persistent disk and no built-in database**, so this
app is wired to use two free external services instead of local SQLite/local
image files: **Neon** (Postgres) and **Cloudinary** (image hosting). Both have
generous free tiers and neither charges a card to sign up.

### a) Push your code to GitHub
```bash
git init && git add . && git commit -m "ArtByKalyani v3"
git remote add origin https://github.com/YOU/artbykalyani.git
git push -u origin main
```
(`.env` is already git-ignored — never commit it.)

### b) Create a free Postgres database on Neon
1. Go to https://neon.tech → Sign up free → New Project
2. Copy the **connection string** it gives you (starts with `postgresql://`)
3. You'll paste this into Vercel as `DATABASE_URL` in step (d)

### c) Create a free Cloudinary account (for product/banner images)
1. Go to https://cloudinary.com → Sign up free
2. On your Dashboard, copy the **CLOUDINARY_URL** value (format:
   `cloudinary://<api_key>:<api_secret>@<cloud_name>`)
3. You'll paste this into Vercel as `CLOUDINARY_URL` in step (d)

### d) Import the project into Vercel
1. Go to https://vercel.com → Add New → Project → Import your GitHub repo
2. Vercel auto-detects Flask from `requirements.txt` — no build config needed
3. Before deploying, open **Environment Variables** and add:

| Key | Value |
|---|---|
| `SECRET_KEY` | any long random string |
| `DATABASE_URL` | the Neon connection string from step (b) |
| `CLOUDINARY_URL` | the value from step (c) |
| `MAIL_USERNAME` | your Gmail address |
| `MAIL_PASSWORD` | your Gmail **app password** (see below) |
| `MAIL_DEFAULT_SENDER` | your Gmail address |
| `OWNER_UPI_ID` | your real UPI ID |
| `OWNER_UPI_NAME` | your shop name |
| `OWNER_PHONE` | your phone number |

4. Click **Deploy**. First deploy takes ~1–2 minutes.
5. On the very first request, the app auto-creates all database tables and
   the default admin login (`soumajit.bca@gmail.com` / `Admin@1234`) —
   **log in immediately after deploying and change that password** in your
   profile page, since Neon/Vercel are public internet-facing.

### e) That's it
Your store is live at the `*.vercel.app` URL Vercel gives you (add a custom
domain later, free, from Vercel's Domains tab).

**Note on the free tiers:** Neon's free Postgres branch auto-suspends after
inactivity and wakes on the next request (roughly 1 second delay, not
noticeable to shoppers). Cloudinary's free tier covers ~25GB storage/bandwidth
a month, which is plenty for a small shop's product photos.

---

## 🌐 STEP 4 (Alternative) — Deploy to PythonAnywhere (FREE Hosting)

### a) Create account
Go to https://www.pythonanywhere.com → Sign Up Free

### b) Upload your files
- Go to Files tab → Upload `ArtByKalyaniUpdated.zip`
- Open a Bash console:
```bash
cd ~
unzip ArtByKalyaniUpdated.zip
cd ArtByKalyaniUpdated
pip install -r requirements.txt --user
```

### c) Create the database
```bash
python3 -c "from app import init_db; init_db()"
```

### d) Set up Web App
- Go to Web tab → Add new web app
- Choose: Manual configuration → Python 3.11
- Set Source code: /home/YOURUSERNAME/ArtByKalyaniUpdated
- Set Working directory: /home/YOURUSERNAME/ArtByKalyaniUpdated

### e) Edit WSGI file
```python
import sys
sys.path.insert(0, '/home/YOURUSERNAME/ArtByKalyaniUpdated')
from app import app as application
```

### f) Set Environment Variables
In Web tab → Environment Variables, add all from your `.env` file.

### g) Reload and visit
Click Reload → Visit http://YOURUSERNAME.pythonanywhere.com

---

## ☁️ STEP 5 (Alternative) — Deploy to Render.com

```bash
git init && git add . && git commit -m "ArtByKalyani v3"
git remote add origin https://github.com/YOU/artbykalyani.git
git push -u origin main
```

Then on render.com: New Web Service → Connect repo
- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn app:app`
- Add all .env variables + 1GB Disk at `/opt/render/project/src/static/uploads`

---

## 📦 Add Your Content

| Task | Where |
|---|---|
| Add products | Admin → Products → Add Product |
| Add categories | Admin → Categories |
| Add services | Admin → Services |
| Add homepage banners | Admin → Banners |
| Update contact/UPI | `.env` file |
| Update shop name | Admin → Settings |

---

## 🔧 Maintenance

```bash
# Backup database
cp instance/artnest.db backup_$(date +%Y%m%d).db
```

---

## 💰 Cost Summary

| Service | Cost |
|---|---|
| PythonAnywhere (basic) | FREE forever |
| Render.com | FREE (sleeps after inactivity) |
| Domain name | ₹800–1500/year |
| SSL Certificate | FREE (auto on all platforms) |
| UPI payments | FREE (no transaction fee) |

---

## 🆘 Common Problems & Fixes

| Problem | Fix |
|---|---|
| ModuleNotFoundError | Run `pip install -r requirements.txt` |
| No such table | Run `python3 -c "from app import init_db; init_db()"` |
| Images not showing | Add persistent Disk in Render |
| Emails not sending | Check App Password is 16 chars |
| UPI QR not scanning | Update OWNER_UPI_ID in .env |
| Admin login failing | Password is `Admin@1234` (capital A) |
| Mobile menu broken | Check main.js is loading (browser console) |

---

Made with ❤️ for ArtByKalyani 🎨  
Designed & Developed by [Soumajit Pal](https://www.linkedin.com/in/soumajitpal12/)

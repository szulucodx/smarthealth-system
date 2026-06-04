# SmartHealth - Hospital Management System

SmartHealth is now implemented in Python with Flask, JavaScript, CSS, and HTML.

## What changed

- Backend moved from PHP to Python/Flask
- Frontend uses HTML templates and static CSS/JavaScript
- Data is stored in SQLite via `smarthealth.db`
- Existing hospital modules are preserved:
  - Dashboard
  - Patients
  - Appointments
  - Lab Results
  - Billing
  - Doctors

## Requirements

- Python 3.10+
- Flask

## Setup

1. Install dependencies:

```bash
pip install -r requirements.txt
```

2. Start the app:

```bash
python run.py
```

3. Open the app in Google Chrome:

```text
http://127.0.0.1:5000
```

4. Optional browser behavior:

- `python run.py` now tries to open Google Chrome automatically.
- Set `SMARTHEALTH_AUTO_OPEN=0` to disable auto-open.
- If Chrome is installed in a non-default location, set `CHROME_PATH` to your `chrome.exe` path.

## Notes

- The first run creates `smarthealth.db` and seeds sample records.
- Delete `smarthealth.db` if you want to recreate the database from the seed data.

---

## ⚙️ Requirements

| Requirement | Minimum Version |
|-------------|----------------|
| PHP         | 7.4+           |
| MySQL       | 5.7+           |
| Web Server  | Apache / Nginx |

> **Easiest option:** Use [XAMPP](https://www.apachefriends.org/) which includes Apache + MySQL + PHP.

---

## 🚀 Setup Instructions

### Step 1 — Copy Files
Place the `smarthealth/` folder inside your web server root:
- **XAMPP on Windows:** `C:\xampp\htdocs\smarthealth\`
- **XAMPP on Linux/Mac:** `/opt/lampp/htdocs/smarthealth/`

### Step 2 — Create the Database
1. Open your browser and go to `http://localhost/phpmyadmin`
2. Click **"New"** to create a new database (or skip — the SQL file creates it)
3. Click **"Import"** and select the file: `smarthealth.sql`
4. Click **"Go"** to import

### Step 3 — Configure Database Connection
Open `includes/config.php` and update if needed:

```php
define('DB_HOST', 'localhost');
define('DB_USER', 'root');       // your MySQL username
define('DB_PASS', '');           // your MySQL password
define('DB_NAME', 'smarthealth');
```

### Step 4 — Run the System
Open your browser and go to:
```
http://localhost/smarthealth/
```

---

## 📁 File Structure

```
smarthealth/
├── index.php              ← Dashboard (home page)
├── smarthealth.sql        ← Database schema + seed data
├── includes/
│   ├── config.php         ← Database connection
│   ├── header.php         ← Navigation header
│   └── footer.php         ← Page footer
├── css/
│   └── style.css          ← All styles
├── pages/
│   ├── patients.php       ← Add & view patients
│   ├── appointments.php   ← Schedule & manage appointments
│   ├── lab_results.php    ← Record & view lab results
│   ├── bills.php          ← Generate & view bills
│   └── doctors.php        ← Add & view doctors
└── README.md              ← This file
```

---

## 🗄️ Database Tables

| Table        | Description                            |
|--------------|----------------------------------------|
| `patient`    | Patient records (name, DOB, blood type)|
| `doctor`     | Doctor records linked to departments   |
| `department` | Hospital departments                   |
| `appointment`| Doctor-patient appointment scheduling  |
| `lab_result` | Lab test results linked to patients    |
| `bill`       | Bills linked to patients/appointments  |

---

## ✅ Features

- **Dashboard** — Stats overview + recent appointments & bills
- **Patients** — Add, view, delete patient records
- **Appointments** — Schedule appointments, update status (Scheduled / Completed / Cancelled)
- **Lab Results** — Record tests with results and remarks
- **Billing** — Generate bills, track payment method and payment date
- **Billing** — Generate bills, track payment method and payment date, and download each bill as a PDF
- **Doctors** — Add doctors with specialization and department

---

## 👨‍💻 Developer Notes

- All database queries use **PDO prepared statements** to prevent SQL injection
- The system uses `htmlspecialchars()` to prevent XSS
- No external libraries or internet connection required to run

---

*SmartHealth Hospital Management System — Academic Project*

## Images

- This prototype includes simple open-source SVG placeholder images in `static/img/` (`doctor.svg`, `patient.svg`, `hero.svg`).
- To use real photos, download permissively-licensed images from sources such as Pexels, Pixabay, or Unsplash and place them in `smarthealth/static/img/`.
- Replace file names in templates (`templates/base.html`, `templates/dashboard.html`) or keep the same names to swap images without editing templates. Add attribution if the image license requires it.

## Using Pexels photos (your preference)

I prepared the project to use three photos named `hero.jpg`, `doctor.jpg`, and `patient.jpg` in `smarthealth/static/img/`.

- Quick method: run the helper script and paste three direct image URLs from Pexels:

```bash
pip install requests
python scripts/download_images.py <hero_url> <doctor_url> <patient_url>
```

- Manual method: download images from Pexels (free for commercial use) and save them as:
  - `smarthealth/static/img/hero.jpg` (project/clinic background)
  - `smarthealth/static/img/doctor.jpg` (doctor portrait)
  - `smarthealth/static/img/patient.jpg` (patient or consultation)

- Templates fall back to bundled SVG placeholders if JPGs are missing.

Attribution: Pexels images are typically free without attribution, but if you want to include attributions, create `smarthealth/static/img/ATTRIBUTION.md` or add a short note here with the photographer and Pexels link.

## Image attribution

The following Pexels photos were added to `smarthealth/static/img/`:

- `hero.jpg` — Photo by kooldark on Pexels: https://www.pexels.com/photo/15962798/
- `doctor.jpg` — Photo by rdne on Pexels: https://www.pexels.com/photo/6129500/
- `patient.jpg` — Photo by Usman Yousaf on Pexels: https://www.pexels.com/photo/6762869/

These images are available under the Pexels license (free for personal and commercial use). If you prefer different photos or want to include more detailed attribution, replace the files in `smarthealth/static/img/` and update this section.

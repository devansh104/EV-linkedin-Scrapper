# EV Jobs Automator

An automated pipeline that scrapes, filters, and broadcasts Electric Vehicle (EV) engineering jobs in India. This project integrates web scraping, AI-powered relevance filtering, lead tracking, and automated WhatsApp group broadcasts.

---

## 📁 Repository Structure
* **`scraper/`**: Contains the LinkedIn Playwright scraper.
* **`whatsapp_bot/`**: Contains the Playwright script to automate sending messages to WhatsApp groups.
* **`n8n_workflow/`**: Contains the exported JSON files of the n8n ETL pipelines.
* **`requirements.txt`**: List of Python library dependencies.
* **`.gitignore`**: Excludes temporary files, local databases, and session profiles from being tracked by Git.

---

## ⚙️ How It Works
1. **Scraping**: The scraper (`scraper/scraper.py`) scrolls and extracts fresh job listings matching EV keywords (BMS, HIL validation, VCU, EVSE, etc.) from LinkedIn.
2. **AI Relevance Ingestion**: An **n8n** workflow reads the scraped posts and uses **Google Gemini** (gemini-2.5-flash) to evaluate whether a post is a real job opening, EV-focused, and based in India.
3. **Database Logging**: Relevant listings are automatically appended to **Airtable**.
4. **WhatsApp Alerts**: n8n calls `whatsapp_bot/send_whatsapp.py` using Playwright in headless mode to broadcast formatted job alerts directly to specific WhatsApp groups (e.g., "Ecoconnect Career").

---

## 🛠️ Setup Instructions

### 1. Python Scripts Configuration
Ensure Python 3.10+ is installed, then install the dependencies and Playwright browsers:
```bash
pip install -r requirements.txt
playwright install chromium
```

### 2. WhatsApp Bot Setup
To use the WhatsApp bot, you must authenticate your session once in headed mode:
```bash
cd whatsapp_bot
python send_whatsapp.py --group "Ecoconnect Career" --message "Initial setup connection check"
```
*A browser window will open. Scan the QR code to connect your account. Once logged in, your session is saved locally in `whatsapp_session/` and will run in headless mode automatically thereafter.*

### 3. n8n Workflow Ingestion
1. Install and run **n8n** locally.
2. Create a new workflow, click the options menu in the top-right, choose **Import from File**, and select the workflow JSON file from the `n8n_workflow/` directory.
3. Update the credentials for **Google Gemini API** and **Airtable** connections in the workflow.

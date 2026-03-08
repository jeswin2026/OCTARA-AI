# AI Budget Advisor — Setup Guide

## Project Structure
```
budget_advisor/
├── app.py                          # Main Flask application
├── requirements.txt
├── modules/
│   ├── __init__.py
│   ├── user_input.py               # Validation
│   ├── expense_management.py       # DB CRUD + profile/bills/chat
│   ├── budget_analysis.py          # Analysis + AI predictions
│   ├── report_generation.py        # Reports
│   └── notification_management.py # All notification types
└── templates/
    ├── base.html
    ├── index.html
    ├── dashboard.html
    ├── add_income.html
    ├── add_expense.html
    ├── profile.html
    ├── budget_settings.html
    ├── bills.html
    ├── notifications.html
    ├── analytics.html
    └── chat.html
```

## Setup (VS Code Terminal)

```bash
# 1. Navigate to the project folder
cd budget_advisor

# 2. Create virtual environment
python -m venv venv

# 3. Activate it
# Windows:
venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate

# 4. Install dependencies
pip install -r requirements.txt

# 5. Run the app
python app.py
```

Open your browser at: http://localhost:5000

## AI Chatbot Setup
The chatbot calls the Anthropic API. You need an API key:

1. Get a key from https://console.anthropic.com
2. Set it as an environment variable before running:

```bash
# Windows:
set ANTHROPIC_API_KEY=sk-ant-...
# Mac/Linux:
export ANTHROPIC_API_KEY=sk-ant-...

# Then run:
python app.py
```

Or add to a `.env` file and use python-dotenv.

## New Features Added

### Notifications
- **Expense Limit Alert** — Fires at 80% and 100% of category budgets
- **Unusual Spending Alert** — AI detects statistical anomalies in daily spend
- **Daily Expense Summary** — Today's total shown on dashboard + /notifications
- **Weekly/Monthly Reports** — Period summaries on dashboard
- **Bill Payment Reminders** — Overdue, today, 3-day, 7-day alerts
- **AI Savings Suggestions** — Personalized reduction tips

### Backend Tracking
- **User Profile** — Name, email, currency, notification preferences
- **Payment Methods** — Cash, card, UPI etc. tracked per expense
- **Budget Settings** — Monthly + per-category limits
- **Bill Reminders** — Recurring payment tracker
- **Notification Logs** — Full history with acknowledge feature
- **AI Predictions** — End-of-month spending forecast
- **Chat History** — Persistent conversation memory

### AI Chatbot
- Powered by Claude (claude-sonnet-4-20250514)
- Has full access to your financial data
- Quick prompt buttons for common questions
- Persistent chat history per session

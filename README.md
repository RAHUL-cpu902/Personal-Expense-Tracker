# Personal Expense Tracker with AI Insights

A web-based personal expense tracking application built using Python and FastAPI. It helps users manage income and expenses, monitor spending patterns, analyze budgets, and receive intelligent financial insights.

## Features

- Add, view, update, and delete transactions.
- Track total income, expenses, and balance.
- Visualize expenses by category.
- Analyze monthly spending.
- Compare monthly expenses.
- Export transaction records to CSV.
- Set monthly budgets and monitor spending.
- Generate spending alerts and savings recommendations.
- View financial health insights.
- Interact with a rule-based financial assistant.

## Technologies Used

- **Backend:** Python, FastAPI
- **Database:** SQLite, SQLAlchemy
- **Frontend:** HTML, CSS, JavaScript
- **Charts:** Chart.js
- **API Documentation:** Swagger UI

## Project Structure

```text
Personal-Expense-Tracker/
│
├── app/
│   ├── __init__.py
│   ├── database.py
│   ├── main.py
│   ├── models.py
│   └── schemas.py
│
├── frontend/
│   └── index.html
│
├── requirements.txt
├── .gitignore
└── README.md
```

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/RAHUL-cpu902/Personal-Expense-Tracker.git
```

### 2. Navigate to the project directory

```bash
cd Personal-Expense-Tracker
```

### 3. Create a virtual environment

```bash
python -m venv .venv
```

### 4. Activate the virtual environment

Windows:

```bash
.venv\Scripts\activate
```

### 5. Install dependencies

```bash
pip install -r requirements.txt
```

### 6. Run the application

```bash
python -m uvicorn app.main:app --reload
```

### 7. Access the application

- API: http://127.0.0.1:8000
- Swagger Documentation: http://127.0.0.1:8000/docs

## Future Enhancements

- User authentication and account management.
- Enhanced AI-powered financial insights.
- Improved dashboard and reporting.
- Cloud database integration.

## Author

Developed as a Python and AI portfolio project.
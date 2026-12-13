import csv
from io import StringIO
import os
from openai import OpenAI
from fastapi.responses import StreamingResponse
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import extract
from datetime import date

from .database import engine, Base, SessionLocal
from . import models
from .schemas import TransactionCreate, BudgetCreate
print("LOADED MAIN.PY FROM:", __file__)
print("FINANCIAL CHAT CODE UPDATED")

client = None

if os.getenv("OPENAI_API_KEY"):
    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Personal Expense Tracker",
    description="Expense tracking and AI insights application",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Database session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.get("/")
def home():
    return {
        "message": "Personal Expense Tracker API is running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }


@app.post("/expenses")
def create_expense(
    transaction: TransactionCreate,
    db: Session = Depends(get_db)
):
    new_transaction = models.Transaction(
        type=transaction.type,
        category=transaction.category,
        amount=transaction.amount,
        description=transaction.description,
        payment_method=transaction.payment_method,
        transaction_date=transaction.transaction_date
    )

    db.add(new_transaction)
    db.commit()
    db.refresh(new_transaction)

    return {
        "message": "Expense added successfully",
        "expense_id": new_transaction.id
    }


@app.get("/expenses")
def get_expenses(
    type: str | None = None,
    category: str | None = None,
    db: Session = Depends(get_db)
):
    query = db.query(models.Transaction)

    if type:
        query = query.filter(models.Transaction.type == type)

    if category:
        query = query.filter(models.Transaction.category == category)

    return query.all()

@app.put("/expenses/{expense_id}")
def update_expense(
    expense_id: int,
    transaction: TransactionCreate,
    db: Session = Depends(get_db)
):
    expense = db.query(models.Transaction).filter(
        models.Transaction.id == expense_id
    ).first()

    if not expense:
        raise HTTPException(
            status_code=404,
            detail="Transaction not found"
        )

    expense.type = transaction.type
    expense.category = transaction.category
    expense.amount = transaction.amount
    expense.description = transaction.description
    expense.payment_method = transaction.payment_method
    expense.transaction_date = transaction.transaction_date

    db.commit()
    db.refresh(expense)

    return {
        "message": "Transaction updated successfully",
        "expense_id": expense.id
    }


@app.delete("/expenses/{expense_id}")
def delete_expense(
    expense_id: int,
    db: Session = Depends(get_db)
):
    expense = db.query(models.Transaction).filter(
        models.Transaction.id == expense_id
    ).first()

    if not expense:
        raise HTTPException(
            status_code=404,
            detail="Transaction not found"
        )

    db.delete(expense)
    db.commit()

    return {
        "message": "Transaction deleted successfully",
        "expense_id": expense_id
    }

@app.get("/summary")
def get_summary(db: Session = Depends(get_db)):
    transactions = db.query(models.Transaction).all()

    total_income = sum(
        transaction.amount
        for transaction in transactions
        if transaction.type == "income"
    )

    total_expenses = sum(
        transaction.amount
        for transaction in transactions
        if transaction.type == "expense"
    )

    balance = total_income - total_expenses

    return {
        "total_income": total_income,
        "total_expenses": total_expenses,
        "balance": balance
    }

@app.get("/analytics")
def get_analytics(db: Session = Depends(get_db)):
    transactions = db.query(models.Transaction).all()

    category_expenses = {}

    for transaction in transactions:
        if transaction.type == "expense":
            category = transaction.category

            if category not in category_expenses:
                category_expenses[category] = 0

            category_expenses[category] += transaction.amount

    return {
        "expense_by_category": category_expenses
    }

from collections import defaultdict


@app.get("/analytics/monthly")
def get_monthly_analytics(db: Session = Depends(get_db)):
    transactions = db.query(models.Transaction).all()

    monthly_expenses = defaultdict(float)

    for transaction in transactions:
        if transaction.type == "expense":
            month = transaction.transaction_date.strftime("%Y-%m")
            monthly_expenses[month] += transaction.amount

    return {
        "monthly_expenses": dict(sorted(monthly_expenses.items()))
    }

@app.post("/budgets")
def create_budget(
    budget: BudgetCreate,
    db: Session = Depends(get_db)
):
    new_budget = models.Budget(
        category=budget.category,
        amount=budget.amount
    )

    db.add(new_budget)
    db.commit()
    db.refresh(new_budget)

    return {
        "message": "Budget created successfully",
        "budget_id": new_budget.id
    }


@app.get("/budgets")
def get_budgets(db: Session = Depends(get_db)):
    budgets = db.query(models.Budget).all()

    return budgets

@app.get("/budgets/status")
def get_budget_status(
    year: int,
    month: int,
    db: Session = Depends(get_db)
):
    budgets = db.query(models.Budget).all()

    transactions = db.query(models.Transaction).filter(
        models.Transaction.type == "expense",
        extract("year", models.Transaction.transaction_date) == year,
        extract("month", models.Transaction.transaction_date) == month
    ).all()

    results = []

    for budget in budgets:
        spent = sum(
            transaction.amount
            for transaction in transactions
            if transaction.category.lower() == budget.category.lower()
        )

        remaining = budget.amount - spent

        percentage = (
            (spent / budget.amount) * 100
            if budget.amount > 0 else 0
        )

        if remaining < 0:
            status = "over_budget"
        elif percentage >= 80:
            status = "near_limit"
        else:
            status = "within_budget"

        results.append({
            "category": budget.category,
            "budget": budget.amount,
            "spent": spent,
            "remaining": remaining,
            "status": status
        })

    return results

@app.get("/insights")
def get_insights(db: Session = Depends(get_db)):
    transactions = db.query(models.Transaction).all()

    if not transactions:
        return {
            "total_income": 0,
            "total_expenses": 0,
            "expense_by_category": {},
            "insights": [
                "No transactions available yet. Add transactions to generate insights."
            ]
        }

    total_income = sum(
        t.amount for t in transactions if t.type == "income"
    )

    total_expenses = sum(
        t.amount for t in transactions if t.type == "expense"
    )

    category_expenses = {}

    for t in transactions:
        if t.type == "expense":
            category_expenses[t.category] = (
                category_expenses.get(t.category, 0) + t.amount
            )

    insights = []

    # Income versus expenses
    if total_income > 0:
        if total_expenses > total_income:
            insights.append(
                "Your expenses exceed your income. Review your spending."
            )
        else:
            savings = total_income - total_expenses

            insights.append(
                f"You have a positive balance of ₹{savings:.2f}."
            )
    else:
        insights.append(
            "No income recorded yet. Add income to track your balance."
        )

    # Highest spending category
    if category_expenses:
        highest_category = max(
            category_expenses,
            key=category_expenses.get
        )

        highest_amount = category_expenses[highest_category]

        insights.append(
            f"{highest_category} is your highest spending category "
            f"at ₹{highest_amount:.2f}."
        )

    # Average expense
    expense_transactions = [
        t for t in transactions if t.type == "expense"
    ]

    if expense_transactions:
        average_expense = (
            total_expenses / len(expense_transactions)
        )

        insights.append(
            f"Your average expense per transaction is "
            f"₹{average_expense:.2f}."
        )

    return {
        "total_income": total_income,
        "total_expenses": total_expenses,
        "expense_by_category": category_expenses,
        "insights": insights
    }


@app.get("/spending-alerts")
def get_spending_alerts(db: Session = Depends(get_db)):

    transactions = db.query(models.Transaction).filter(
        models.Transaction.type == "expense"
    ).all()

    if not transactions:
        return {
            "alerts": ["No expenses available to analyze."]
        }

    total_expenses = sum(t.amount for t in transactions)

    category_expenses = {}

    for t in transactions:
        category_expenses[t.category] = (
            category_expenses.get(t.category, 0) + t.amount
        )

    alerts = []

    # Alert for categories using more than 40% of expenses
    for category, amount in category_expenses.items():
        percentage = (amount / total_expenses) * 100

        if percentage >= 40:
            alerts.append(
                f"{category} accounts for {percentage:.1f}% "
                f"of your total expenses. Review this spending."
            )

    # Alert for large individual transactions
    average_expense = total_expenses / len(transactions)

    for t in transactions:
        if t.amount >= average_expense * 2:
            alerts.append(
                f"Large transaction detected: ₹{t.amount:.2f} "
                f"for {t.category}."
            )

    if not alerts:
        alerts.append(
            "Your spending looks balanced. No major alerts detected."
        )

    return {
        "total_expenses": total_expenses,
        "category_expenses": category_expenses,
        "alerts": alerts
    }


@app.get("/savings-recommendations")
def get_savings_recommendations(db: Session = Depends(get_db)):

    transactions = db.query(models.Transaction).all()

    if not transactions:
        return {
            "recommendations": [
                "Add transactions to receive savings recommendations."
            ]
        }

    total_income = sum(
        t.amount for t in transactions if t.type == "income"
    )

    total_expenses = sum(
        t.amount for t in transactions if t.type == "expense"
    )

    category_expenses = {}

    for t in transactions:
        if t.type == "expense":
            category_expenses[t.category] = (
                category_expenses.get(t.category, 0) + t.amount
            )

    recommendations = []

    if total_income > 0:
        savings = total_income - total_expenses

        if savings > 0:
            recommendations.append(
                f"Your current balance is ₹{savings:.2f}. "
                "Consider setting aside a portion for savings."
            )
        else:
            recommendations.append(
                "Your expenses are equal to or greater than your income. "
                "Review non-essential spending."
            )
    else:
        recommendations.append(
            "Record your income to better understand your savings."
        )

    if category_expenses:
        highest_category = max(
            category_expenses,
            key=category_expenses.get
        )

        recommendations.append(
            f"Review your {highest_category} spending, "
            "as it is your highest expense category."
        )

    if total_expenses > 0:
        recommendations.append(
            "Review your transaction history regularly "
            "to identify opportunities to save."
        )

    return {
        "total_income": total_income,
        "total_expenses": total_expenses,
        "recommendations": recommendations
    }


@app.get("/spending-trends")
def get_spending_trends(db: Session = Depends(get_db)):

    from collections import defaultdict

    transactions = db.query(models.Transaction).filter(
        models.Transaction.type == "expense"
    ).all()

    monthly_expenses = defaultdict(float)

    for t in transactions:
        month_key = t.transaction_date.strftime("%Y-%m")
        monthly_expenses[month_key] += t.amount

    if not monthly_expenses:
        return {
            "monthly_expenses": [],
            "trends": [],
            "highest_spending_month": None
        }

    sorted_months = sorted(monthly_expenses.items())

    trends = []

    for i in range(1, len(sorted_months)):
        previous_month, previous_amount = sorted_months[i - 1]
        current_month, current_amount = sorted_months[i]

        if previous_amount > 0:
            percentage_change = (
                (current_amount - previous_amount)
                / previous_amount
            ) * 100
        else:
            percentage_change = None

        if percentage_change is None:
            status = "New spending"
        elif percentage_change > 0:
            status = "Increased"
        elif percentage_change < 0:
            status = "Decreased"
        else:
            status = "Unchanged"

        trends.append({
            "month": current_month,
            "previous_month": previous_month,
            "previous_expenses": round(previous_amount, 2),
            "current_expenses": round(current_amount, 2),
            "percentage_change": (
                round(percentage_change, 2)
                if percentage_change is not None else None
            ),
            "status": status
        })

    highest_month = max(
        monthly_expenses,
        key=monthly_expenses.get
    )

    return {
        "monthly_expenses": [
            {
                "month": month,
                "total_expenses": round(amount, 2)
            }
            for month, amount in sorted_months
        ],
        "trends": trends,
        "highest_spending_month": {
            "month": highest_month,
            "total_expenses": round(
                monthly_expenses[highest_month], 2
            )
        }
    }

@app.get("/expenses/export")
def export_expenses(db: Session = Depends(get_db)):

    transactions = db.query(models.Transaction).all()

    output = StringIO()
    writer = csv.writer(output)

    # CSV column headings
    writer.writerow([
        "ID",
        "Type",
        "Category",
        "Amount",
        "Description",
        "Payment Method",
        "Transaction Date"
    ])

    # Add transaction records
    for transaction in transactions:
        writer.writerow([
            transaction.id,
            transaction.type,
            transaction.category,
            transaction.amount,
            transaction.description,
            transaction.payment_method,
            transaction.transaction_date
        ])

    output.seek(0)

    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={
            "Content-Disposition":
            "attachment; filename=transactions.csv"
        }
    )

from datetime import date
from collections import defaultdict

@app.get("/monthly-report")
def get_monthly_report(
    year: int,
    month: int,
    db: Session = Depends(get_db)
):
    transactions = db.query(models.Transaction).filter(
        models.Transaction.transaction_date >= date(year, month, 1),
        models.Transaction.transaction_date < (
            date(year + 1, 1, 1) if month == 12
            else date(year, month + 1, 1)
        )
    ).all()

    total_income = sum(
        t.amount for t in transactions if t.type == "income"
    )

    total_expenses = sum(
        t.amount for t in transactions if t.type == "expense"
    )

    category_expenses = defaultdict(float)

    for t in transactions:
        if t.type == "expense":
            category_expenses[t.category] += t.amount

    highest_category = (
        max(category_expenses, key=category_expenses.get)
        if category_expenses else None
    )

    return {
        "year": year,
        "month": month,
        "total_income": total_income,
        "total_expenses": total_expenses,
        "savings": total_income - total_expenses,
        "highest_spending_category": highest_category,
        "expense_by_category": dict(category_expenses)
    }

@app.get("/monthly-comparison")
def get_monthly_comparison(
    year: int,
    db: Session = Depends(get_db)
):
    transactions = db.query(models.Transaction).filter(
        models.Transaction.transaction_date >= date(year, 1, 1),
        models.Transaction.transaction_date < date(year + 1, 1, 1)
    ).all()

    monthly_expenses = [0] * 12

    for transaction in transactions:
        if transaction.type == "expense":
            month_index = transaction.transaction_date.month - 1
            monthly_expenses[month_index] += transaction.amount

    return {
        "year": year,
        "monthly_expenses": monthly_expenses
    }

@app.get("/financial-health")
def get_financial_health(
    year: int,
    month: int,
    db: Session = Depends(get_db)
):
    from datetime import date

    start_date = date(year, month, 1)

    end_date = (
        date(year + 1, 1, 1)
        if month == 12
        else date(year, month + 1, 1)
    )

    transactions = db.query(models.Transaction).filter(
        models.Transaction.transaction_date >= start_date,
        models.Transaction.transaction_date < end_date
    ).all()

    budgets = db.query(models.Budget).all()

    total_income = sum(
        t.amount for t in transactions if t.type == "income"
    )

    total_expenses = sum(
        t.amount for t in transactions if t.type == "expense"
    )

    savings = total_income - total_expenses

    # Savings score: maximum 40 points
    savings_score = 0
    savings_rate = 0

    if total_income > 0:
        savings_rate = (savings / total_income) * 100

        if savings_rate >= 20:
            savings_score = 40
        elif savings_rate >= 10:
            savings_score = 30
        elif savings_rate > 0:
            savings_score = 20
        elif savings_rate >= -10:
            savings_score = 10

    # Budget score: maximum 40 points
    total_budget = sum(b.amount for b in budgets)
    budget_score = 0
    budget_usage = 0

    if total_budget > 0:
        budget_usage = (total_expenses / total_budget) * 100

        if budget_usage <= 80:
            budget_score = 40
        elif budget_usage <= 100:
            budget_score = 30
        elif budget_usage <= 120:
            budget_score = 15

    # Income-expense score: maximum 20 points
    balance_score = 20 if total_income > 0 and savings >= 0 else 0

    health_score = savings_score + budget_score + balance_score

    suggestions = []

    if total_income == 0:
        suggestions.append("Record your income to calculate your savings rate.")

    if savings < 0:
        suggestions.append("Your expenses exceed your income. Review your spending.")

    if budget_usage > 80:
        suggestions.append("You are using more than 80% of your total budget.")

    if not budgets:
        suggestions.append("Create budgets to track your monthly spending.")

    if savings > 0:
        suggestions.append("Good work! You have a positive monthly balance.")

    if not suggestions:
        suggestions.append("Keep tracking your income and expenses regularly.")

    return {
        "month": f"{year}-{month:02d}",
        "health_score": health_score,
        "total_income": total_income,
        "total_expenses": total_expenses,
        "savings": savings,
        "savings_rate": round(savings_rate, 2),
        "budget_usage": round(budget_usage, 2),
        "score_breakdown": {
            "savings_score": savings_score,
            "budget_score": budget_score,
            "balance_score": balance_score
        },
        "suggestions": suggestions
    }

@app.get("/financial-chat")
def financial_chat(
    question: str,
    db: Session = Depends(get_db)
):
    transactions = db.query(models.Transaction).all()
    budgets = db.query(models.Budget).all()

    question = question.lower().strip()
    print("CHAT QUESTION RECEIVED:", question)
    print("REDUCE MATCH:", "reduc" in question)

    total_income = sum(
        t.amount for t in transactions if t.type == "income"
    )

    total_expenses = sum(
        t.amount for t in transactions if t.type == "expense"
    )

    savings = total_income - total_expenses
    today = date.today()

    current_month_expenses = sum(
        t.amount for t in transactions
        if t.type == "expense"
        and t.transaction_date.month == today.month
        and t.transaction_date.year == today.year
    )

    # Monthly expenses
    monthly_expenses = {}

    for t in transactions:
        if t.type == "expense":
            month_name = t.transaction_date.strftime("%B %Y")
            monthly_expenses[month_name] = (
                monthly_expenses.get(month_name, 0) + t.amount
            )

    average_monthly_spending = (
        sum(monthly_expenses.values()) / len(monthly_expenses)
        if monthly_expenses else 0
    )

    # Category expenses
    category_expenses = {}

    for t in transactions:
        if t.type == "expense":
            category_expenses[t.category] = (
                category_expenses.get(t.category, 0) + t.amount
            )

    # Spending recommendations
    spending_recommendations = []

    if category_expenses:
        highest_category = max(
            category_expenses,
            key=category_expenses.get
        )

        highest_amount = category_expenses[highest_category]

        spending_recommendations.append(
            f"Review your {highest_category} spending "
            f"(₹{highest_amount:.2f}), as it is your highest spending category."
        )

    if total_expenses > total_income:
        spending_recommendations.append(
            "Your expenses exceed your income. Review your spending."
        )

    elif total_income > 0:
        savings_rate = (savings / total_income) * 100

        if savings_rate < 20:
            spending_recommendations.append(
                "Consider setting a savings target and reviewing "
                "non-essential expenses."
            )
        else:
            spending_recommendations.append(
                "Your recorded savings rate is healthy. Continue "
                "monitoring your expenses."
            )

    # Chatbot question handling
    print("CHECK REDUCE:", "reduc" in question)

    if not transactions:
        answer = "You have no transactions yet. Add income and expenses first."

    # Spending recommendations
    elif any(phrase in question for phrase in [
        "reduc",
        "recommend",
        "suggest",
        "improve",
        "saving tips",
        "save more",
        "spending tips",
        "cut my spending",
        "lower my expenses",
        "spend less",
        "how can i save",
        "how to save",
        "how can i spend less"
    ]):
        if spending_recommendations:
            answer = "Here are some suggestions: " + " ".join(
                spending_recommendations
            )
        else:
            answer = "There are not enough expense records to make recommendations yet."

    elif "average" in question and "month" in question:
        answer = (
            f"Your average monthly spending is "
            f"₹{average_monthly_spending:.2f}."
        )

    elif "which month" in question or "highest spending month" in question:
        if monthly_expenses:
            highest_month = max(monthly_expenses, key=monthly_expenses.get)
            answer = (
                f"Your highest spending month was {highest_month}, "
                f"with expenses of ₹{monthly_expenses[highest_month]:.2f}."
            )
        else:
            answer = "No monthly expense records are available."

    elif any(category.lower() in question for category in category_expenses):
        matched_category = next(
            category for category in category_expenses
            if category.lower() in question
        )
        amount = category_expenses[matched_category]
        answer = (
            f"You spent ₹{amount:.2f} on {matched_category} "
            f"across all recorded transactions."
        )

    elif "highest" in question or "most" in question:
        if category_expenses:
            category = max(category_expenses, key=category_expenses.get)
            answer = (
                f"Your highest spending category is {category}, "
                f"with ₹{category_expenses[category]:.2f}."
            )
        else:
            answer = "You have no recorded expenses yet."

    elif any(word in question for word in ["income", "earn", "earned", "salary"]):
        answer = f"Your total recorded income is ₹{total_income:.2f}."

    elif any(word in question for word in ["saving", "save", "balance", "left", "remaining"]):
        answer = f"Your current recorded savings are ₹{savings:.2f}."

    elif "over budget" in question or "budget" in question:
        over_budget = []

        for budget in budgets:
            spent = sum(
                t.amount for t in transactions
                if t.type == "expense"
                and t.category.lower() == budget.category.lower()
            )

            if spent > budget.amount:
                over_budget.append(
                    f"{budget.category}: Over budget by "
                    f"₹{spent - budget.amount:.2f}"
                )

        if "over budget" in question:
            answer = (
                "Yes. " + "; ".join(over_budget)
                if over_budget
                else "No. You are within all recorded budgets."
            )
        else:
            answer = "You have recorded budgets. Ask whether you are over budget for details."

    elif "this month" in question or "current month" in question:
        answer = (
            f"Your total expenses this month "
            f"({today.strftime('%B %Y')}) are "
            f"₹{current_month_expenses:.2f}."
        )

    elif any(word in question for word in ["expense", "spend", "spent", "cost", "purchase", "bought"]):
        answer = f"Your total recorded expenses are ₹{total_expenses:.2f}."

    else:
        answer = (
            "I can help with income, expenses, savings, budgets, "
            "monthly spending, and spending recommendations."
        )

    return {
        "question": question,
        "answer": answer
    }
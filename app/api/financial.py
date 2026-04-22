from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, and_
from datetime import datetime, timedelta
from typing import List, Optional
from app.database import get_db
from app.models import User, Document, FinancialTransaction, MonthlyIncome
from app.schemas import TransactionCreate, TransactionResponse, MonthlyIncomeResponse, FinancialSummary
from app.auth import get_current_user
from app.rbac import check_permission

router = APIRouter(prefix="/financial", tags=["financial"])

@router.post("/transactions/extract")
async def extract_transactions_from_document(
    document_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Extract financial transactions from a document using AI"""
    check_permission(current_user, "document:read", db)
    
    document = db.query(Document).filter(Document.document_id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    if not document.content_text:
        raise HTTPException(status_code=400, detail="Document has no content to analyze")
    
    # Simple pattern matching for financial data
    import re
    content = document.content_text
    
    # Extract amounts
    amount_pattern = r'\$?(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)'
    amounts = re.findall(amount_pattern, content)
    
    # Extract dates
    date_pattern = r'\d{1,2}[/-]\d{1,2}[/-]\d{2,4}'
    dates = re.findall(date_pattern, content)
    
    # Identify income vs expense
    income_keywords = ['revenue', 'income', 'sales', 'earning', 'profit']
    expense_keywords = ['expense', 'cost', 'spent', 'payment', 'salary']
    
    extracted_transactions = []
    
    for i, amount in enumerate(amounts[:10]):  # Limit to 10 transactions
        clean_amount = float(amount.replace(',', ''))
        
        # Determine if income or expense
        transaction_type = "income"
        nearby_text = content[max(0, content.find(amount)-50):content.find(amount)+50]
        
        for keyword in expense_keywords:
            if keyword in nearby_text.lower():
                transaction_type = "expense"
                break
        
        # Create transaction
        trans_date = datetime.now()
        if i < len(dates):
            try:
                trans_date = datetime.strptime(dates[i], '%m/%d/%Y')
            except:
                pass
        
        transaction = FinancialTransaction(
            transaction_id=f"tx_{document_id}_{i}",
            document_id=document_id,
            amount=clean_amount,
            transaction_type=transaction_type,
            category="extracted",
            transaction_date=trans_date,
            description=f"Extracted from {document.title}"
        )
        db.add(transaction)
        extracted_transactions.append(transaction)
    
    db.commit()
    
    return {
        "message": f"Extracted {len(extracted_transactions)} transactions",
        "transactions": len(extracted_transactions)
    }

@router.post("/transactions", response_model=TransactionResponse)
def create_transaction(
    transaction: TransactionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Manually create a financial transaction"""
    check_permission(current_user, "document:create", db)
    
    db_transaction = FinancialTransaction(
        transaction_id=f"tx_{datetime.now().timestamp()}",
        **transaction.dict()
    )
    db.add(db_transaction)
    db.commit()
    db.refresh(db_transaction)
    
    # Update monthly income summary
    update_monthly_summary(db, db_transaction.transaction_date.year, db_transaction.transaction_date.month)
    
    return db_transaction

@router.get("/summary", response_model=FinancialSummary)
def get_financial_summary(
    year: Optional[int] = None,
    month: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get financial summary"""
    check_permission(current_user, "document:read", db)
    
    query = db.query(FinancialTransaction)
    
    if year:
        query = query.filter(func.extract('year', FinancialTransaction.transaction_date) == year)
    if month:
        query = query.filter(func.extract('month', FinancialTransaction.transaction_date) == month)
    
    transactions = query.all()
    
    total_income = sum(t.amount for t in transactions if t.transaction_type == "income")
    total_expense = sum(t.amount for t in transactions if t.transaction_type == "expense")
    net_profit = total_income - total_expense
    profit_margin = (net_profit / total_income * 100) if total_income > 0 else 0
    
    # Monthly average
    months_count = len(set((t.transaction_date.year, t.transaction_date.month) for t in transactions))
    monthly_average = net_profit / months_count if months_count > 0 else 0
    
    # Top categories
    from collections import defaultdict
    category_totals = defaultdict(float)
    for t in transactions:
        category_totals[t.category] += t.amount
    
    top_categories = dict(sorted(category_totals.items(), key=lambda x: x[1], reverse=True)[:5])
    
    return FinancialSummary(
        total_income=total_income,
        total_expense=total_expense,
        net_profit=net_profit,
        profit_margin=profit_margin,
        monthly_average=monthly_average,
        top_categories=top_categories
    )

@router.get("/monthly", response_model=List[MonthlyIncomeResponse])
def get_monthly_income(
    year: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get monthly income breakdown"""
    check_permission(current_user, "document:read", db)
    
    query = db.query(MonthlyIncome)
    if year:
        query = query.filter(MonthlyIncome.year == year)
    
    return query.order_by(MonthlyIncome.year.desc(), MonthlyIncome.month.desc()).all()

@router.get("/chart-data")
def get_chart_data(
    year: int = Query(default=datetime.now().year),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get data for financial charts"""
    check_permission(current_user, "document:read", db)
    
    # Monthly data for the year
    monthly_data = []
    for month in range(1, 13):
        income = db.query(func.sum(FinancialTransaction.amount)).filter(
            and_(
                func.extract('year', FinancialTransaction.transaction_date) == year,
                func.extract('month', FinancialTransaction.transaction_date) == month,
                FinancialTransaction.transaction_type == "income"
            )
        ).scalar() or 0
        
        expense = db.query(func.sum(FinancialTransaction.amount)).filter(
            and_(
                func.extract('year', FinancialTransaction.transaction_date) == year,
                func.extract('month', FinancialTransaction.transaction_date) == month,
                FinancialTransaction.transaction_type == "expense"
            )
        ).scalar() or 0
        
        monthly_data.append({
            "month": month,
            "month_name": datetime(year, month, 1).strftime("%B"),
            "income": float(income),
            "expense": float(expense),
            "profit": float(income - expense)
        })
    
    # Category breakdown
    categories = db.query(
        FinancialTransaction.category,
        func.sum(FinancialTransaction.amount).label('total')
    ).filter(
        func.extract('year', FinancialTransaction.transaction_date) == year
    ).group_by(FinancialTransaction.category).all()
    
    return {
        "monthly": monthly_data,
        "categories": [{"name": c[0], "value": float(c[1])} for c in categories],
        "year": year
    }

def update_monthly_summary(db: Session, year: int, month: int):
    """Update monthly summary based on transactions"""
    income = db.query(func.sum(FinancialTransaction.amount)).filter(
        and_(
            func.extract('year', FinancialTransaction.transaction_date) == year,
            func.extract('month', FinancialTransaction.transaction_date) == month,
            FinancialTransaction.transaction_type == "income"
        )
    ).scalar() or 0
    
    expense = db.query(func.sum(FinancialTransaction.amount)).filter(
        and_(
            func.extract('year', FinancialTransaction.transaction_date) == year,
            func.extract('month', FinancialTransaction.transaction_date) == month,
            FinancialTransaction.transaction_type == "expense"
        )
    ).scalar() or 0
    
    net_profit = income - expense
    
    # Update or create monthly summary
    monthly = db.query(MonthlyIncome).filter(
        MonthlyIncome.year == year,
        MonthlyIncome.month == month
    ).first()
    
    if monthly:
        monthly.total_income = income
        monthly.total_expense = expense
        monthly.net_profit = net_profit
    else:
        monthly = MonthlyIncome(
            year=year,
            month=month,
            total_income=income,
            total_expense=expense,
            net_profit=net_profit
        )
        db.add(monthly)
    
    db.commit()
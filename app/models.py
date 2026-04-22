# Add these new models to your existing models.py

class FinancialTransaction(Base):
    __tablename__ = "financial_transactions"
    
    id = Column(Integer, primary_key=True, index=True)
    transaction_id = Column(String, unique=True, index=True)
    document_id = Column(String, ForeignKey("documents.document_id"))
    amount = Column(Float, nullable=False)
    transaction_type = Column(String)  # income, expense, revenue
    category = Column(String)  # sales, salary, rent, etc.
    transaction_date = Column(DateTime, nullable=False)
    description = Column(String)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class MonthlyIncome(Base):
    __tablename__ = "monthly_income"
    
    id = Column(Integer, primary_key=True, index=True)
    year = Column(Integer, nullable=False)
    month = Column(Integer, nullable=False)
    total_income = Column(Float, default=0)
    total_expense = Column(Float, default=0)
    net_profit = Column(Float, default=0)
    company_name = Column(String)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
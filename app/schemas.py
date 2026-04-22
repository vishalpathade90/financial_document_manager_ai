# Add these schemas

class TransactionCreate(BaseModel):
    document_id: str
    amount: float
    transaction_type: str
    category: str
    transaction_date: datetime
    description: Optional[str] = None

class TransactionResponse(BaseModel):
    id: int
    transaction_id: str
    amount: float
    transaction_type: str
    category: str
    transaction_date: datetime
    description: Optional[str]
    
    class Config:
        from_attributes = True

class MonthlyIncomeResponse(BaseModel):
    year: int
    month: int
    total_income: float
    total_expense: float
    net_profit: float
    company_name: Optional[str]
    
    class Config:
        from_attributes = True

class FinancialSummary(BaseModel):
    total_income: float
    total_expense: float
    net_profit: float
    profit_margin: float
    monthly_average: float
    top_categories: dict
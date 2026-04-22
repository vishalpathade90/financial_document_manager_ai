# Financial Document Manager

A FastAPI-based application for managing financial documents.

## Setup

1. Create and activate virtual environment:
   ```
   python -m venv .venv
   .venv\Scripts\Activate.ps1  # On Windows PowerShell
   ```

2. Install dependencies:
   ```
   pip install -r requirements.txt
   ```

## Running the Application

Run the application with:
```
python run.py
```

The API will be available at http://localhost:8000

## API Endpoints

- `GET /` - Welcome message
- `GET /health` - Health check
- `POST /api/v1/documents/upload` - Upload a document
- `GET /api/v1/documents/list` - List uploaded documents

## Project Structure

```
finacial_document_manager/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── api/
│   │   ├── __init__.py
│   │   └── documents.py
│   ├── models/
│   ├── services/
│   ├── middleware/
│   └── utils/
├── tests/
│   ├── test_api/
│   └── test_services/
├── uploads/
├── .venv/
├── requirements.txt
├── run.py
└── README.md
```
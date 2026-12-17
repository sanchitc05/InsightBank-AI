# Adding a New Bank Parser

All bank parsers live in `backend/app/parsers/` and inherit from `BaseParser` (`base_parser.py`).

## 1. Create the Parser Class

Create `backend/app/parsers/<bank>_parser.py` and subclass `BaseParser`:

```python
import pandas as pd
from app.parsers.base_parser import BaseParser


class MyBankParser(BaseParser):
    BANK_NAME = "MYBANK"

    def parse(self, file_path: str, ocr_text: str | None = None) -> pd.DataFrame:
        # Return a DataFrame with columns:
        # date, description, debit, credit, balance
        ...
```

Required output columns:
- `date`: transaction date
- `description`: raw narration/description string
- `debit`: float amount (0.0 for credits)
- `credit`: float amount (0.0 for debits)
- `balance`: float running balance

## 2. Register Detection & Factory Mapping

Update `backend/app/parsers/parser_factory.py`:

1. Add bank-identifying keywords/patterns to `detect_bank(file_path)`.
2. Map `"MYBANK"` to `MyBankParser` inside `get_parser(bank_name)`.

## 3. Add Unit Tests

Add sample fixture tests (using synthetic/anonymized text — never real bank statements) under `backend/tests/test_<bank>_parser.py` and run `pytest`.

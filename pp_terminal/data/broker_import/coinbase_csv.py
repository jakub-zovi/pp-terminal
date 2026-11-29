"""
    Copyright (C) 2025-26 Dipl.-Ing. Christoph Massmann <chris@dev-investor.de>

    This file is part of pp-terminal.
"""
import csv
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from pp_terminal.data.broker_import.models import ImportCandidate

_HEADER_MARKERS = {'Received Currency', 'Sent Currency'}
_RECURRING_DCA_AMOUNT = Decimal('250')
_RECURRING_DCA_DAYS = {1, 15}
_RECURRING_DCA_NOTE = 'Reccuring Investment - No Fee - Coinbase One'


def parse_csv(path: Path) -> list[ImportCandidate]:
    with path.open(encoding='utf-8-sig', newline='') as csv_file:
        reader = csv.DictReader(csv_file)
        if not _HEADER_MARKERS.issubset(set(reader.fieldnames or [])):
            return []
        return [candidate for row in reader if (candidate := _parse_row(row)) is not None]


def _parse_row(row: dict[str, str]) -> ImportCandidate | None:
    transaction_type = (row.get('Type') or '').strip().upper()
    if transaction_type not in {'BUY', 'SELL'}:
        return None
    date = datetime.strptime(row['Date'].strip(), '%m/%d/%Y %H:%M:%S').replace(second=0)
    if transaction_type == 'BUY':
        ticker = row.get('Received Currency') or None
        shares = Decimal(row['Received Quantity'])
        gross_amount = Decimal(row['Sent Quantity'])
        currency = row.get('Sent Currency') or 'EUR'
        net_cash = -gross_amount
    else:
        ticker = row.get('Sent Currency') or None
        shares = Decimal(row['Sent Quantity'])
        gross_amount = Decimal(row['Received Quantity'])
        currency = row.get('Received Currency') or 'EUR'
        net_cash = gross_amount
    return ImportCandidate(
        external_id=row.get('Transaction ID') or f'{date.isoformat()}-{transaction_type}',
        date=date,
        transaction_type=transaction_type,
        ticker=ticker,
        isin=None,
        currency=currency,
        shares=shares,
        gross_amount=gross_amount,
        fee=Decimal('0'),
        tax=Decimal('0'),
        net_cash=net_cash,
        note=_recurring_dca_note(transaction_type, date, gross_amount),
    )


def _recurring_dca_note(transaction_type: str, date: datetime, gross_amount: Decimal) -> str | None:
    if transaction_type == 'BUY' and date.day in _RECURRING_DCA_DAYS and gross_amount == _RECURRING_DCA_AMOUNT:
        return _RECURRING_DCA_NOTE
    return None

"""Helpers for PaymentAkaunts untraced (non-tracked balance) accounts."""
from decimal import Decimal


def is_untraced(account):
    return bool(getattr(account, 'untraced', False))


def effective_balance(account):
    if is_untraced(account):
        return Decimal('0')
    return Decimal(str(getattr(account, 'Amount', 0) or 0))


def can_cover(account, amount):
    """True if account can pay `amount` (always True when untraced)."""
    if is_untraced(account):
        return True
    try:
        need = Decimal(str(amount or 0))
    except Exception:
        need = Decimal('0')
    return effective_balance(account) >= need


def ensure_untraced_zero(account, save=True):
    if not is_untraced(account):
        return account
    if Decimal(str(account.Amount or 0)) != 0:
        account.Amount = Decimal('0')
        if save:
            account.save(update_fields=['Amount'])
    return account


def apply_debit(account, amount, set_balance=None):
    """
    Reduce account balance unless untraced.
    Returns (before, after) suitable for toaCash.before / toaCash.After.
    """
    if is_untraced(account):
        ensure_untraced_zero(account, save=True)
        return Decimal('0'), Decimal('0')

    before = Decimal(str(account.Amount or 0))
    if set_balance is not None:
        after = Decimal(str(set_balance))
    else:
        after = before - Decimal(str(amount or 0))
    account.Amount = after
    account.save(update_fields=['Amount'])
    return before, after


def apply_credit(account, amount):
    """Increase account balance unless untraced. Returns (before, after)."""
    if is_untraced(account):
        ensure_untraced_zero(account, save=True)
        return Decimal('0'), Decimal('0')

    before = Decimal(str(account.Amount or 0))
    after = before + Decimal(str(amount or 0))
    account.Amount = after
    account.save(update_fields=['Amount'])
    return before, after


def ledger_payload(account, paid_amount, before=None, after=None):
    """
    Amounts to store on wekaCash/toaCash.
    Untraced ledgers store zeros so payment reports (Amount__gt=0) hide them.
    """
    if is_untraced(account):
        return Decimal('0'), Decimal('0'), Decimal('0')
    amt = Decimal(str(paid_amount or 0))
    bf = Decimal('0') if before is None else Decimal(str(before))
    af = Decimal('0') if after is None else Decimal(str(after))
    return amt, bf, af


def mask_account_rows(rows):
    """Zero Amount in serialized account dicts when untraced."""
    for row in rows or []:
        if row.get('untraced'):
            row['Amount'] = 0
    return rows

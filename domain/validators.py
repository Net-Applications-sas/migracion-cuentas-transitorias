"""Pure business rules. No SAP, no filesystem, no I/O of any kind.

This is what makes unit testing possible: every function here is
tested with a plain input/output assertion, no mocking required.
This is where the old AA 'global functions' that did pure data
checks/transforms should end up -- the ones that did I/O go into
rpa_core/adapters or a new infrastructure module instead.
"""
from __future__ import annotations


def is_valid_customer_number(customer_number: str) -> bool:
    return customer_number.isdigit() and len(customer_number) == 10

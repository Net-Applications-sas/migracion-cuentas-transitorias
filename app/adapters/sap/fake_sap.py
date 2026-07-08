"""Test double for SapAdapter.

Lets workflow and domain tests run with no SAP Logon session at all --
this is what makes unit testing possible where the AA solution had none.

Usage:
    sap = FakeSapAdapter()
    workflow = ExampleWorkflow(sap=sap, settings=load_settings())
    workflow.run(customer_number="0000004711")
    assert sap.opened_transactions == ["XD03"]
"""
from __future__ import annotations


class FakeSapAdapter:
    def __init__(self, field_values: dict[str, str] | None = None):
        self.field_values: dict[str, str] = field_values or {}
        self.opened_transactions: list[str] = []
        self.pressed_buttons: list[str] = []
        self.status_bar = ""

    def connect(self) -> None:
        pass

    def open_transaction(self, tcode: str) -> None:
        self.opened_transactions.append(tcode)

    def set_field(self, field_id: str, value: str) -> None:
        self.field_values[field_id] = value

    def get_field(self, field_id: str) -> str:
        return self.field_values.get(field_id, "")

    def press_button(self, button_id: str) -> None:
        self.pressed_buttons.append(button_id)

    def read_status_bar(self) -> str:
        return self.status_bar

    def close(self) -> None:
        pass

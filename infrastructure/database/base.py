"""Interface (port) for SAP interaction.

Workflows and domain code must depend ONLY on this interface, never on
win32com or any concrete SAP implementation directly. This is the one
boundary in the whole architecture worth being strict about, because
SAP GUI scripting is the most fragile, most likely-to-change part of
the system -- exactly like it was in the AA solution.

Anything that implements these methods (SapGuiAdapter for real runs,
FakeSapAdapter for tests) can be swapped in without touching a single
workflow or domain file.
"""
from __future__ import annotations

from typing import Protocol


class SapAdapter(Protocol):
    def connect(self) -> None:
        """Attach to a running SAP Logon session."""
        ...

    def open_transaction(self, tcode: str) -> None:
        ...

    def set_field(self, field_id: str, value: str) -> None:
        ...

    def get_field(self, field_id: str) -> str:
        ...

    def press_button(self, button_id: str) -> None:
        ...

    def read_status_bar(self) -> str:
        ...

    def close(self) -> None:
        ...

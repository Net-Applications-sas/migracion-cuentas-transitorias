"""Concrete SAP adapter using the official SAP GUI Scripting API (COM).

This mirrors what AA's SAP recorder does under the hood, but explicitly:
it reads/writes real GUI element IDs via COM, instead of coordinate or
image-based clicking. SAP GUI Scripting must be enabled client-side and
server-side (same prerequisite your AA bot already relies on).

Install: pip install pywin32
"""
from __future__ import annotations

import logging
import time

from rpa_core.config import SapSettings
from rpa_core.exceptions import SapConnectionError, SapElementNotFoundError
from rpa_core.retry import retry

logger = logging.getLogger(__name__)

try:
    import win32com.client
except ImportError:  # lets this module be imported on non-Windows dev machines
    win32com = None


class SapGuiAdapter:
    """Implements the SapAdapter protocol (see adapters/base.py)."""

    def __init__(self, settings: SapSettings):
        self._settings = settings
        self._session = None

    def connect(self) -> None:
        if win32com is None:
            raise SapConnectionError("pywin32 is not available on this machine")
        try:
            sap_gui_auto = win32com.client.GetObject("SAPGUI")
            application = sap_gui_auto.GetScriptingEngine
            connection = application.Children(0)
            self._session = connection.Children(0)
            logger.info("Connected to SAP session: %s", self._settings.connection_name)
        except Exception as exc:
            raise SapConnectionError(f"Could not attach to SAP GUI session: {exc}") from exc

    @retry(times=3, delay_seconds=1.5)
    def open_transaction(self, tcode: str) -> None:
        self._session.findById("wnd[0]/tbar[0]/okcd").text = tcode
        self._session.findById("wnd[0]").sendVKey(0)  # Enter
        time.sleep(self._settings.action_wait_seconds)

    def set_field(self, field_id: str, value: str) -> None:
        self._find_element(field_id).text = value

    def get_field(self, field_id: str) -> str:
        return self._find_element(field_id).text

    def press_button(self, button_id: str) -> None:
        self._find_element(button_id).press()
        time.sleep(self._settings.action_wait_seconds)

    def read_status_bar(self) -> str:
        return self._session.findById("wnd[0]/sbar").text

    def close(self) -> None:
        self._session = None

    def _find_element(self, field_id: str):
        try:
            return self._session.findById(field_id)
        except Exception as exc:
            raise SapElementNotFoundError(field_id, self._settings.action_wait_seconds) from exc

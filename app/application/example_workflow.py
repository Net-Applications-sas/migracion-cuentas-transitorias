"""One module per AA 'User Story Task'.

A workflow ORCHESTRATES: it calls domain logic for decisions/validation
and the sap adapter for I/O. It should contain no business rules of its
own -- those belong in domain/. When migrating an AA user story task,
this is the file that gets a 1:1 new sibling for it.
"""

from __future__ import annotations

import logging

from rpa_core.adapters.base import SapAdapter
from rpa_core.config import Settings
from rpa_core.exceptions import WorkflowError

from app.domain.validators import is_valid_customer_number

logger = logging.getLogger(__name__)


class ExampleWorkflow:
    """Example: open a transaction, validate input, fill a field, read result.

    Replace with your real user story: keep the shape (validate -> act ->
    verify) even if the specific SAP steps differ.
    """

    TCODE = "XD03"
    CUSTOMER_FIELD = "wnd[0]/usr/txtRF02D-KUNNR"

    def __init__(self, sap: SapAdapter, settings: Settings):
        self._sap = sap
        self._settings = settings

    def run(self, customer_number: str = "0000004711") -> None:
        if not is_valid_customer_number(customer_number):
            logger.error("Número de cliente inválido: %s", customer_number)
            raise WorkflowError(f"Invalid customer number: {customer_number}")

        logger.info("Starting ExampleWorkflow for customer %s", customer_number)
        logger.debug("Abriendo transacción %s", self.TCODE)
        self._sap.open_transaction(self.TCODE)
        logger.debug("Asignando número de cliente %s en el campo %s", customer_number, self.CUSTOMER_FIELD)
        self._sap.set_field(self.CUSTOMER_FIELD, customer_number)
        self._sap.press_button("wnd[0]/tbar[1]/btn[0]")  # Enter/execute

        status = self._sap.read_status_bar()
        logger.info("SAP status bar: %s", status)

"""Entry point. Equivalent to the AA 'Main Task'.

Responsibilities ONLY:
 - load configuration
 - set up logging
 - wire dependencies (manual, no DI framework needed at this size)
 - select and run the requested workflow
 - handle top-level errors and exit codes

If you find business logic creeping in here, it belongs in a workflow
or in domain/ instead.
"""

from __future__ import annotations

import logging
import sys

from rpa_core.adapters.sap_gui import SapGuiAdapter
from rpa_core.config import load_settings
from rpa_core.logging_config import setup_logging

from domain.workflows.example_workflow import ExampleWorkflow

logger = logging.getLogger(__name__)


def main() -> int:
    settings = load_settings()
    setup_logging(settings.log_dir, settings.log_level)

    sap = SapGuiAdapter(settings.sap)

    try:
        sap.connect()
        workflow = ExampleWorkflow(sap=sap, settings=settings)
        workflow.run()
        return 0
    except Exception:
        logger.exception("Workflow failed")
        return 1
    finally:
        sap.close()


if __name__ == "__main__":
    sys.exit(main())

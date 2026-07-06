"""Unit tests for the workflow layer.

Uses FakeSapAdapter, so no SAP Logon session is required to run these --
this is the test coverage the AA solution never had.
"""

from rpa_core.adapters.fake_sap import FakeSapAdapter
from rpa_core.config import load_settings
from workflows.example_workflow import ExampleWorkflow


def test_example_workflow_opens_correct_transaction():
    sap = FakeSapAdapter()
    workflow = ExampleWorkflow(sap=sap, settings=load_settings())

    workflow.run(customer_number="0000004711")

    assert sap.opened_transactions == ["XD03"]
    assert sap.get_field(ExampleWorkflow.CUSTOMER_FIELD) == "0000004711"


def test_example_workflow_rejects_invalid_customer_number():
    sap = FakeSapAdapter()
    workflow = ExampleWorkflow(sap=sap, settings=load_settings())

    try:
        workflow.run(customer_number="abc")
        assert False, "expected a WorkflowError"
    except Exception as exc:
        assert "Invalid customer number" in str(exc)

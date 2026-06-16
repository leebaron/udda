"""
openclaw_adapter.py — L3 Runtime: OpenClaw Integration Adapter

Bridges OpenClaw runtime into UDDA L3 layer.
Translates OpenClaw events to the UDDA TAL-gated pipeline.
"""


class OpenClawAdapter:
    """
    Adapter between OpenClaw runtime and UDDA L3 layer.

    - Receives OpenClaw events
    - Tags with source for TAL classification
    - Passes through TAL gate before execution
    """

    def __init__(self, arbiter=None):
        self.arbiter = arbiter

    def receive_event(self, event: dict, arbiter_func=None) -> dict:
        """
        Receive an OpenClaw event, tag its source, and pass through TAL.

        Args:
            event: OpenClaw event dict with 'event_type', 'payload'
            arbiter_func: TAL ingress function

        Returns:
            dict: TAL-resolved event, or rejected/quarantined
        """
        event["source"] = "openclaw"
        event["source_tag"] = "runtime"

        if arbiter_func:
            return arbiter_func(event)

        return event

    @staticmethod
    def tag_source(event: dict) -> dict:
        """Tag event with L3 runtime source provenance."""
        event["source"] = "openclaw"
        event["source_tag"] = "runtime"
        event["level"] = "L3"
        return event

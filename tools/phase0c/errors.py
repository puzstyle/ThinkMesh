"""Exceptions shared by the Phase 0C runner, CLI layer and pipeline."""


class Stop(Exception):
    """A call ended in a stop code (or the budget ran out); the batch must not start another call."""

    def __init__(self, result, rec=None):
        super().__init__(result["code"])
        self.result = result
        self.rec = rec

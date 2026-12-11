"""Exceptions shared by the engine and whoever supplies its model calls."""


class Stop(Exception):
    """A call ended in a stop code (limit, auth, timeout, tool use, isolation) or the approved calls ran out.

    No further call of the run may start. The caller raises it; the pipeline records the partial run
    on .rec and re-raises.
    """

    def __init__(self, result, rec=None):
        super().__init__(result.get("code", "STOP"))
        self.result = result
        self.rec = rec

"""ThinkMesh Phase 1 engine: cross-review of a development planning draft into a handoff prompt.

Everything here is server logic without subprocesses or model calls (PDF text extraction aside).
A model call enters only through the caller the pipeline receives, so the same code runs with
the Mock caller in tests and with the sandboxed subscription CLIs in tools/phase1.
"""

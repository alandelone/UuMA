# Standalone Read-Only Observatory Architecture

> **Implementation clarification, 2026-12-04:** The description below records the original
> design. The current [adapter connection helper](../../src/uuma/observatory/adapters/base.py)
> opens SQLite with `mode=ro` and a five-second timeout; it does not append `nolock=1`.
> Read-only mode does not itself mean lock-free reads. The [source verification rule](../../rules/observatory-readonly-sources.md)
> specifies the intended read-only behavior. Check each adapter and the deployed version when
> assessing transaction boundaries, remote ownership, and contention.

The design separates the Observatory FastAPI service from the UuMA control-plane API and
intends business-source access to be read-only, with per-source degradation. Its own
`observatory.db` is a separate **writable** event cache and search index; it is not a business
database and is not opened read-only. The development adapter helper uses SQLite `mode=ro`
for existing source files, without `nolock=1`. Such reads may still contend with writers, so
read-only access does not guarantee non-blocking operation. Verify each adapter, remote owner,
service configuration and actual deployment when assessing isolation or availability.

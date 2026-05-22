# Concept — Load-Shedding Aware

> Sliced verbatim from the Macrosofty master value-adds roadmap (`macrosofty-workspace/docs/value-adds-roadmap.md`) on 2026-05-22.
> This is the source-of-truth scope for the project; the master roadmap is the canonical home and may have moved on since.
> Edits here are working notes — fold material changes back into the master roadmap entry too.

**Folded-in roadmap items:**

- **#29: Load-shedding aware **[Mzansi]**** — primary

---

### #29: Load-shedding aware **[Mzansi]**

**Status:** idea
**Audience:** every SA user with intermittent grid power
**Effort:** Small (1 weekend)

Plug into Eskom Sepush API → know when load shedding is happening at the user's address. Auto-queue heavy tasks (updates, large downloads, video renders) for online windows. Save aggressively. Warn early ("loadshed in 23 min — saving open documents").

**Why this matters specifically for SA:** every SA user spends time managing power. This automates it.

**Implementation:** existing Eskom Sepush API + Plasma background service.

---

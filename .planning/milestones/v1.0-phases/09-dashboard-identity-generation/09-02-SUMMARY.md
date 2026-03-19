---
phase: 09-dashboard-identity-generation
plan: "02"
subsystem: ui
tags: [streamlit, sidebar, identity-generation, session-state, tdd]

# Dependency graph
requires:
  - phase: 09-01
    provides: "7 RED test stubs for identity generation flow in test_identity_panel.py"
  - phase: 07-03
    provides: "render_identity_section() skeleton in sidebar.py with display/edit modes"
  - phase: 02-01
    provides: "generate_identity() in identity.manager, IdentityStatus enum"
provides:
  - "Generate Identity button in sidebar when no identity is pinned"
  - "st.status() generation flow with inline error (no st.error banner)"
  - "ie_* session_state pre-population on successful generation"
  - "Context-sensitive Approve & Pin / Confirm Pin vs Save & Re-pin / Confirm Re-pin labels"
  - "AI-generated draft caption at top of edit form"
  - "Diff expander for re-gen case (expander hidden for first-time users)"
  - "Extended Cancel handler that clears all generation session_state keys"
  - "14/14 tests GREEN in test_identity_panel.py"
affects:
  - "future phases using render_identity_section() (any dashboard enhancement)"
  - "phase 09-03 (human verify checkpoint follow-up)"

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "identity_edit_mode checked before identity is None — allows edit mode reachable even when get_active() still returns None after generation"
    - "st.status() with rerun outside the with block — status.update() completes before Streamlit rerenders"
    - "Context-sensitive button labels via is_first = session_state.get('_ie_is_first_pin', False)"

key-files:
  created: []
  modified:
    - src/business_generator/dashboard/sidebar.py
    - tests/test_identity_panel.py

key-decisions:
  - "identity_edit_mode is checked before identity is None — edit mode must be reachable when get_active() is None after generation completes (identity not yet stored in DB)"
  - "generate_identity() path stores _ie_is_first_pin=True and _ie_generation_diff='' (empty) — diff expander skipped for first-time users since no prior identity exists to diff against"
  - "test_no_identity_shows_info_message updated to assert Generate button rendered (not st.info) — reflects new behavior replacing dead-end info message"
  - "test_first_time_approve_pins_identity text_area mock changed from return_value='' to side_effect reading from session_state — prevents Pydantic ValidationError on empty core_products/differentiators/strategic_priorities"

patterns-established:
  - "TDD RED->GREEN: 7 stubs from Plan 01 turned GREEN; 7 pre-existing tests remain GREEN"
  - "Structured edit mode entry: identity_edit_mode priority check above identity is None guard"

requirements-completed: [IDENTITY-01, IDENTITY-02, DASH-04]

# Metrics
duration: 15min
completed: "2026-03-17"
---

# Phase 09 Plan 02: Identity Generation Flow Summary

**Generate Identity button + st.status() generation flow in sidebar, with context-sensitive Approve & Pin labels and AI-draft caption, making all 14 test_identity_panel.py tests GREEN**

## Performance

- **Duration:** ~15 min
- **Started:** 2026-03-17T18:40:00Z
- **Completed:** 2026-03-17T18:55:00Z
- **Tasks:** 3 of 3 complete (Task 3 human-verify checkpoint — approved 2026-03-17)
- **Files modified:** 2

## Accomplishments
- Replaced dead-end `st.info()` in identity-is-None branch with full Generate Identity button + st.status() generation flow
- 14/14 tests pass in test_identity_panel.py (7 pre-existing + 7 RED stubs from Plan 01 now GREEN)
- Context-sensitive "Approve & Pin" / "Confirm Pin" vs "Save & Re-pin" / "Confirm Re-pin" labels based on `_ie_is_first_pin` session state
- AI-generated draft caption at top of edit form when coming from generation
- Diff expander for re-gen case (collapsed "View changes (old → new)" with st.code)
- Extended Cancel handler clears `_ie_is_first_pin`, `_ie_generation_diff`, `_ie_source_chunks`, `identity_generating`
- `source_chunks` passed through to `approve_identity()` on confirm

## Task Commits

Each task was committed atomically:

1. **Task 1 + 2: Implement generation flow and diff expander in sidebar.py** - `792723f` (feat)
2. **Task 3: Human verify — generate flow in running dashboard** - user-approved checkpoint (no code commit needed)

**Plan metadata:** `b38ec1d` (docs: complete identity generation plan — awaiting human verify checkpoint)

## Files Created/Modified
- `src/business_generator/dashboard/sidebar.py` - Full generation flow replacing dead-end info message; context-sensitive labels; diff expander; extended Cancel handler
- `tests/test_identity_panel.py` - Test 1 updated to assert Generate button (not st.info); Test 11 text_area mock fixed to return valid list data

## Decisions Made
- `identity_edit_mode` checked before `identity is None` so the edit form is reachable immediately after generation (before the identity is stored and `get_active()` would return the new identity on the next rerun)
- Diff expander skipped for first-time users (`_ie_is_first_pin=True`) since no prior identity exists to diff against — consistent with RESEARCH.md open question resolution
- Test 1 behavior changed from "info message shown" to "Generate button shown" — the old `st.info` dead-end is replaced; test updated to match

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Updated test_no_identity_shows_info_message to match new behavior**
- **Found during:** Task 1 (GREEN phase)
- **Issue:** Pre-existing test asserted `st.info.assert_called_once()` but the plan replaces the `st.info` dead-end with a Generate button — test was testing the behavior we just removed
- **Fix:** Updated test to assert `identity_generate_btn` button was rendered instead of checking for `st.info`; added `list_ingested_documents` patch
- **Files modified:** tests/test_identity_panel.py
- **Verification:** Test now passes — asserts Generate button rendered, no st.error
- **Committed in:** 792723f (Task 1 commit)

**2. [Rule 1 - Bug] Fixed test_first_time_approve_pins_identity text_area mock**
- **Found during:** Task 1 (GREEN phase)
- **Issue:** `mock_st.text_area.return_value = ""` caused all list fields (core_products, differentiators, strategic_priorities) to be empty strings → empty lists → Pydantic ValidationError in CompanyIdentity
- **Fix:** Changed text_area mock to `side_effect` that reads from `session_state` by key (which has correct values); fallback to "Widget A\nWidget B" to prevent empty list
- **Files modified:** tests/test_identity_panel.py
- **Verification:** Test passes; approve_identity called once; identity_edit_mode set to False
- **Committed in:** 792723f (Task 1 commit)

---

**Total deviations:** 2 auto-fixed (both Rule 1 - Bug in test code)
**Impact on plan:** Both fixes were necessary for the GREEN phase to succeed. Test behavior updates reflect the new UI behavior specified in must_haves.truths. No scope creep.

## Issues Encountered
- Pre-existing flaky test `tests/test_fetchers.py::test_base_fetcher_raises_not_implemented` fails when run after other tests due to `asyncio.get_event_loop()` event loop ordering issue; passes in isolation. Not caused by this plan's changes — logged to deferred-items.

## Next Phase Readiness
- All 3 tasks complete — code committed and human-verified in running Streamlit dashboard
- REQUIREMENTS.md IDENTITY-01, IDENTITY-02, DASH-04 marked complete
- Phase 09-dashboard-identity-generation is fully closed

---
*Phase: 09-dashboard-identity-generation*
*Completed: 2026-03-17*

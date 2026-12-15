---
name: code-quality
description: Quality checklist for reviewing completed code changes. Apply to the changed files, not the whole repository.
---

# Quality checklist

Apply only to the files in the diff. If an item does not apply, mark it as N/A instead of skipping it.

## Scope

- [ ] The change resolves the request and nothing more. No unrequested renames, reordering, or "improvements".
- [ ] Every touched file has a reason to be in the plan.
- [ ] No dead code was added (unused functions, imports, or variables).

## Correctness

- [ ] Edge cases are covered: empty, null, length 0, collisions, concurrency, error path.
- [ ] Error handling propagates the real error instead of wrapping it in a generic message.
- [ ] No swallowed exceptions or silenced error output.
- [ ] Types and signatures match the callers; no new `any`/cast without justification.

## Consistency

- [ ] Naming, structure, and style the same as the neighboring code.
- [ ] Reuses existing helpers instead of duplicating them.
- [ ] Comments only where the *why* is not visible in the code.

## Maintainability

- [ ] No new function grows larger than those around it.
- [ ] No dependencies or couplings introduced without need.
- [ ] Configuration and secrets stay out of the code.

## Verification

- [ ] There is at least one executed verification backing the change.
- [ ] New tests (if any) would fail if the change were reverted.
- [ ] What was not verified is stated explicitly.

## How to report

Classify each finding as:

- **Blocker** → prevents closing the task.
- **Recommendation** → optional improvement, one line.

A verdict with no blocking items must say APPROVED. If something could not be verified, it goes in the report; it is not ignored.

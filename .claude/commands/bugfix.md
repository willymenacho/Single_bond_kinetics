---
description: Fix a bug directly; delegate only when explicitly requested in the arguments.
argument-hint: <descripción del bug>
---

Fix this bug: $ARGUMENTS

Investigate and apply the minimal fix yourself by default. This command does not authorize extra specialists, automatic QA phases or retry loops. Only the developer agent's configuration-gated Graphify-maintenance exception may run without another delegation request; otherwise delegate only when explicitly requested in the arguments. Ask for missing reproduction details when necessary and run only relevant checks.

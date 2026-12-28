# FinLit Sandbox engineering instructions

After each task that changes project files, run the relevant checks, review the diff, commit the scoped changes and push them to the corresponding branch on origin (https://github.com/Archit1906/finlit_sandbox.git). Verify the remote commit and report any failure. Preserve unrelated local edits and remote history. Never force-push or include secrets.

Read docs/IMPLEMENTATION_STATUS.md and the approved V2.0 specification before editing. Preserve the PDF, both Word documents and their feature IDs. Update the tracker and design or architecture notes with each scoped change. A feature earns Tested status only with reproducible evidence. Stop at the requested phase boundary.

Keep one FastAPI application and one PostgreSQL transaction boundary per financial command. Routes validate contracts, services authorize ownership and orchestrate, repositories persist, engines compute deterministic results without network or wall-clock access. Preserve shared stock infrastructure and historical journal compatibility. Follow the 12-module, 90-feature scope in docs/IMPLEMENTATION_STATUS.md and keep the 24 archived identifiers in docs/PHASE_4_8_MANIFEST.md. Keep independent practice and life simulation books isolated.

Use Decimal from validated strings and explicit units, scale and rounding. Balance postings, reserve cash or units before fills, use idempotency keys and concurrency control. Reconcile projections to the journal. Pin input versions, restrict data by publication time and branch decisions without rewriting originals. Escalate unresolved financial assumptions before implementing them.

Use semantic V2.0 tokens, accessible native semantics and responsive layouts. Keep calculation authority on the server. Treat every browser input and model response as untrusted. Check object ownership on every private resource. Keep secrets server-side and out of logs and version control. AI may read minimized verified context and produce education only. Use virtual funds exclusively.

Run the README checks for affected layers. For money paths add invariant, concurrency, precision, replay and point-in-time tests against PostgreSQL. Include keyboard, contrast and reduced-motion checks for changed UI. Record commands, results and verification gaps. Keep generated outputs and local environments ignored.

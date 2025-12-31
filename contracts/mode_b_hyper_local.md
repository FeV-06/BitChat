1. Purpose

Mode B exists to maximize responsiveness and local conversational relevance, prioritizing immediacy over reach, persistence, and long-term storage.

2. Guarantees (What the system attempts)

Messages are delivered quickly within dense or proximal peer clusters.

Messages are prioritized during transmission over long-lived traffic.

Messages are short-lived and aggressively expired.

Storage is biased toward current, locally relevant context.

Failures are detected quickly and surfaced to the user.

This mode is optimized for speed, not certainty.

3. Non-Guarantees (What the system explicitly does NOT promise)

Delivery beyond a small number of hops is not guaranteed.

Eventual delivery is not guaranteed.

Messages may be dropped silently if peers are not immediately available.

Messages are not preserved for later forwarding.

Reliability is sacrificed if it conflicts with responsiveness.

Expecting long-range propagation in this mode is a misuse of the system.

4. Failure Semantics (What failure looks like)

A message may expire quickly if not delivered within its short TTL window.

A message may be dropped without retry under congestion.

A message may fail due to transient partitioning.

The user may see “Failed” or “Timed Out” shortly after sending.

These outcomes indicate context loss, not system malfunction.

5. Mode Boundaries (Explicit prohibitions)

Mode B explicitly forbids:

Long-term storage of messages.

Epidemic or wide fan-out propagation.

Retaining stale context for fairness or completeness.

Masking delivery failure to preserve UX illusion.

Any feature that prolongs message life at the cost of immediacy violates this mode
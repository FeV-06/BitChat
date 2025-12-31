1. Purpose

Mode A exists to maximize delivery probability across disjoint paths, prioritizing reach and survivability over timeliness, battery usage, and conversational relevance.

2. Guarantees (What the system attempts)

Messages are propagated opportunistically across multiple peers using store-and-forward behavior.

Messages are retained locally for extended periods, subject to storage limits and expiry.

Duplicate deliveries are safely ignored; message integrity is preserved end-to-end.

Delivery may occur across multiple hops and extended time windows.

Messages expire only after exceeding a large hop or time threshold.

These guarantees are best-effort and depend on peer encounters.

3. Non-Guarantees (What the system explicitly does NOT promise)

Timely delivery is not guaranteed.

Delivery acknowledgement is not guaranteed.

Messages may arrive hours, days, or never.

Messages may be evicted before delivery due to storage pressure.

Battery efficiency is not optimized for immediacy.

Fairness between messages or users is not enforced.

Expecting conversational behavior in this mode is a misuse of the system.

4. Failure Semantics (What failure looks like)

A message may circulate for an extended period and expire naturally without delivery.

A message may be evicted to make room for newer messages.

A message may loop through peers and exhaust its TTL.

The user may see “Sent to Mesh” indefinitely with no confirmation.

These outcomes are expected behavior, not errors.

5. Mode Boundaries (Explicit prohibitions)

Mode A explicitly forbids:

Prioritizing immediacy over propagation.

Dropping messages solely due to latency.

Treating lack of acknowledgement as an error.

Assuming peer density or stable connectivity.

Any feature that weakens reach in favor of speed violates this mode.
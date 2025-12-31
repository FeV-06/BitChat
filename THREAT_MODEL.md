1. Purpose & Scope

This document defines the threat model for the BLE Mesh Messaging System.

The system is designed to operate without servers, infrastructure, or global coordination, using opportunistic peer-to-peer communication over Bluetooth Low Energy (BLE).

This document describes:

what threats the system attempts to mitigate

what threats are explicitly accepted

how the system behaves under failure or attack

2. System Model

The system consists of:

End-user devices acting as equal peers

Encrypted, content-addressable messages

Store-carry-forward routing over intermittent BLE links

Two operational modes with different delivery philosophies

There is no central authority, no global clock, and no trusted relay.

All nodes are treated as potentially unreliable.

3. Assets We Protect

The system is designed to protect:

Message content confidentiality
Messages are encrypted end-to-end. Intermediary peers cannot read message contents.

Message integrity
Messages cannot be altered without detection.

Protocol correctness under disorder
Duplicate packets, reordering, partial transfers, and disconnections do not corrupt state.

Honest user expectations
The UI is designed to avoid implying guarantees the system cannot provide.

4. Adversary Model

The system assumes adversaries who may:

Relay messages selectively or maliciously

Replay previously valid packets

Attempt to exhaust storage or bandwidth

Observe metadata such as timing, size, and frequency

Operate fully within protocol rules

The system does not assume:

nation-state adversaries

cryptographic breaks

physical device compromise

trusted infrastructure

5. Explicit Non-Goals

The system explicitly does not attempt to:

Hide metadata (timing, size, TTL, mode)

Guarantee message delivery

Detect or prevent selective message dropping

Provide anonymity against traffic analysis

Ensure fairness across users or messages

Provide real-time communication guarantees

Failure to meet these goals is expected behavior, not a defect.

6. Attack Classes & System Response
Metadata Analysis

Accepted. The system does not attempt to obfuscate metadata.

Replay Attacks

Accepted and bounded.
Replayed messages are deduplicated and naturally expire via TTL.
Optional debug-only observability may flag late reappearances.

Storage Exhaustion

Mitigated via fixed-capacity storage, eviction policies, rate limits, and probabilistic drops.

Selective Relay Denial

Accepted. The system does not attempt to detect or punish selective dropping.

OS-Level Interference

Accepted. The system surfaces constraints honestly and adapts behavior accordingly.

7. User Responsibility & Expectations

Users are expected to understand that:

Message delivery is probabilistic

Messages may arrive late or never

Local context and urgency depend on operational mode

Some failures occur silently by design

The system prioritizes honesty over reassurance.

8. Residual Risk Acknowledgement

Due to the absence of infrastructure, global state, or trusted relays, some risks cannot be eliminated.

Use of this system implies acceptance of:

Unpredictable delivery

Metadata exposure

Silent failures

Adversarial but protocol-compliant peers

These risks are inherent to the problem domain.
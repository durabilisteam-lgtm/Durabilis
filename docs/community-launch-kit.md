# Durabilis Developer Community Launch Kit

This document is the source of truth for organic, developer-first outreach. All public-facing copy should remain factual, respectful, and consistent with the repository's current implementation.

## 1. Positioning

**One-line description**

Durabilis is an experimental, open-source project exploring application-layer post-quantum authentication workflows for blockchain applications, with a Python wallet, SHRINCS-based signing, a Solidity Quantum Registry, and BNB Smart Chain integration.

**Primary audience**

- Blockchain and smart-contract developers
- Post-quantum cryptography researchers and practitioners
- Python developers interested in wallet security
- Open-source maintainers and security reviewers
- BNB Chain testnet users willing to provide technical feedback

**Primary call to action**

Review the code, reproduce the documented tests, and open a focused issue with findings.

**Canonical links**

- Repository: https://github.com/durabilisteam-lgtm/Durabilis
- Issues: https://github.com/durabilisteam-lgtm/Durabilis/issues
- Discussions: https://github.com/durabilisteam-lgtm/Durabilis/discussions
- Documentation: https://github.com/durabilisteam-lgtm/Durabilis/tree/main/docs

Do not publish a website, social account, chat invite, audit report, release, or deployed contract address unless the project maintainers have verified that exact destination and its current status.

## 2. Claims and disclosure rules

Durabilis is experimental reference/educational software under active development. The repository is not independently security-audited. Do not use significant funds or production credentials.

Use these descriptions:
- "Explores post-quantum authentication workflows."
- "Uses a SHRINCS-based application-layer signing and verification workflow."
- "The current architecture uses off-chain signature verification and an on-chain registry/attestation."
- "BNB Smart Chain Testnet work is in progress."

Do not claim:
- Quantum-proof, quantum-secure, unhackable, or guaranteed future-proof.
- Independent audit, certification, formal verification, or production readiness.
- Trustless on-chain SHRINCS verification.
- BIP or standards compliance beyond the exact scope documented in the repository.
- Partnerships, endorsements, grants, exchange listings, adoption, or user numbers that have not been confirmed.
- That a testnet deployment is live unless its address, chain ID, source verification, and status have been checked and published.

Never frame the token or presale as an investment opportunity or promise returns. Developer outreach should lead with code, reproducibility, limitations, and requests for technical review—not token price or fundraising.

## 3. Short project introduction

> Durabilis is an experimental open-source project exploring post-quantum authentication workflows for blockchain applications. It combines a Python wallet, SHRINCS-based application-layer signing, a Solidity Quantum Registry, and BNB Smart Chain integration. The current design uses off-chain signature verification with on-chain registry state; it does not claim trustless on-chain SHRINCS verification. We welcome developers and cryptography reviewers to inspect the implementation, reproduce tests, and share concrete feedback.
>
> Code: https://github.com/durabilisteam-lgtm/Durabilis

## 4. Platform-ready outreach

### X / project account

**Post 1 — project introduction**

We're building Durabilis: an experimental open-source project exploring post-quantum authentication workflows for blockchain applications.

Python wallet • SHRINCS-based signing • Solidity Quantum Registry • BNB Chain testnet development.

We welcome code reviews, reproducible bug reports, and cryptography feedback.

GitHub: https://github.com/durabilisteam-lgtm/Durabilis

Experimental software; not audited or production-ready.

**Post 2 — technical architecture**

How should a blockchain application connect a post-quantum signing workflow to on-chain identity state?

Durabilis explores this with a Python wallet, challenge-bound SHRINCS signatures, off-chain verification, and a Solidity Quantum Registry.

Architecture and implementation: https://github.com/durabilisteam-lgtm/Durabilis

We'd value critical technical feedback.

**Post 3 — contributor call**

Looking for developers and security-minded contributors to review Durabilis.

Good first contributions:
- Reproduce the Python test suite
- Review wallet state-management logic
- Inspect Solidity access control and accounting
- Improve testnet setup documentation
- Report reproducible bugs

Start here: https://github.com/durabilisteam-lgtm/Durabilis/issues

### Reddit / community forum post

**Suggested title:** Building an experimental post-quantum authentication workflow for blockchain — looking for technical review

**Body:**

Hi everyone,

I'm sharing Durabilis, an experimental open-source project exploring how application-layer post-quantum authentication workflows could be used alongside blockchain applications.

The repository currently includes a Python wallet, SHRINCS-based signing and verification paths, Solidity contracts including a Quantum Registry, and BNB Smart Chain integration work.

A key architectural detail: signature verification is currently performed off-chain, while the registry stores on-chain state/attestation. This is not trustless on-chain SHRINCS verification, and the project is not independently audited or production-ready.

I'd particularly appreciate feedback on:
1. Cryptographic API boundaries and challenge construction
2. Wallet state persistence and recovery assumptions
3. Smart-contract access control and accounting
4. Test coverage and reproducible build practices

Repository: https://github.com/durabilisteam-lgtm/Durabilis

I'm sharing this for technical feedback, not as an investment promotion. Please let me know if this type of project post is not appropriate for this community.

### Hacker News — Show HN

**Title:** Show HN: Durabilis – experimenting with post-quantum authentication for blockchain apps

**Body:**

Durabilis is an experimental open-source project exploring application-layer post-quantum authentication workflows for blockchain applications.

It combines a Python wallet, SHRINCS-based signing and verification, a Solidity Quantum Registry, and BNB Smart Chain integration. The current design verifies signatures off-chain and records relevant registry state on-chain; it does not implement trustless on-chain SHRINCS verification.

I'm looking for feedback on the architecture, cryptographic boundaries, wallet state management, and contract security. The code and test instructions are public.

This is reference/educational software, has not undergone an independent security audit, and is not intended for production use or significant funds.

Repository: https://github.com/durabilisteam-lgtm/Durabilis

### Developer blog / DEV Community

**Suggested title:** Exploring Post-Quantum Authentication Workflows for Blockchain Applications with Durabilis

Use the companion article at `docs/community-technical-introduction.md`. Adapt it to the publication's rules and include the repository link.

## 5. Where and how to participate

Prioritize communities where maintainers permit project showcases or technical feedback:
- Hacker News: use Show HN only when the repository has a reproducible quick start and a meaningful demo.
- Reddit: read each subreddit’s rules and recent moderator guidance before posting. Some crypto and security communities prohibit self-promotion.
- DEV Community: publish a technical article, disclose that it is a project maintained by the author/team, and invite criticism.
- BNB Chain developer channels: ask technical questions and share testnet progress only in channels that allow project updates.
- Post-quantum/open-source communities: lead with a narrow research or implementation question, not a token pitch.

Do not mass-post identical copy. Do not send unsolicited bulk direct messages, buy votes/stars, create fake accounts, or ask people to endorse the project without reviewing it. Reply to questions transparently and correct inaccurate claims promptly.

## 6. Two-week organic launch sequence

| Day | Action | Evidence of completion |
|---|---|---|
| 1 | Review README, quick start, docs, and security limitations | Fresh clone can follow the documented setup |
| 2 | Verify test commands and CI status | Link to passing workflow runs, with platform coverage stated accurately |
| 3 | Create or curate beginner-friendly issues | Issues have scope, expected behavior, and acceptance criteria |
| 4 | Publish the technical introduction | Public article URL |
| 5 | Share one technical X post | Public post URL |
| 6 | Join relevant developer discussions and answer questions | Useful replies; no promotional spam |
| 7 | Publish a short development log | What changed, tests run, known limitations |
| 8 | Submit Show HN if the demo and quick start are ready | Submission URL |
| 9 | Share in one suitable Reddit community after checking rules | Post URL and moderator response if any |
| 10 | Contact a relevant BNB Chain developer channel | Accepted post or useful technical discussion |
| 11 | Ask for review of one precise cryptographic design question | Review request and responses |
| 12 | Triage feedback and reproduce reported issues | Linked issues and test evidence |
| 13 | Publish a contributor-focused update | Updated good-first-issue list |
| 14 | Review outcomes and adjust messaging | Short metrics report and next actions |

This is a sequence, not a requirement to post every day. Skip a channel if its rules prohibit the content or if the repository is not ready.

## 7. Contributor onboarding checklist

Before asking for contributors, ensure:
- [ ] README quick start works from a clean checkout.
- [ ] Supported Python and Node versions are stated.
- [ ] Test commands and expected outputs are documented.
- [ ] CI badges link to the correct workflows.
- [ ] Security limitations and responsible disclosure instructions are visible.
- [ ] No private keys, seed phrases, RPC secrets, or personal data are committed.
- [ ] Good first issues are small, actionable, and genuinely available.
- [ ] Testnet-only instructions clearly identify chain ID 97 and disposable wallets.
- [ ] Any published contract addresses are verified against the intended network.

## 8. Measurement

Track quality rather than vanity metrics:
- Unique contributors opening substantive issues or pull requests
- Reproducible bug reports
- Independent technical reviews
- Successful clean-checkout test runs reported by others
- Documentation improvements and resolved onboarding blockers
- Meaningful discussion from relevant developer communities

Do not treat impressions, follower counts, or stars as proof of security, adoption, or product-market fit.

## 9. Weekly project update template

**Durabilis development update — [date]**

- Shipped:
- Tests run:
- What is still experimental:
- Known limitations:
- Help wanted:
- Next milestone:
- Repository: https://github.com/durabilisteam-lgtm/Durabilis

Only include claims supported by merged code, reproducible test results, or verified public records.

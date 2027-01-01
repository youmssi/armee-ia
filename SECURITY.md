# Security policy

shù is a defence product: a flaw in it is a flaw in every network it
protects. Thank you for reporting responsibly.

## Reporting a vulnerability

- **Do not open a public issue.**
- Use GitHub's private vulnerability reporting: the **Security** tab of this
  repository, then **Report a vulnerability**.
- If you cannot use GitHub, write to contact@mrvin100.de (MRVIN100, the
  publisher of shù).
- Include what is affected (unit and version or commit), how to reproduce it, and
  the impact you observed.

We acknowledge a report within three working days and agree a disclosure date
with you. Reporters are credited in the release notes unless they prefer not to be.

## Scope

In scope: the agents (`guard`, `patrol`, `decoys`), `hq`, `general`, the
Protobuf contracts and their signatures, and the install scripts.

Out of scope: the attack scripts in `lab/`, which are deliberately offensive and
run only inside the isolated lab.

## Supported versions

Before the first release, only the latest commit on `develop` is supported.

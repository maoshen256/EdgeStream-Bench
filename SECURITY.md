# Security

The offline auditor accepts local files. Treat traces as potentially sensitive. Use synthetic reproductions and keep private data, hostnames, absolute paths, stream addresses and credentials out of issues.

For a suspected vulnerability, use **Security → Report a vulnerability** on the repository when private reporting is enabled. [GitHub's private reporting guide](https://docs.github.com/en/code-security/how-tos/report-and-fix-vulnerabilities/report-privately) explains the process. If that option is unavailable, request a private contact channel from a maintainer without disclosing details publicly.

Share the affected version, operating system family, Python version, expected behavior and a minimal synthetic reproducer privately. A maintainer should reproduce the report, assess affected versions, coordinate a fix and add a regression test before disclosure. No response time or support window is guaranteed.

The command reads events into memory and limits individual records. For unknown large inputs, use a disposable environment with resource limits. An interrupted write can leave a partial output directory. Use a fresh destination when retrying.

# Security policy

## Reporting a vulnerability

Report a vulnerability privately with GitHub's private vulnerability reporting: open this repository's Security tab and choose "Report a vulnerability". Please don't report one in a public issue.

Private vulnerability reporting is switched on once the repository is public.

A useful report includes:

- the Clone version, from `.claude-plugin/plugin.json`
- steps to reproduce
- what leaked, ran or was written

## Supported versions

Only the latest release on `main` is supported.

## In scope

- Anything that could leak a user's local profile data or briefs. For example, preference excerpts from `profile.json` or a personal brief leaving the machine.
- Anything that makes Clone or its advisors run commands or write files unexpectedly. For example, a file in the repo under discussion that gets an advisor to run a shell command, including an advisor that repo supplies through its own brief.
- Anything that gives an advisor write tools. For example, a bundled advisor or Clone's own routing ending up with Edit, Write or Bash.

## Out of scope

- Behavior of Claude Code itself.
- Third-party connectors.
- An advisor agent file you wrote or chose to install yourself. It has the tools that file grants, and Clone uses it as written.
- Wrong or weak advice that leaks nothing, runs nothing and writes nothing. Report it in a public issue.

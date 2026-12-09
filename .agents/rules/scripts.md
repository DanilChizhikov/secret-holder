# Scripts Rules

## Check Existing Scripts First

- Before writing any helper script or long one-off shell command, read `scripts/README.md` and reuse an existing script if it covers the task.

## Propose Saving Reusable Scripts

- If during a task you write a script (shell, Python or any other) that automates an action likely to be repeated, then at the end of the task propose saving it into `scripts/`.
- Save it only after the user agrees.
- Do not propose saving throwaway scripts tied to a single task.

## Saved Script Requirements

- Location: `scripts/`.
- Paths are resolved relative to the script location, not the current working directory.
- Has `-h` with usage.
- Shell scripts are executable (`chmod +x`).

## scripts/README.md

- Every script in `scripts/` must be described in `scripts/README.md`.
- When a script is added, changed or removed, update `scripts/README.md` in the same commit.
- Each script is described in this format:

````markdown
---
script: script.sh

description: What the script does, in one or two sentences.

Options:
- `-r` what the flag does
- `-n` what the flag does (required / default value / repeatable)

Env:
- `VARIABLE_NAME` what it overrides

> [!IMPORTANT]
> Destructive or irreversible side effects.

example:

```sh
./script.sh
./script.sh -r
```
___
````

- Fields are separated by blank lines.
- `Options` is a bullet list, one flag per line. Omit the block if the script has no flags.
- `Env` is a bullet list of environment variables the script reads. Omit the block if there are none.
- `> [!IMPORTANT]` is required when the script deletes data, containers, images or files, or touches production. Omit it otherwise.
- `example` lists the most common invocations, one per line.

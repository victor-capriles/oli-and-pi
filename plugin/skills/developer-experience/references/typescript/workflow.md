# TypeScript workflow

Use the project's existing package manager, tool configuration, and scripts when they already cover the workflow. Add any missing commands through that same setup. The [TypeScript standards](../../../typescript/SKILL.md) cover how to write and review the code.

## Set up a new Node.js project

Use Node.js 24.12 or newer and the pnpm version pinned in the [package template](./templates/package.json). Copy the template scripts and development dependencies into the project's `package.json`. For a new manifest, set its `name` to the project name and keep `private` enabled for an application or local tooling package.

Copy [tsconfig.json](./templates/tsconfig.json), [eslint.config.mjs](./templates/eslint.config.mjs), and [.prettierignore](./templates/.prettierignore) to the project root. If the project already has equivalent configuration, merge the relevant settings and keep the project's source, test, and generated-file paths. The sample TypeScript configuration uses strict checking, explicit file extensions for relative imports, and syntax that Node can run with built-in type stripping.

Run `pnpm install` and commit the generated `pnpm-lock.yaml` in the project. In CI, use the same Node and pnpm versions and run `pnpm install --frozen-lockfile` followed by `pnpm run check`.

## Everyday commands

| Command | Behavior |
| --- | --- |
| `pnpm run format` | Apply Prettier formatting. This can change files. |
| `pnpm run lint` | Run ESLint with the recommended typescript-eslint rules. |
| `pnpm run typecheck` | Run the TypeScript compiler without emitting files. |
| `pnpm run check` | Check formatting, lint, type-check, then run the default Vitest suite. Stop at the first failure and leave source files unchanged. |
| `pnpm test` | Run the default Vitest suite once. |

Document setup and these commands in the project's developer guide. Use `pnpm run check` locally and in CI. Use `pnpm test` for a test-only run.

## Verify the template

Copy the contents of `templates/`, including `.prettierignore`, to a scratch project. Run `pnpm install` followed by `pnpm run check`. The quality tests use a temporary project to exercise successful checks and failures in formatting, lint, type checking, and tests.

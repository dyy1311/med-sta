# Document map

[中文](./README.md)

This directory holds the guides that ship with the public release. Read the row that matches what you are about to do. Each guide exists in Chinese and English. The README at the repository root is still the first page GitHub opens. It has the install steps and the config fill-in instructions.

## Guides

| You want to | Chinese | English |
|---|---|---|
| Install, start, and fill in the config files | [README](../../README.md) | [README.en.md](../../README.en.md) |
| See what the product does and how one analysis proceeds | [产品说明](./product-guide.md) | [product-guide.en.md](./product-guide.en.md) |
| See the product limits and the facts code changes must keep | [项目画像](./project-profile.md) | [project-profile.en.md](./project-profile.en.md) |
| Find the files to edit and run the tests | [开发入口](./develop.md) | [develop.en.md](./develop.en.md) |
| Write a feature spec and see how its folder moves | [规格说明](./spec.md) | [spec.en.md](./spec.en.md) |
| Change only the frontend, or point the page at another API | [前端说明](../../frontend/README.md) | [frontend/README.en.md](../../frontend/README.en.md) |

There are two config samples. The README section “How to fill in the config files” says what to type:

- [`.env.example`](../../.env.example) at the repository root, copied to `.env`
- [`frontend/.env.example`](../../frontend/.env.example), copied to `frontend/.env` only when the API is not `http://localhost:8000`

## Diagrams and release evidence

- Start with the [project overview](figures/overview.en.svg) for the two analysis paths and the [architecture diagram](figures/architecture.en.svg) for module responsibilities.
- Read the [0.3.0 report](../reviews/v0.3.0-follow-up.en.md) and [implementation plan](../superpowers/plans/2026-12-18-v030.en.md) for current measurements and limitations.
- Earlier versions are documented in the [0.2.0 report](../reviews/v0.2.0-follow-up.en.md), [0.1.2 report](../reviews/v0.1.2-follow-up.en.md), and [original review](../reviews/v0.1.0-review.en.md) with its [architecture](../reviews/v0.1.0-architecture.en.md) and [tool inventory](../reviews/v0.1.0-tools.en.csv).

## Not in this public release

These stay on the maintainer's machine:

- the full text of the 8th-edition medical statistics textbook, one clinical baseline table, and two methodology compilations
- early internal architecture sketches, method working notes, the teaching handbook, historical design notes, the timeline, and internal evaluations
- finished or abandoned historical specs, and the internal todo list

Older Git history may still contain copies. This version does not rewrite history. The public explanation is this directory and the repository README. The statistical rules are the tool registry in the code and the [product guide](./product-guide.en.md).

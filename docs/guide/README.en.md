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

## Release review

The [architecture diagrams](../reviews/v0.1.0-architecture.md) and [tool features](../reviews/v0.1.0-tools.csv) describe v0.1.0. The [engineering review](../reviews/v0.1.0-review.md) and [proposed patch plan](../superpowers/plans/2026-12-17-release.md) are in Chinese. Unchecked items are pending.

## Not in this public release

These stay on the maintainer's machine:

- the full text of the 8th-edition medical statistics textbook, one clinical baseline table, and two methodology compilations
- early internal architecture sketches, method working notes, the teaching handbook, historical design notes, the timeline, and internal evaluations
- finished or abandoned historical specs, and the internal todo list

Older Git history may still contain copies. This version does not rewrite history. The public explanation is this directory and the repository README. The statistical rules are the tool registry in the code and the [product guide](./product-guide.en.md).

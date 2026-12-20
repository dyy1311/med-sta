# NNN - \<Feature name\>

[中文模板](../templates/spec-template.md)

> Status: draft / designing / implementing / done / archived
> Created: YYYY-MM-DD ｜ Finalized: YYYY-MM-DD ｜ Completed: YYYY-MM-DD
> (If archived, record the reason and date here.)

## Background and goals

<Explain why this feature matters and which part of the product workflow it supports.>

## Scope

- In scope: <List the capabilities this feature includes.>
- Out of scope: <List the capabilities intentionally excluded under the YAGNI principle.>

## Behaviors in TDD order

<!-- List externally observable behaviors in implementation order. Check them off one by one during implementation. -->

- [ ] B1: <Describe what a user or caller can observe.>
- [ ] B2: ...
- [ ] B3: ...

## Acceptance criteria

<!-- A deterministic test can verify a [Hard requirement]. A [Quality target] describes semantic quality, such as the quality of model output. -->

- [Hard requirement] ...
- [Quality target] ...

## Contracts and test mapping

<!-- For model output, declare the four sections input/info/instruct/output. Specify the type, meaning, nullability, and constraints for each field. -->

| Behavior | Public interface | Test file / case |
|---|---|---|
| B1 | `...` | `tests/test_...py::test_...` |

## Dependencies and impact

<!-- Identify existing modules this feature depends on, contracts or interfaces it affects, and any blocking dependencies between specs. -->

## Notes

<!-- Design trade-offs and open questions -->

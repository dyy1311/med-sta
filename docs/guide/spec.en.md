# Spec lifecycle

[中文](./spec.md)

MedSta is developed spec-first, with tests: **settle the spec → write tests for the behaviors → the next cycle starts only after those tests pass.**

Start with the [English template](../../spec/templates/spec-template.en.md) or the [Chinese template](../../spec/templates/spec-template.md).

## The directory is the status

```
spec/
├── draft/        # a first idea, the goal, and a rough behavior list
├── designing/    # behaviors, acceptance, contracts, and the test map
├── implementing/ # the spec is settled; each behavior goes red, then green
├── done/         # every behavior test passed; record the completion date
├── archived/     # dropped or replaced, including specs dropped before implementation
└── templates/    # the spec template
```

**Move the file to change its status.** Keep the file name: `NNN-kebab-case-name.md`, where `NNN` is the next three-digit number.

## Transitions

1. **draft → designing**: move it when the goal is clear and worth doing.
2. **designing → implementing**: it is settled only when all of these are true:
   - the behavior list is complete and testable (each item is an observable external behavior);
   - acceptance is explicit, including which items a deterministic test can check and which are about wording quality;
   - the test map is done (each behavior names the public-interface test that covers it);
   - if the model produces the output: the structured contract (fields, types, meaning, nullability, constraints) is declared.
3. **implementing → done**: every behavior is green, and it stays green after refactoring. Put the completion date at the top of the file.
4. **any status → archived**: write the reason and the date at the top of the file.
5. **Do not skip a step.** Do not write the implementation before the spec is in `implementing`. Do not call a feature done while a behavior in `implementing` is still red.

## The TDD loop while implementing

- Take the first behavior: write the test, run it and see the expected red, write the smallest implementation, run it and see green.
- Repeat until the list is empty, then refactor, keeping the suite green after each step.
- Test through the public interface. Mock only the model call and the filesystem boundary.

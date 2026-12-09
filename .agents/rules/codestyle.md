# Code Style Rules

## No Comments

- Code must not contain comments. Names of classes, methods and variables must explain intent.
- If you touch a class that contains comments, remove all comments in that class.
- Preserve docstrings required for public APIs or tooling; otherwise prefer self-explanatory names.

## Single Responsibility

- Each class has exactly one responsibility and one reason to change.
- If a class starts to do several things (e.g. validation + persistence + mapping), split it into separate classes and inject them.
- When modifying an existing class, check that the change does not add a second responsibility. If it does, extract it into a new class.

## Function Parameters

- Prefer small, cohesive function signatures. If several related values form a meaningful concept, consider a dataclass or another existing project type instead of a long parameter list.

## Iteration

- Iterate directly over collections; use `enumerate` when an index is needed.

## Logging

- Use the project's configured logger. With Python's standard `logging` module, use deferred formatting with placeholders and arguments.

## Arguments Are Prepared Before the Call

- Do not create objects or call other methods inline inside an argument list of a method or constructor call.
- First assign the value to a local variable with a meaningful name, then pass the variable.

Bad:

```python
test(TestContext())
save(mapper.map(project), get_current_user())
```

Good:

```python
test_context = TestContext()
test(test_context)

project_entity = mapper.map(project)
current_user = get_current_user()
save(project_entity, current_user)
```

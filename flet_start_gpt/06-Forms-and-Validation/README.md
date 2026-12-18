<details>
<summary>⚙️ Metadata (auto-managed by <code>readmees</code> — edit values, not structure)</summary>

```yaml
is_due: false
id: L06
name: L06
title: Forms and Validation
description: Collect, validate and commit user input with reusable Python validators.
category: Lessons
date_due:
  month: null
  day: null
  year: null
  hour: null
```

</details>

# Lesson 06 — Forms and Validation

<center><img src="./images/progress-06.svg" width="600"></center>

> Estimated time: 90–120 minutes. Prerequisites: Lessons 00–05.

## Learning objectives

Build forms, normalize input, convert types safely, validate individual fields and relationships, display actionable errors, separate draft and committed state, and test validators without a graphical interface.

## Setup

From this lesson directory, activate the course virtual environment or create one:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
flet run examples/01_required.py
```

On Windows PowerShell use `.venv\Scripts\Activate.ps1`. For browser preview use `flet run --web examples/01_required.py`.

## 1. Forms are a pipeline

A form collects information; it does not guarantee correctness. Treat input as a draft until it has passed validation. The interface is not the database.

![Submission pipeline](images/pipeline.svg)

| Operation | Example                                |
| --------- | -------------------------------------- |
| Collect   | Read `name.value`                      |
| Normalize | Strip surrounding whitespace           |
| Convert   | Convert credits from string to integer |
| Validate  | Require credits between 1 and 18       |
| Commit    | Append a typed registration            |
| Render    | Display errors or success              |

## 2. Required fields and actionable feedback

Run `flet run examples/01_required.py`. Submit an empty field, spaces, and a valid name. A whitespace-only string is truthy in Python, so strip before checking.

```python
value = (name.value or "").strip()
name.error_text = None if value else "Name is required."
```

Use labels that remain understandable after typing. Put errors near the affected field and explain how to fix them. Do not rely on color alone. Clear stale errors when revalidating. A status message can summarize the outcome.

## 3. Constraints are not validation

| Feature         | Purpose                            | Limitation                          |
| --------------- | ---------------------------------- | ----------------------------------- |
| `max_length`    | Limit text length in the UI        | Other callers can bypass UI         |
| `keyboard_type` | Suggest a suitable mobile keyboard | Does not guarantee numeric input    |
| Input filter    | Restrict editing characters        | Cannot establish business validity  |
| Dropdown        | Offer known choices                | Server must still verify membership |

For example, a numeric keyboard cannot ensure that a credit count is between 1 and 18. A digit-only filter would also be inappropriate for negative temperatures. Flet supports `InputFilter`; use it only when the allowed character set is appropriate and test paste behavior. The examples deliberately allow invalid text so students can exercise validation.

## 4. Type conversion

Run `flet run examples/02_conversion.py`.

```python
try:
    credits = int((field.value or "").strip())
    if not 1 <= credits <= 18:
        raise ValueError
except ValueError:
    field.error_text = "Enter a whole number from 1 to 18."
else:
    field.error_text = None
```

`int("3.5")` raises `ValueError`; do not silently truncate with `int(float(...))`. For decimal measurements, use `float()` and check `math.isfinite()` before applying range rules: NaN and infinity are accepted by `float()` but usually invalid sensor values. For money, prefer integer cents or `Decimal`.

Try `0`, `1`, `18`, `19`, `3.5`, `abc`, and an empty field. Python's `int()` also accepts signs, surrounding whitespace, Unicode decimal digits and some underscore-separated numbers. If the specification requires ASCII digits only, check `re.fullmatch(r"[0-9]+", text)` first.

## 5. Pattern validation and event timing

Run `flet run examples/03_live_validation.py`.

```python
import re
pattern = r"[^\s@]+@[^\s@]+\.[^\s@]+"
valid = bool(re.fullmatch(pattern, email.strip()))
```

This is a deliberately modest email format check, not a complete email standard implementation and not proof of ownership or deliverability. Real systems may verify ownership with a confirmation link.

| Event       | Appropriate use                              |
| ----------- | -------------------------------------------- |
| `on_change` | Lightweight feedback while editing           |
| `on_submit` | Validate or commit when the keyboard submits |
| `on_click`  | Explicit submit action                       |

Avoid displaying an aggressive error after the first keystroke. In this example, live feedback is advisory; submission produces actionable errors. Expensive network validation should not run on every keystroke without a suitable strategy.

## 6. Cross-field validation

Run `flet run examples/04_cross_field.py`.

![Cross-field example](images/cross-field.svg)

Both hours can be valid independently while the pair is invalid. This demo assumes a same-day interval, not overnight scheduling. Validate individual fields before comparing them. Otherwise, a failed conversion may cause a second exception or a misleading error.

## 7. Draft and committed state

![Draft and committed state](images/draft-commit.svg)

The controls hold an editable draft. A frozen dataclass represents an accepted registration. Clearing a draft does not delete committed records. Failed submission must not append a partial record or clear the user's input.

```python
@dataclass(frozen=True)
class Registration:
    name: str
    email: str
    credits: int
    major: str
```

A frozen dataclass prevents ordinary field reassignment; it does not automatically validate values. The validator is responsible for constructing records only after checking the rules.

## 8. Reusable validation functions

Read `examples/validation.py`. The function returns a pair: a typed record (or `None`) and a dictionary mapping field names to errors. It has no Flet dependency and does not modify the saved list.

```python
record, errors = validate(name, email, credits, major, confirmed)
if record is not None:
    records.append(record)
```

Collect all independent errors rather than forcing the user to submit repeatedly to discover them one at a time. Skip dependent checks when their prerequisite fields are invalid.

## 9. Complete application: Student registration

```bash
flet run examples/05_registration.py
```

![Registration mockup](images/registration.svg)

The illustration is a mockup, not a runtime screenshot. The application uses fictional rules, not university policy.

| Field            | Rule                                     |
| ---------------- | ---------------------------------------- |
| Name             | Trimmed, 1–80 characters                 |
| Email            | Plausible format, at most 254 characters |
| Credits          | Integer, 1–18 inclusive                  |
| Major            | CS, DS or OTHER                          |
| Cross-field rule | DS requires at least 3 credits           |
| Confirmation     | Must be checked                          |

The form keeps a per-session list of records. Successful submission clears the draft and updates the saved count; unsuccessful submission preserves both the draft and previously saved records. No database, authentication or real enrollment is involved. Use fictional student information only.

```mermaid
flowchart TD
    A[Submit] --> B[Collect draft]
    B --> C[Validate]
    C --> D{Errors?}
    D -->|Yes| E[Show errors and retain draft]
    D -->|No| F[Append typed record]
    F --> G[Clear draft and render summary]
```

### Manual acceptance scenarios

| Input/action                     | Expected result           |
| -------------------------------- | ------------------------- |
| Submit empty form                | Field errors; zero saved  |
| Valid CS, 1 credit, confirmed    | One saved record          |
| Valid DS, 2 credits              | Error; count remains one  |
| Correct DS to 3 credits          | Two saved records         |
| Clear draft                      | Count remains two         |
| Enter 3.5 credits                | Error; no record appended |
| Open independent browser session | Independent saved list    |

## 10. Test the model without Flet

```bash
python -m unittest discover -s tests -v
```

The seven tests cover normalization, required fields, email patterns, numeric conversion, boundaries, cross-field rules and unknown choices. They do not test widget rendering or callback wiring. Write an additional test for a name longer than 80 characters and another for a missing confirmation.

## 11. Security and trust boundaries

![Client/server trust boundary](images/trust-boundary.svg)

Client validation improves usability; it is not a security boundary. A future FastAPI endpoint must independently validate request data, authenticate and authorize callers where needed, and enforce business rules. Database constraints provide another layer. Use parameterized database queries rather than concatenating user input. Validation is not a substitute for output escaping or authorization. Avoid logging passwords, tokens or unnecessary personal data. A masked password field is not encryption.

## 12. Mini-lab: IoT device registration

Start with `exercises/starter.py`. Build a form that registers simulated devices into a per-session list. Use a separate validator and a frozen `Device` record. No real hardware or network service is required.

| Field            | Rule                                                 |
| ---------------- | ---------------------------------------------------- |
| Device name      | Trimmed, 1–40 characters                             |
| Device ID        | Exactly `NODE-` followed by four ASCII digits        |
| Sample interval  | Integer from 1 to 3600 seconds                       |
| Protocol         | HTTP or MQTT                                         |
| Cross-field rule | HTTP interval must be at least 5 seconds (demo rule) |
| Confirmation     | Required                                             |
| Uniqueness       | Device ID must not already exist in saved list       |

Implement inline errors, a submit action, a clear-draft action and a derived saved count. The uniqueness check may live in the commit function because it depends on existing records. Never append on failure. Write at least six unit tests for the pure validator and manually test duplicate IDs.

### Acceptance tests

| Scenario                                                 | Expected result                  |
| -------------------------------------------------------- | -------------------------------- |
| NODE-0001, MQTT, interval 1, valid name and confirmation | Saved                            |
| NODE-0001 again                                          | Duplicate error; unchanged count |
| NODE-12                                                  | Format error                     |
| NODE-0002, HTTP, interval 2                              | Cross-field error                |
| Correct interval to 5                                    | Saved                            |
| Interval 0 or 3601                                       | Range error                      |
| Clear draft                                              | Saved devices unchanged          |

### Deliverables

Submit source files, unit tests, a screenshot of a successful registration and a screenshot showing at least two simultaneous validation errors. Include a short explanation of where draft and committed state live. Test at a narrow phone viewport and verify that error messages remain readable.

### Stretch exercises

Add a device removal action, a filtered list of saved devices, or a confirmation dialog. Do not add persistence yet. For a more advanced validator, return a structured error object with an error code and message.

## 13. Troubleshooting

| Symptom                  | Check                                          |
| ------------------------ | ---------------------------------------------- |
| Empty input accepted     | Strip whitespace before checking               |
| Conversion crashes       | Catch `ValueError` around conversion           |
| Old error persists       | Reset `error_text` on revalidation             |
| Invalid record saved     | Commit only after all checks pass              |
| Checkbox error invisible | Use a nearby text control                      |
| Import fails             | Run the example file from the lesson directory |
| Widget API differs       | Check installed Flet version and documentation |

## 14. Review questions

1. Why is a nonempty string not necessarily a valid name?
2. What is the difference between normalization and validation?
3. Why does a numeric keyboard not guarantee numeric input?
4. When should a cross-field check be skipped?
5. What does a regular expression email check establish, and what does it not establish?
6. Why return all independent errors at once?
7. Why should invalid submissions preserve the draft?
8. Does a frozen dataclass automatically validate its fields?
9. Why is a validator independent of Flet easier to test?
10. Why must a server validate data again?

## References

- [Flet documentation](https://flet.dev/docs/)
- [Python regular expressions](https://docs.python.org/3/library/re.html)
- [Python dataclasses](https://docs.python.org/3/library/dataclasses.html)
- [Python unittest](https://docs.python.org/3/library/unittest.html)

Next: Lesson 07 — Styling and Themes.

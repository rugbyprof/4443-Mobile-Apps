<details>
<summary>⚙️ Metadata (auto-managed by <code>readmees</code> — edit values, not structure)</summary>

```yaml
is_due: true
id: T06-Forms-and-Validation
name: T06-Forms-and-Validation
title: Forms and Validation
description: Controlled inputs, the validation pipeline, when to show errors, choices
  and dates, cross-field rules, the submit flow, a reusable form model; build a registration
  form.
category: Assignments
date_due:
  month: 2
  day: 17
  year: 2027
  hour: 2359
```

</details>

# Module 06: Forms and Validation

<center><img src="./images/progress-06.svg" width="600"></center>

**Practical application:** Registration form

> **Time:** 3–4 hours
> **You need:** Module 05 (components, `use_state`, derived state, `@ft.observable` models, context). The promo-code box in Module 05's shopping cart was a one-field form; this module does forms properly.

---

## Learning objectives

By the end of this module you can:

1. Build **controlled** inputs whose value lives in state.
2. Pick the right **keyboard, filter and length limit** for each field.
3. Push user input through the **validation pipeline**: raw → clean → convert → check.
4. Write **validators** as small, reusable, testable functions with messages that say how to fix the problem.
5. Choose **when** to show errors, and implement "reward early, punish late".
6. Validate **choices** (dropdown, radio, checkboxes, dates), **conditional** fields and **cross-field** rules.
7. Handle the **submit flow**: Enter moves on, focus the first problem, busy state, errors from the server.
8. Factor a form into a reusable **model** and **field components**.

---

## 1. Background

### 1.1 A form is a pipeline

Everything a user types arrives as a **string**, and it's often messy: spaces at the ends, odd capital letters, "1,200" when you need `1200`. Before you can use it, each value goes through four steps:

```text
  RAW              CLEAN              CONVERT            CHECK
" 1,200 "  ──▶  "1200"  ──────▶  1200 (int)  ──────▶  in range 1–999?
                strip, lower,     int(), float(),       "" if fine, else a message
                remove commas     a date…               that says how to fix it
                                  (can fail too!)
```

[Example 02](#example-02-the-validation-pipeline) shows all four steps live for four fields.

### 1.2 Controlled inputs

In Module 02 you read `field.value` when a button was pressed. From now on, inputs are **controlled**:

```python
email, set_email = ft.use_state("")

ft.TextField(
    value=email,                                    # the field SHOWS the state
    on_change=lambda e: set_email(e.control.value), # every keystroke UPDATES it
)
```

The state is the truth and the field displays it. That means the app always has the current text (for live checks and summaries), and the app can **change** the text too (clear the form, fill in a sample, reset after submitting).

### 1.3 Validators: one shape, many rules

Every validator in [`examples/validators.py`](examples/validators.py) has the same shape:

```python
def email(value: str) -> str:      # value in...
    ...
    return ""                      # ..."" means fine
    return "An email address needs an @"   # ...or a message: how to FIX it
```

One shape means they combine easily. `first_error()` returns the first problem:

```python
first_error(required(v, "Email"), email(v))
```

Validators are **plain functions with no Flet**, so you can test them in a second (`python examples/validators.py`) and reuse them in every form, including your exercise.

Good messages say what to do, in the user's words:

| Instead of       | Write                                          |
| ---------------- | ---------------------------------------------- |
| Invalid input    | Use 3 to 16 characters                         |
| Error: format    | Check the email address, e.g. name@example.com |
| Password invalid | Password needs: a digit                        |
| Field required   | Your date of birth is required                 |

### 1.4 When to show an error

The **same** check can feel helpful or rude depending on **when** you show it ([Example 03](#example-03-when-to-show-errors)):

| Strategy                      | Feels like                                                                                                       |
| ----------------------------- | ---------------------------------------------------------------------------------------------------------------- |
| As you type                   | Nagging: "ada" is "wrong" only because you haven't finished                                                      |
| When you leave the field      | Polite, but the error stays while you fix it                                                                     |
| When you submit               | Quiet, but you find everything at the end                                                                        |
| **Reward early, punish late** | Wait until the user leaves the field (or submits) to complain; after that, clear the error the moment it's fixed |

The last one is easy with derived state. The error is **always calculated** from the current value. Two flags decide whether to **show** it:

```python
error = check(value)                                # always up to date
shown = error if (touched or submitted) else None   # touched: left the field once
```

### 1.5 Constraints are not validation

`max_length=10`, `input_filter=NumbersOnlyInputFilter()` and `keyboard_type=PHONE` stop people typing the **wrong** thing. They don't make sure they typed the **right** thing: the field can still be empty, too short, or out of range. Use constraints to help, and validate anyway.

### 1.6 Two kinds of check: the app's and the server's

Checks in the app are for the **user**: fast feedback, no wasted trips. They protect nothing. Someone can send your server anything, without using your app at all. A real server checks **everything again**, and can also check things the app can't know: is this username already taken? [Example 06](#example-06-the-submit-flow) shows the server saying no and the app putting that message on the right field. (Module 12 connects to a real server.)

### 1.7 New tools in this module

| Tool                                                                          | What it's for                                                               |
| ----------------------------------------------------------------------------- | --------------------------------------------------------------------------- |
| `keyboard_type=ft.KeyboardType.EMAIL` (`PHONE`, `NUMBER`, …)                  | Which keyboard a phone shows                                                |
| `input_filter=ft.NumbersOnlyInputFilter()` / `ft.InputFilter(regex_string=…)` | Refuse characters as they're typed. The regex must match the **whole** text |
| `max_length`, `multiline`, `min_lines`, `max_lines`                           | Limits (with a counter) and multi-line boxes                                |
| `password=True`, `can_reveal_password=True`                                   | Hidden text with an eye button                                              |
| `error=` (TextField), `error_text=` (Dropdown)                                | The red message under a field. `None` hides it                              |
| `ft.use_dialog(ft.DatePicker(...) if picking else None)`                      | Show a date picker (a dialog) while some state is true                      |
| `ref=ft.Ref()` + `await ref.current.focus()`                                  | Move the cursor to a field from code                                        |
| `text_input_action=ft.TextInputAction.NEXT`                                   | A "Next" key on the phone keyboard; pair it with `on_submit`                |

---

## 2. The examples

Run each from this module's folder with the venv active, e.g. `flet run examples/01_text_inputs.py`. The examples import `validators.py` from the same folder.

| #   | File                                                                       | Topic                                                                         |
| --- | -------------------------------------------------------------------------- | ----------------------------------------------------------------------------- |
| —   | [`examples/validators.py`](examples/validators.py)                         | Shared validation functions + a self-test (`python examples/validators.py`)   |
| 01  | [`examples/01_text_inputs.py`](examples/01_text_inputs.py)                 | Controlled inputs; keyboards, filters, limits, passwords, multi-line          |
| 02  | [`examples/02_validation_pipeline.py`](examples/02_validation_pipeline.py) | raw → clean → convert → check, live for four fields                           |
| 03  | [`examples/03_when_to_show_errors.py`](examples/03_when_to_show_errors.py) | Four timing strategies for the same check, side by side                       |
| 04  | [`examples/04_choices.py`](examples/04_choices.py)                         | Dropdown, radio, checkboxes, slider, switch, date picker; a conditional field |
| 05  | [`examples/05_cross_field.py`](examples/05_cross_field.py)                 | Confirm password, "new ≠ current", a live rule checklist                      |
| 06  | [`examples/06_submit_flow.py`](examples/06_submit_flow.py)                 | Enter moves on, focus the first problem, busy state, server errors            |
| 07  | [`examples/07_form_model.py`](examples/07_form_model.py)                   | A reusable `Form` model and field components; `--demo` without a screen       |
| 08  | [`examples/08_registration_form.py`](examples/08_registration_form.py)     | **Registration form**: all of it, plus an async username check                |

---

### Example 01: Text inputs

Six fields, each showing one or two settings (read the docstring's list), and a panel showing **what the app has**: the state, updated on every keystroke.

- Type letters into **Phone**: they don't appear (`NumbersOnlyInputFilter`). The counter shows `4/10`.
- Type `12.3.45x` into **Price**: you get `12.34`. The regex `^\d*\.?\d{0,2}$` must match the whole text, so a second dot or a third decimal is refused.
- Type `ada lovelace` into **Full name**: it becomes `Ada Lovelace` (`capitalization=WORDS`).
- **Fill sample** and **Clear all** only work because the fields are controlled: they set the state, and the fields follow.

Run it on a phone to see the email, phone and number keyboards.

---

### Example 02: The validation pipeline

Each field shows its four steps underneath. Try `" ADA@Example.com "` (cleaned to lower case, then OK), `12.5` in Quantity (convert fails: not a whole number), `$1,250.5` in Price (cleaned, converted to `1250.5`), `2cool` in Username.

Two things to notice in the code:

- **Convert can fail.** `to_int()` returns `(value, error)`, and the range check only runs if conversion worked.
- **Errors show before you've typed anything.** That's on purpose: this example is about *what* to check. Example 03 fixes *when*.

---

### Example 03: When to show errors

Four cards run the same email check with different timing. In each card: type `ada`, move to the next card, come back, finish the address. Card 4 ("reward early, punish late") is the only one that never complains too early and never leaves an old error on screen. Every later example uses it.

---

### Example 04: Choices

A club sign-up with every kind of choice control. Press **Submit** straight away to see all the errors, then fix them one at a time and watch each disappear.

- **Dropdown** has `error_text=`. **RadioGroup** has no error property, so the message is a `Text` underneath.
- **Checkbox's** `error=` is a **bool** that only turns the box red. Passing it a message string breaks the control (it draws as a grey box), so the message goes in a `Text` underneath.
- **Interests** are a list in state. The rule is about the *count*: 1 to 3.
- **Slider** and **Switch** can't be invalid, so they need no checks.
- **Conditional field:** choose *Phone call* and a phone box appears. It's only required while it's visible.
- **Date picker:** `ft.use_dialog(ft.DatePicker(...) if picking_date else None)` shows the picker while `picking_date` is true. The picker returns a `datetime` in **UTC**; `.astimezone().date()` converts it to local time first. Without that, anyone east of London would get the day before.

---

### Example 05: Rules across fields

Fill in all three password fields correctly. Then go back and change **New password**: **Confirm** turns red, though you never touched it. That happens with no extra code, because all errors are calculated from all the values on every run. If each field stored its own error in its own `on_change`, the confirm error would go stale.

The checklist under the new password shows the rules *before* they're broken, with a strength bar. Help up front beats an error afterwards.

---

### Example 06: The submit flow

A short "create account" form with the full journey:

1. **Enter moves on:** each field's `on_submit` focuses the next; the last one submits. `text_input_action=NEXT` labels the phone's Enter key "Next".
2. **Submit** sets `submitted = True`: every error shows.
3. If there are errors, **focus the first one**. `ft.Ref()` gives you the real control; `await ref.current.focus()` moves the cursor there. `use_ref` keeps the same `Ref` objects across re-runs.
4. **Busy:** the button is disabled and a progress bar runs while the pretend server thinks for 1.5 s. The fields are `read_only`, not disabled. A disabled field can't take focus, and step 5 needs to focus one the moment the server answers.
5. **The server says no:** try the username `ada`. The message appears on the username field, and it clears as soon as you change that field.
6. **Done.**

On the web, `focus()` selects the field's text, so typing replaces it. That's handy for retyping a rejected username.

---

### Example 07: A reusable form model

Examples 05 and 06 repeated the same bookkeeping for every field. This one writes it once:

```python
@ft.observable
@dataclass
class Form:                         # values, touched, submitted, errors, error_for(),
    ...                             # set(), touch(), submit(), reset()

class ContactForm(Form):            # a real form writes only its rules
    def check(self):
        return {"email": first_error(required(...), email(...)), ...}
```

`FormTextField`, `FormDropdown` and `FormCheckbox` read the form from a context and wire up `value`, `error`, `on_change` and `on_blur` themselves. The layout becomes one line per field. Run `python examples/07_form_model.py --demo` to see the model work with no screen.

---

### Example 08: Registration form (practical application)

A campus-app sign-up in three sections (Account, About you, Finally), built from Example 07's pattern with `RegistrationForm(Form)` adding what this form needs.

| Feature               | How                                                                                                |
| --------------------- | -------------------------------------------------------------------------------------------------- |
| Rules                 | `validators.py` functions in `check()`                                                             |
| Error timing          | reward early, punish late (`error_for`)                                                            |
| Username availability | on leaving the field, `check_username()` asks the pretend server (spinner, then a tick or "taken") |
| Conditional field     | Student ID only for students, and only required then                                               |
| Cross-field           | confirm password                                                                                   |
| Date of birth         | read-only TextField that opens a `DatePicker`; at least 13 years old                               |
| Progress              | "5 of 8 required fields done": derived from the errors                                             |
| Submit                | Enter moves on; focus the first problem; busy; the server checks the username again                |

**Async results stored by key.** `check_username()` saves each answer in `availability[username]`. If the user changes the name while a check is running, the old answer is filed under the old name and can never be shown for the new one. Storing results by what they're *about* is a simple fix for a whole class of race conditions.

Try:

1. Add a **phone number** (optional, but if given, exactly 10 digits). One rule in `check()`, one line in the layout.
2. Make **Faculty** and **Staff** enter a department from a dropdown instead of a student ID.
3. Use `ft.TextField(autofill_hints=...)` (see `ft.AutofillHint`) on the email and password fields, and try it on a phone with a password manager.

---

## 3. Common mistakes

| Symptom                                                                                                | Cause                                                                                                                                                         | Fix                                                                          |
| ------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------- |
| Field shows errors before the user has typed                                                           | Showing `error` without checking `touched`/`submitted`                                                                                                        | `error if (touched or submitted) else None`                                  |
| An old error stays on screen after the fix                                                             | Error stored at blur/submit time, not derived                                                                                                                 | Calculate errors from current values on every run                            |
| Confirm-password error doesn't update when the password changes                                        | Per-field errors updated only in that field's handler                                                                                                         | Derive *all* errors from *all* values                                        |
| `ValueError` crash on `int(text)`                                                                      | Converting without handling bad input                                                                                                                         | `to_int()` style: return `(value, error)`                                    |
| Checkbox draws as a grey box                                                                           | `error="some message"` on a Checkbox                                                                                                                          | `error=True` (a bool) + a `Text` for the message                             |
| Checkbox is oddly large                                                                                | `width=` on the Checkbox scales it                                                                                                                            | Put the width on a `Container` around it                                     |
| Date is one day off for some users                                                                     | Taking `.date()` of the picker's UTC value                                                                                                                    | `e.control.value.astimezone().date()`                                        |
| `focus()` does nothing                                                                                 | Field disabled (or not yet re-enabled on screen)                                                                                                              | `read_only` while busy instead of `disabled`                                 |
| Form submitted twice                                                                                   | Button still enabled while waiting                                                                                                                            | `disabled=busy` on the button                                                |
| A row component crashes with `StopIteration` after a remove, and **then the whole app stops updating** | The row looked itself up by id (`next(m for m in items if m["id"] == id)`); it can re-run once after its item is gone, and the error kills Flet's update loop | Pass the item itself as a prop, or return an empty control when it's missing |
| "Field required" with no clue which                                                                    | Generic messages                                                                                                                                              | Name the field and say how to fix it                                         |
| Trusting the app's checks                                                                              | They're only for the user                                                                                                                                     | The server checks everything again                                           |

---

## 4. Exercise: Hackathon team sign-up

**Goal:** a sign-up form whose fields **change**: a team has 2 to 4 members, each with a name and a school email, and you can add and remove member rows.

```text
  Team name   [ Null Pointers        ]
  Track       [ Web               ▾ ]
  ┌ Member 1 ───────────────── ✕ ┐
  │ Name   [ Ada              ]   │
  │ Email  [ ada@uni.edu      ]   │
  └───────────────────────────────┘
  ┌ Member 2 … ┐   [ + Add member (2/4) ]
  Captain   ◉ Ada   ○ Grace
  ☑ We accept the code of conduct        [ Sign up ]
```

Start from [`exercise/team_signup.py`](exercise/team_signup.py). It **runs as it is**: red TODO labels, and with no rules written yet, Sign up "succeeds" with an empty team. Part A fixes that. It imports the module's [`validators.py`](examples/validators.py), so don't move the files.

### Part A: The rules, without a screen

| TODO | What                                                                                                                      |
| ---- | ------------------------------------------------------------------------------------------------------------------------- |
| A1   | `team_name_error(name)`: required, 3–24 characters, letters/digits/spaces only                                            |
| A2   | `member_errors(member, members)`: name and email required, valid email, ends in `.edu`, **no two members share an email** |
| A3   | `TeamForm.check()`: every error in one flat dict, with keys like `member-3-email`                                         |
| A4   | `add_member()` / `remove_member()`: 2 to 4 members, ids never reused, removing the captain clears the captain             |

```bash
python exercise/team_signup.py --test
```

All 10 checks must **PASS** before Part B.

### Part B: The form

```bash
flet run exercise/team_signup.py
```

| TODO | What                                                                       | Skills                                                     |
| ---- | -------------------------------------------------------------------------- | ---------------------------------------------------------- |
| B1   | `TeamNameField()`                                                          | controlled input, `error_for`, `on_blur` (Examples 01, 03) |
| B2   | `TrackPicker()`                                                            | Dropdown with `error_text` (Example 04)                    |
| B3   | `MemberRow(member, number)`: heading, remove button, name and email fields | a component per item; error keys from the member's id      |
| B4   | `MemberList()`: a row per member, `key=` the member's id, Add button       | keys (Module 05, Example 05)                               |
| B5   | `CaptainPicker()`: one Radio per current member, labelled with their name  | options **derived** from other state                       |

`AgreeBox`, `Confirmation`, `TeamScreen` and `App` are provided. Read them first.

### What to submit

1. `team_signup.py`
2. The output of `python exercise/team_signup.py --test` (10/10)
3. Two screenshots: three members with a duplicate-email error showing on both rows, and the confirmation screen
4. Short answers:
   - **a.** Error and touched keys use the member's **id** (`member-3-email`), not their position. Suppose they used positions: describe what goes wrong when you remove member 1 while errors are showing.
   - **b.** Fix a duplicate email in member 2, and member 1's error disappears too, though nothing in member 2's `on_change` mentions member 1. Why?
   - **c.** Your form only lets valid teams through. Why must the hackathon's server still check every field again?

### Grading checklist

- [ ] `--test` passes 10/10
- [ ] Errors appear after leaving a field (or after Sign up), and clear the moment they're fixed
- [ ] Add/remove members works; Add is disabled at 4, remove at 2; numbering stays 1, 2, 3…
- [ ] Removing a member keeps every other member's typed values and errors on the right row
- [ ] Captain choices follow the members' names as they're typed; removing the captain asks for a new one
- [ ] Duplicate and non-`.edu` emails are caught
- [ ] Sign up with problems shows them all; with none, shows the confirmation
- [ ] Written answers

**Stretch (optional):**
- **Focus the first problem** on Sign up (Example 06). Member fields come and go, so keep a dict of `ft.Ref`s by error key.
- **T-shirt size** per member: a Dropdown in each row, required.
- **Team name availability:** check it on leaving the field, as Example 08 checks usernames.

---

## 5. Review questions

1. What's a controlled input? Name two things it makes possible.
2. Name the four steps of the validation pipeline and give an example of each.
3. Why should validators return a message instead of `True`/`False`?
4. Describe "reward early, punish late" and the two flags that implement it.
5. `max_length=10` is set on a phone field. Do you still need to validate it? Why?
6. Why does the confirm-password error update when you change the *other* field?
7. Why should a form focus the first invalid field on submit?
8. Why are fields made `read_only` rather than `disabled` while the form is busy in Example 06?
9. A slow username check returns after the user has typed a different name. How does Example 08 avoid showing the wrong answer?
10. If the app already checks everything, why must the server check again?

---

## 6. Key terms

| Term                          | Meaning                                                                                      |
| ----------------------------- | -------------------------------------------------------------------------------------------- |
| **Controlled input**          | A field whose value comes from state and updates it on every change                          |
| **Validation**                | Checking that input follows the rules                                                        |
| **Validator**                 | A function that returns `""` for valid input or a message saying how to fix it               |
| **Normalise / clean**         | Tidy input before checking: strip spaces, fix case, remove commas                            |
| **Conversion**                | Turning text into another type (`int`, `float`, a date); it can fail                         |
| **Touched**                   | The user has left the field at least once                                                    |
| **Reward early, punish late** | Show errors after leaving or submitting; clear them as soon as they're fixed                 |
| **Constraint**                | A limit on what can be typed (`max_length`, `input_filter`); not a substitute for validation |
| **Cross-field rule**          | A rule involving two or more fields (confirm password)                                       |
| **Conditional field**         | A field that only appears, and is only required, in some cases                               |
| **Focus**                     | Which field receives typing; `focus()` moves it                                              |
| **Server-side validation**    | The server checking input again, because the app can't be trusted                            |
| **Race condition**            | A bug where the result depends on which of two things finishes first                         |

---

## 7. Completion checklist

- [ ] Ran `python examples/validators.py` (21/21)
- [ ] Ran Example 01 on a phone and saw the different keyboards
- [ ] Tried all four cards in Example 03 and can say why card 4 is best
- [ ] Saw Example 05's confirm field turn red without touching it
- [ ] Got a "taken" username in Examples 06 and 08
- [ ] Did at least one **Try** in Example 08
- [ ] Exercise submitted

**Next:** [Module 07: Styling and themes](../T07-Styling-and-Themes/). Your forms work; Module 07 makes them look like *your* app, with colour schemes, typography, and a light/dark mode switch.

## References

- [Flet documentation](https://flet.dev/docs/)
- [Python `re`: regular expressions](https://docs.python.org/3/library/re.html)
- [Nielsen Norman Group: 10 design guidelines for reporting errors in forms](https://www.nngroup.com/articles/errors-forms-design-guidelines/)
- [Smashing Magazine: A complete guide to live validation UX](https://www.smashingmagazine.com/2022/09/inline-validation-web-forms-ux/)
- [OWASP: Input validation cheat sheet](https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html)

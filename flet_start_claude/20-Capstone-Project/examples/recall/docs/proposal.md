# Proposal: Recall

*Week 1. One page. Approved before any code is written.*

## The problem

Students cram before an exam and forget most of it a week later. Reading notes again feels like studying but isn't: what makes something stick is **trying to remember it**, again, just before you would forget. Paper flashcards do the first part. Nobody keeps track of *when* each card should come back.

## Who it's for

A student with a phone, studying a subject with many small facts: a CS course (Big-O, SQL, networking), a language, anatomy. They study in short gaps (on the bus, between classes), often with no internet.

## What it does (the core)

1. Keeps **decks** of question-and-answer **cards** that the user writes.
2. Shows today's cards one at a time: the question, then the answer, then **"how well did you know it?"** (Again, Hard, Good, Easy).
3. Decides when each card comes back (**spaced repetition**): sooner if it was hard, later each time it was easy.
4. Works with no internet. Everything is stored on the phone.

## Beyond the core

- **A deck library** (networking): download ready-made decks from a server, so a new user can start in one tap.
- **Statistics** (charts): streak, how much was remembered, what's due this week.
- **Settings**: new cards per day, light or dark, the library's address.
- **Haptics** (device): a small buzz after each answer on a phone.

## Screens (sketch)

```text
 Decks            Deck               Study               Library
┌───────────┐   ┌───────────┐     ┌───────────┐       ┌───────────┐
│ Today: 16 │   │ [Study 8] │     │ ▓▓▓░░░░░░ │       │ Big-O  Add│
│ ▸ Python 8│──▶│ 🔍 search │────▶│ Question? │       │ SQL  Added│
│ ▸ Flet   8│   │ Q1   new  │     │ ───────── │       │ Git    Add│
│        (+)│   │ Q2   due  │     │  Answer   │       │           │
└───────────┘   └───────────┘     │[Ag][H][G][E]      └───────────┘
   Stats, Settings, About from     └───────────┘
   the app bar
```

## Data

- **Deck**: name (unique), description, where it came from
- **Card**: deck, question, answer, when it's due, interval, ease, how often answered and forgotten
- **Review**: card, rating, time, the interval it gave (for statistics and the daily limit)
- **Settings**: new cards per day, theme, library address

## Risks, and what I'll do

| Risk | Plan |
| --- | --- |
| The scheduling rule is easy to get subtly wrong | Pure functions, tested with a table of cases (Module 18) before any screen uses them |
| The library server is down, or the phone is offline | The library is optional; the rest of the app never needs the network. A clear error screen with Try again |
| A phone can't reach `localhost` | Library address in Settings (10.0.2.2 for the emulator) |
| Running out of time | The core (1-4) first; the library and statistics are the first to cut |

## Definition of done

Installs on an Android phone (or the emulator) as a standalone app, 1.x.0 with a build number; every requirement in the capstone checklist; 25+ automated tests passing; a 5-minute demo.

# Vision: hopper

> *hopper (noun): the funnel on a machine that feeds stock in at a steady rate.*

## In one sentence

hopper builds the slices you have approved while you are away, one after the other, and leaves you pull requests that are checked, reviewed and within
your spending limit.

## The problem

An agent can build a well-planned slice alone. But somebody still has to start it, watch it, push its work, ask for a review and start the next one. If
you let an agent do all that itself, it has your logins, can spend without limit, and marks its own work.

## What hopper does about it

- It takes only work that you approved: slices that are `ready` on your main branch, with acceptance tests.
- It gives each worker its own copy of the project, with no login and no way out.
- It holds a cap for each try and a limit for each day.
- It publishes the work, and leaves judging it to servo, by the rules on your main branch.
- When something fails twice, a stronger model may try twice more, if you name one. After that it stops trying, says why, and goes on with what doesn't depend on it.
- When a slice goes against one of your decisions, you get the proposed decision instead of code.

## Who it is for

One developer with a project on GitHub that has tests, who plans in small slices and wants them built without sitting beside it.

It is not for exploring what to build, for work without tests, or for people who want to steer an agent while it works.

## Principles

1. **A worker gets no trust.** What it must not do is made impossible from outside, not asked for in its prompt.
2. **The rules come from main.** Nothing on a worker's branch changes its limits, its checks or who merges.
3. **Git and GitHub hold the state.** A claim is a branch and a result is a pull request. The one thing hopper keeps itself is a log.
4. **Unknown is not a pass, and not free.** A run that reports no cost counts as its whole cap. A check that never ended is not green.
5. **The owner decides** on merging, on decisions and on spending.
6. **Small.** At most 1850 lines of Python, without empty ones.

## What hopper will not become

- A judge of the work. That is servo.
- An agent framework, or a tool that steers a worker while it runs. That is Claude Code, or Copilot.
- A service, a queue or a scheduler. Your computer's or your agent's scheduler can start it.
- A dashboard. That is gauge.

## How we know it works

One `hopper run --all` on a demo project, with nobody present, merges every sound slice through both checks, stops at the slice that goes against a
decision, stays within its limits, and is right by tests that no worker saw.

That has happened once, with one demo project of six small slices. [status.md](https://github.com/ramboz/jig/blob/v3-lean/docs/lean/status.md) has the numbers. It is not shown that hopper makes real work better.

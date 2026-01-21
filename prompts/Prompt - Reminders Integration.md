---
version: 1.0.0
updated: 2026-01-13 15:48
type: prompt
project: shared
tags: []
---
# Reminders Integration

## Purpose

Standardized conventions for working with Apple Reminders across all projects. Load this prompt when reminders work begins.

---

## Three-Tier System (Home & Work Only)

Home and Work contexts use a three-tier structure to prevent notification fatigue:

### Tier 1: Immediate
- Things with actual deadlines this week
- Time-sensitive admin (calls during business hours, appointments to schedule)
- **Keep this list short and trustworthy** — when notifications fire, these truly matter RIGHT NOW

### Tier 2: Scheduled
- Recurring maintenance (monthly refills, quarterly filters, annual appointments)
- Future one-time tasks with specific dates that aren't this week
- Things that need to happen but not immediately

### Tier 3: Backlog
- Parking lot for "eventually" items
- Tasks where you don't have enough info yet to act (research steps)
- No due dates — use `#backlog` tag in notes
- Low priority by default

### Weekly Review (Per Context)
Each three-tier context has its own weekly review reminder:
- **Work:** Friday afternoon (work headspace)
- **Home:** Friday evening (home headspace)

These are separate because the mental context is different. Each reviews only its own three tiers.

The weekly review process:
1. Scan Immediate: delete done stuff, reschedule what shifted
2. Check Scheduled: anything coming due that needs to move to Immediate?
3. Promote from Backlog if something became urgent

**Why this works for ADHD:** When everything lives in one undifferentiated pile, the brain learns to ignore ALL notifications as noise. Separating by urgency tier means Immediate stays short enough to trust.

---

## Conventions (All Projects)

### Tagging
Tags go in Notes field (API doesn't support native tags properly):
```
[reminder notes here]

Tags: #tag1, #tag2
```

**Taxonomy:**
- `#backlog` — future ideas, no due date, low priority
- `#ongoing` — needs work over time (recurring maintenance)
- `#urgent` — needs attention beyond normal priority
- `#blocked` — waiting on someone/something else
- `#project-[name]`, `#topic-[name]` — as appropriate
- No tags is fine if none fit

### Priority
- **High** — time-sensitive or blocking other work
- **Medium** — default for active tasks
- **Low** — backlog items, "someday" ideas
- **None** — rarely used; most items should have some priority signal

### Default Behaviors
- "Check my todos" without timeframe → due this week
- "Check my backlog" or "show #backlog" → no-due-date items with #backlog tag
- Before creating reminders, describe and confirm
- Display as bullet list: title, due date (if any), priority, notes if useful

### Two-Step Pattern for Vague Tasks
When User doesn't have enough info to act (e.g., "get accountant"):
1. First reminder: "Research accountants" (Backlog, low priority)
2. After research: specific action reminder with concrete next step

### API Limitations
- **Can't remove recurrence via update** — delete and recreate instead
- **Can't clear due dates via update** — delete and recreate instead

---

## List Reference

### Home Context (Three-Tier)
| List | ID | Tier |
|------|----|------|
| Reminders (Default) | `[UUID]` | Immediate |
| Scheduled | `[UUID]` | Scheduled |
| Backlog | `[UUID]` | Backlog |
| Groceries | `[UUID]` | Shopping (separate) |

**Common tags:** #housework, #scheduling, #improvement

### Work Context (Three-Tier)
| List | ID | Tier |
|------|----|------|
| Work | `[UUID]` | Immediate |
| Work Scheduled | `[UUID]` | Scheduled |
| Work Backlog | `[UUID]` | Backlog |

**Common tags:** [to be added]

### Planning Context (Single List)
| List | ID | Notes |
|------|----|-------|
| Planning | `[UUID]` | PKM system tasks only |

Planning doesn't need three tiers — it's meta-work on the system itself, not day-to-day life management.

### Off Limits
These lists exist but Claude should never read or write to them:
| List | ID | Reason |
|------|----|--------|
| Got To Buy It | `[UUID]` | Personal/shared list |
| Family | `[UUID]` | Family-shared, not AI-managed |

---

## Project-Specific Notes

### Home
- Weekly review in Scheduled list
- Groceries list is for shopping only, not task management
- Example tags: #housework, #scheduling, #improvement, #backlog

### Work
- Weekly review in Work Scheduled list
- Example tags: #backlog, #improvement, #blocked, #project-[...]

### Planning
- Single flat list, no tiers needed
- Example tags: #improvement, #system-design, #prompt-update, #backlog

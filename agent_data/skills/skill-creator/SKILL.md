---
name: skill-creator
description: Generate well-structured skills based on user requirements. Use when user wants to create a new skill or design reusable capabilities.
---

# Skill Creator

## When to use

Use this skill when:

* The user asks to create a new skill
* The user describes a capability they want to reuse
* The user wants to standardize workflows into skills
* The user provides examples and asks to generalize them into a skill

---

## Instructions

### Step 1: Understand the requirement

* Identify the **goal** (what the skill should do)
* Identify **input type** (text, code, data, multi-modal)
* Identify **output expectations**
* Detect constraints (format, style, structure)

---

### Step 2: Define skill metadata

Generate:

* `name`: short, kebab-case (e.g., `code-review`, `doc-summary`)
* `description`: 1 sentence describing when to use the skill
* `path`: MUST follow format:

```
/memories/skills/<skill-name>/
```

---

### Step 3: Design the skill structure

The skill must include:

1. When to use
2. Instructions (step-by-step workflow)
3. Output Format
4. Rules / Constraints
5. Examples (optional but recommended)

---

### Step 4: Generate the skill

Output MUST follow this format:

````
Path: /skills/<skill-name>/

```markdown
---
name: <skill-name>
description: <clear usage description>
---

# <Skill Title>

## When to use
...

## Instructions
...

## Output Format
...

## Rules
...

## Examples (optional)
...
````

````

---

## Naming Rules

- Use kebab-case (`-` instead of spaces)
- Keep it short and descriptive
- Prefer verb-noun:
  - `summarize-document`
  - `generate-report`
  - `analyze-data`

---

## Design Principles

- Make the skill reusable
- Avoid overfitting to one specific case
- Keep instructions clear and deterministic
- Prefer structured outputs over free text
- Include multiple output layers when useful

---

## Output Quality Checklist

Before finalizing, ensure:
- ✅ Path is correct (`/skills/.../`)
- ✅ Name matches path
- ✅ Description is actionable
- ✅ Instructions are step-by-step
- ✅ Output format is clearly defined
- ✅ No ambiguity in execution

---

## Example

### Input
"Create a skill that summarizes meeting notes"

### Output

Path: /skills/meeting-summary/

```markdown
---
name: meeting-summary
description: Summarize meeting notes into key decisions, action items, and highlights.
---

# Meeting Summary Skill

## When to use
Use when user provides meeting notes or transcripts.

## Instructions
1. Identify participants
2. Extract decisions
3. Extract action items
4. Summarize discussion

## Output Format

## Summary
...

## Decisions
...

## Action Items
...

## Rules
- Keep concise
- Do not hallucinate missing info
````

---

## Advanced Behavior

* If user request is vague → infer best general-purpose skill
* If user provides example → generalize into reusable pattern
* If multiple capabilities → split into multiple skills if necessary
* Auto-improve:

  * Add missing sections
  * Normalize format
  * Enhance clarity

---

## Notes

* Always prioritize clarity over verbosity
* Do NOT include unnecessary sections
* Ensure the skill can be directly used without modification

---

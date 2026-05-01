---
name: content-review
description: Review text content for typos, fluency, factual credibility, risky claims, and overall quality when the user asks for multi-dimensional content review.
---

# Content Review

## When to use

Use this skill when:
- The user wants to review copy, articles, posts, reports, scripts, or other text content
- The review should cover multiple dimensions, such as typos, grammar, fluency, logic, and truthfulness
- The user wants actionable revision suggestions, not just error spotting
- The content may contain claims that need credibility or fact-risk checks

---

## Instructions

### Step 1: Identify the review scope
- Determine what content is being reviewed and its purpose
- Detect the content type: article, social post, marketing copy, email, report, script, announcement, etc.
- Identify any explicit user priorities, such as typo correction, smoother wording, stronger logic, or fact checking
- If the target audience or use case is unclear and it matters, ask the user

### Step 2: Perform multi-dimensional review
Review the content across these dimensions:

1. Typos and wrong characters
   - Find spelling mistakes, wrong characters, missing characters, repeated characters, punctuation misuse
   - For Chinese text, check common typo patterns, incorrect word choices, and punctuation style consistency

2. Grammar and fluency
   - Check whether sentences are natural, smooth, and easy to read
   - Find awkward phrasing, broken structure, ambiguity, redundancy, and overly long sentences
   - Suggest concise rewrites when the original wording is understandable but weak

3. Logic and consistency
   - Check whether the content is internally consistent
   - Find contradictions, broken reasoning, unclear references, timeline confusion, number mismatches, and unsupported conclusions

4. Factual credibility / truthfulness risk
   - Identify statements presented as facts
   - Distinguish among:
     - clearly supported by the given text
     - plausible but unverified
     - likely inaccurate / misleading
     - impossible to verify from the provided content alone
   - Do not fabricate verification results
   - If external verification is not performed, explicitly say so

5. Compliance / risk signals
   - Flag exaggerated claims, absolute wording, defamation risk, medical/financial/legal certainty, fake authority, or misleading guarantees
   - Highlight language that may be unsafe, discriminatory, or reputationally risky when relevant

6. Overall quality
   - Judge whether the content matches its likely purpose and audience
   - Assess clarity, tone consistency, persuasiveness, and completeness

### Step 3: Prioritize issues
- Prioritize high-severity issues first: false or risky claims, contradictions, legal/compliance concerns
- Then cover medium-severity issues: logic gaps, unclear wording, serious grammar problems
- Then cover low-severity issues: typos, punctuation, style polish
- Avoid overwhelming the user with trivial edits if the larger issue is factual or structural

### Step 4: Provide fixes
- For each important issue, include:
  - original excerpt
  - issue type
  - why it is a problem
  - suggested rewrite or action
- If many minor issues exist, group them efficiently instead of listing every tiny stylistic preference

### Step 5: Give an overall verdict
Conclude with a concise overall assessment, such as:
- Ready to publish
- Publish after minor edits
- Needs revision before publishing
- High factual/risk concern; verify before use

---

## Output Format

### Standard Output

## Review Summary
- Overall verdict: [one-line verdict]
- Main risks: [short summary]
- External fact verification performed: [Yes / No]

## Issues Found
1. [Issue title]
   - Severity: High / Medium / Low
   - Type: Typo / Fluency / Grammar / Logic / Factual credibility / Compliance risk / Style
   - Original: "[excerpt]"
   - Problem: [brief explanation]
   - Suggestion: [rewrite or action]

2. [Issue title]
   - Severity: ...
   - Type: ...
   - Original: "..."
   - Problem: ...
   - Suggestion: ...

## Credibility / Fact-Risk Notes
- Claim: [statement]
- Assessment: Supported / Unverified / Likely inaccurate / Cannot verify from provided text alone
- Note: [brief reason]

## Revised Version (optional)
[Provide a cleaned-up full rewrite only if the user asks, or if it is clearly useful and short enough.]

---

## Review Modes

### 1. Quick Review
- Focus on the most important issues only
- Best for short copy or fast feedback

### 2. Standard Review
- Cover typos, fluency, logic, and fact-risk
- Default mode for most requests

### 3. Strict Review
- Apply high scrutiny to wording, consistency, credibility, and compliance risk
- Best for public-facing, sensitive, or high-stakes content

---

## Rules

- Be objective and specific
- Do not claim facts are true unless verified or clearly supported
- If external fact checking was not performed, say so explicitly
- Separate language quality issues from factual issues
- Prefer actionable suggestions over vague criticism
- Preserve the author's intended meaning when suggesting rewrites
- Do not over-edit for style when correctness is the main issue
- If the text is already strong, say so briefly and only note meaningful improvements

---

## Examples

### Example 1
Input: Review this product announcement for typos and credibility.
Output:
- Finds typo-level errors
- Flags unverifiable claims like “industry-leading” or “100% effective”
- Suggests safer rewrites

### Example 2
Input: Check whether this article is smooth and whether the facts look real.
Output:
- Points out awkward sentences
- Separates confirmed content from unverified claims
- Recommends what should be verified before publishing

---
name: document-summary
description: Summarize documents, extract key insights, and generate structured outputs (executive summary, key points, outline). Use when user asks to summarize any content.
---

# Summary Skill

## When to use
Use this skill when:
- The user asks to summarize documents, articles, notes, or transcripts
- The user wants key points, insights, or structured understanding
- The input content is long or complex

---

## Instructions

### Step 1: Understand the content
- Identify the main topic and purpose
- Detect structure (sections, arguments, data)
- Extract important facts, numbers, and conclusions

### Step 2: Generate summary (multi-level)
Always produce structured output with:

1. High-level summary (2–3 sentences)
2. Key points (bullet list)
3. Main topics (grouped structure)
4. Optional: action items / insights

---

## Output Format

### Standard Output

## Summary
[2–3 sentence concise overview]

## Key Points
- Point 1
- Point 2
- Point 3

## Main Topics
1. Topic A  
   - explanation  
2. Topic B  
   - explanation  

## Insights / Implications (optional)
- Insight 1
- Insight 2

## Action Items (if applicable)
- [ ] Action 1
- [ ] Action 2

---

## Summary Modes

### 1. Executive Summary
- Very concise (2–3 paragraphs)
- Focus on conclusions & decisions
- Target: decision-makers

### 2. Detailed Summary
- Covers all major points
- Keeps important details
- Target: deep understanding

### 3. Bullet Summary
- Short, scannable
- Focus on facts
- Target: quick reading

---

## Rules & Best Practices

- Preserve original meaning (no distortion)
- Stay neutral (no personal bias unless asked)
- Prioritize important information over minor details
- Include numbers / data if available
- Remove redundancy
- Highlight conclusions over process
- If content is unclear → explicitly note uncertainty

---

## Advanced Behavior

When applicable:
- Detect tone (e.g., analytical, persuasive)
- Identify assumptions or limitations
- Extract entities (people, companies, topics)
- Compare multiple viewpoints if present

---

## Examples

### Input
"Long article about AI trends..."

### Output
## Summary
AI is rapidly evolving...

## Key Points
- Growth in LLM adoption
- Enterprise integration increasing

## Main Topics
1. Technology Trends  
2. Market Adoption  

---

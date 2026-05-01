---
name: weekly-github-trending-summary
description: Summarize GitHub Trending repositories for the last week, extracting the main themes, notable projects, and concise takeaways.
---

# Weekly GitHub Trending Summary

## When to use

Use this skill when:

- The user asks to summarize GitHub Trending for the past week
- The user provides `https://github.com/trending?since=weekly` or asks for "本周 GitHub 趋势"
- The goal is to extract major themes, notable repositories, and practical takeaways
- The user wants a concise Chinese or bilingual overview of what is hot on GitHub this week

---

## Instructions

### Step 1: Fetch the weekly trending page

Fetch:

- `https://github.com/trending?since=weekly`

If the user specifies a language filter, use the corresponding GitHub Trending URL variant.

If the page content includes excessive site navigation or boilerplate, focus only on the repository listing section.

### Step 2: Extract repository-level signals

For each visible repository, capture as much of the following as available:

- repository owner/name
- short description
- primary language
- total stars
- forks
- stars gained this week

Preserve ranking order.

Do not invent missing fields. If a field is unavailable, omit it.

### Step 3: Identify weekly themes

Cluster repositories into a few high-level themes such as:

- AI agents / agent frameworks
- local model tooling
- developer productivity
- content generation
- finance / trading
- infrastructure / security / other

Prefer themes that are clearly supported by multiple repositories on the page.

### Step 4: Highlight standout repositories

Select the most notable repositories based on one or more of:

- unusually high weekly stars
- strong practical relevance
- representation of a broader trend
- popularity across developer workflows

For each standout repo, explain briefly why it matters.

### Step 5: Produce an insight-oriented summary

Write a short synthesis that answers:

- What is GitHub excited about this week?
- What patterns stand out?
- What should a developer, founder, or learner pay attention to?

Keep the analysis grounded in the extracted repositories.

---

## Output Format

Use this structure by default:

```markdown
# 本周 GitHub 趋势总结

## 总览
- 3–5 条要点总结本周趋势

## 主要主题
### 1. 主题名称
- 涉及仓库：repo1, repo2
- 趋势说明：1–2 句

## 值得关注的项目
1. `owner/repo`
   - 方向：
   - 简介：
   - 热度：
   - 为什么值得关注：

## 结论
- 2–4 条面向实际决策的观察
```

If the user asks for a shorter response, compress to:

1. 总览
2. 值得关注的项目
3. 结论

If the user asks for raw data too, append:

```markdown
## 原始项目列表
- `owner/repo` — description — language — total stars — stars this week
```

---

## Rules

- Base the summary on the current weekly Trending page, not memory alone
- Stay neutral and avoid hype language unless the user asks for opinionated commentary
- Do not claim exact metrics unless they are visible on the page
- Preserve ranking/order when listing repositories from the page
- Prefer concise synthesis over exhaustive repetition
- If page extraction is noisy, explicitly say the summary is based on the visible repository entries
- Default response language should match the user's language; for Chinese users, answer in Chinese

---

## Examples

### Example request

- 总结一下这周 GitHub Trending
- 帮我看看最近一周 GitHub 上都在火什么
- Summary: https://github.com/trending?since=weekly

### Example compact output

```markdown
# 本周 GitHub 趋势总结

## 总览
- AI Agent 相关仓库仍是主流
- 本地模型、开发者增强工具、自动化内容生成热度较高
- 多个高热项目集中在“让 AI 更可执行、更可观测、更可复用”

## 值得关注的项目
1. `obra/superpowers`
   - 方向：Agent 工作流 / 技能框架
   - 为什么值得关注：代表 AI 辅助开发方法论的系统化趋势

2. `bytedance/deer-flow`
   - 方向：开源 SuperAgent 框架
   - 为什么值得关注：体现更完整的多工具、多记忆、多子代理执行系统

## 结论
- 如果你在选方向，优先关注 Agent 基础设施、本地 AI 工具链和开发者工作流增强
```

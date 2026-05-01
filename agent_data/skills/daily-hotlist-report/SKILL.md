---
name: daily-hotlist-report
description: Fetch and aggregate current-day hotlist items, then return a report with summary first, raw extracted data next, and analysis/viewpoint last.
---

# Daily Hotlist Report

## When to use

Use this skill when:

- The user wants today's hot topics or hotlist items
- The user provides one or more hotlist pages to extract
- The goal is to aggregate same-day trending content across one or more sources
- The user wants the output ordered as: summary, raw data, then analysis/viewpoint

---

## Instructions

### Step 1: Identify today's hotlist sources

Collect the hotlist pages to fetch.

Typical inputs may include:

- a TopHub aggregate page such as `https://tophub.today/hot`
- one or more source-specific TopHub pages
- a CSS selector for each page when needed

If the user does not specify a selector but the page is clearly a TopHub page, infer the selector conservatively from the page type:

- TopHub overall hot page: `ul.rank-all-item.daily-rank-list`
- TopHub source page: `div.jc.rank-all-item`

If the page type is unclear, ask before proceeding.

### Step 2: Fetch current-day content

Use the webpage fetch tool to extract the requested hotlist content.

For multiple independent sources, fetch them in parallel when possible.

The focus of this skill is current-day hotlist data, not historical snapshots.

### Step 3: Preserve the original hotlist data

Retain the extracted content as faithfully as possible.

Normalize only when helpful for readability:

- keep ranking/order
- keep titles and links
- keep heat, comment counts, or other popularity metrics when present
- keep source/platform names when present
- remove loading placeholders or irrelevant boilerplate such as snapshot-loading text

### Step 4: Aggregate same-day results

Combine all fetched hotlist sources into one same-day report.

For each source, include:

- source label
- URL
- selector used
- item count if visible
- raw extracted content

Then produce a cross-source synthesis covering:

- recurring themes in today's hotlist
- differences in source/platform focus
- standout stories or anomalies

### Step 5: Write the report in required order

Always use this order:

1. 总结
2. 原始数据
3. 看法

The summary should briefly explain what is hot today overall. The final viewpoint should clearly remain separate from the raw data.

---

## Output Format

Use this structure:

```markdown
# 总结
- 用 3–6 条要点概括今天的热榜情况
- 如果有多个来源，指出共同热点与差异
- 可点出最突出的平台或最反复出现的话题

# 原始数据

## 来源 1
- URL: <url>
- Selector: <selector>
- 条目数: <count if known>

<保留当天热榜原始抓取结果，尽量少改写>

## 来源 2
- URL: <url>
- Selector: <selector>
- 条目数: <count if known>

<保留当天热榜原始抓取结果，尽量少改写>

# 看法
- 对今天整体热度分布的判断
- 可指出话题重心、平台偏好、异常高频议题、信息结构特征
- 明确区分事实与观点
```

If the user asks for a shorter result, compress the summary and analysis, but keep the same section order.

---

## Rules

- This skill is specifically for current-day hotlist collection and aggregation
- Preserve original extracted hotlist content as faithfully as possible
- Do not fabricate missing fields such as heat, comments, source names, or counts
- Do not mix opinions into the `原始数据` section
- If a selector returns empty or unrelated content, say so explicitly
- If multiple fetches succeed, combine them into one same-day report unless the user requests separate outputs
- Prefer concise Chinese output when the user is working in Chinese
- Remove irrelevant snapshot/loading text when it is clearly not part of the hotlist data

---

## Examples

### Example 1

User request:

- 获取今天 TopHub 总榜
- 再获取几个来源页
- 最后统一汇总

Expected behavior:

- Fetch the current-day hotlist from each page
- Preserve ranking/title/link/heat or comment data where present
- Return one report with sections: `总结` → `原始数据` → `看法`

### Example 2

User request:

- 抓取 `https://tophub.today/hot` 的 `ul.rank-all-item.daily-rank-list`
- 抓取多个 `https://tophub.today/n/...` 页面的 `div.jc.rank-all-item`
- 汇总今天热榜

Expected behavior:

- Treat each page as one source for today's hotlist
- Keep source-by-source raw extracted content
- Add a concise synthesis of recurring topics and source differences

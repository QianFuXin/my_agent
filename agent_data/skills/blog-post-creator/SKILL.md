---
name: blog-post-creator
description: Generate structured Markdown blog posts with YAML frontmatter, specific section headings, and filename-based titles.
---

# Blog Post Creator Skill

## When to use
Use when the user provides raw content, technical implementations, or rough drafts and wants to transform them into a structured, professional Markdown blog post following a specific template.

## Instructions
1. **Analyze Input**: Analyze the user's input to identify the core topic, key sections (e.g., Background, Implementation, Usage), and important code snippets or commands.
2. **Determine Filename**: Generate a suitable filename in kebab-case based on the core topic (e.g., `how-to-use-llm.md`).
3. **Generate Tags**: Create a relevant `tags` list for the YAML frontmatter.
4. **Structure Content**: Organize the content into logical sections using Markdown headings (`##`, `###`). Common sections include:
    - Background / Origin (e.g., "起因")
    - Implementation (e.g., "实现")
    - Usage / Examples (e.g., "使用方式")
5. **Apply Formatting**:
    - Ensure the first-level heading (`# Title`) is exactly the chosen filename (e.g., `# how-to-use-llm`).
    - Use appropriate Markdown formatting for code (inline `` ` `` or code blocks).
6. **Finalize**: Append the `----` separator at the end of the post.

## Output Format
The output must follow this exact Markdown structure:

```markdown
---
tags: ["tag1", "tag2"]
---

# [filename]

## [Section 1 Title]

[Content...]

## [Section 2 Title]

[Content...]

## [Section 3 Title]

`[code]`

`[code]`

----
```

## Rules
1. **Filename & Title**: The first-level heading (`# Title`) must be the filename (e.g., `topic-name.md`). There must be exactly one `#` heading.
2. **File Naming**: The filename must be derived from the content and be in kebab-case.
3. **Tags**: Include a YAML frontmatter `tags` list with relevant keywords.
4. **Structure**: Use logical Markdown headings (`##`, `###`) to organize content.
5. **Code Blocks**: Use inline code (`` ` ``) or code blocks for commands and snippets as appropriate.
6. **Footer**: Always end the post with `----`.

## Examples

### Input
"I want to write a blog about using Python for web scraping. I used BeautifulSoup. First I installed it with pip install beautifulsoup4. Then I used it to get all the links from a page."

### Output
```markdown
---
tags: ["python", "web-scraping", "beautifulsoup"]
---

# python-web-scraping-with-beautifulsoup

## 起因 (Origin)

Web scraping is a powerful way to collect data from the internet. Python makes this easy with libraries like BeautifulSoup.

## 实现 (Implementation)

First, install the library:

`pip install beautifulsoup4`

## 使用方式 (Usage)

Then, use the following pattern to extract links:

`soup.find_all('a')`

----
```

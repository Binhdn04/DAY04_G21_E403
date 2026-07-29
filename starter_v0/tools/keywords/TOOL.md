---
name: keywords
track: core
kind: local_formatter
requires_env: []
inputs: [text, max_keywords]
outputs: [keywords, keyword_count]
side_effect: false
---
# keywords

Extracts the most frequent meaningful keywords from text supplied by the user.
It runs locally and never sends text to an external API. Use it only when the
user explicitly asks for keywords, key phrases, or tags from supplied text.

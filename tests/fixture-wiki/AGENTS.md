---
schema_version: "1.3.4"
project: "Fixture"
mode: "solo"
link_style: "markdown"
categories:                      # adds models/ and pitch-pls/, drops summaries/
  models: model
  pitch-pls: [entity, concept]
  summaries: none
page_max_kb: 2                   # small, so the fixture can show the size check
size_exempt: ["*-changelog.md"]
log_ops: [release]
check_skip:
  - "raw-only: raw/scratch/*"
---

# Fixture wiki

Test fixture for tools/: per-wiki settings, `frozen:`, *.local.md files and tasks/. See tests/README.md.

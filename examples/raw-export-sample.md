# Sample Conversation Export

=== EXPORT CONFIG ===
```yaml
title: "Example Feature Discussion"
slug: 2026-01-24-example-feature
date: 2026-01-24
source: claude-projects
tags: [meta, internal]

sections_remove: []

code_blocks:
  - id: 1
    language: python
    lines: 10
    action: keep

sensitivity:
  terms: {}
```
=== END CONFIG ===

## Conversation

**User**: Can you help me implement a simple logging function?

**Claude**: I'll create a straightforward logging utility for you.

```python
import logging
from datetime import datetime

def setup_logger(name: str, level: str = "INFO") -> logging.Logger:
    """Set up a configured logger instance."""
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, level))
    handler = logging.StreamHandler()
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    return logger
```

This creates a basic logger with timestamp formatting.

**User**: That works well, thanks!

**Claude**: You're welcome! Let me know if you need any modifications.

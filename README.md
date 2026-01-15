# 🗼 Watchtower: Autonomous Documentation Agent

> **"Code changes. Documentation shouldn't lag behind."**

Watchtower is an AI agent that lives in your CI/CD pipeline. It listens for code changes in a repository, analyzes the semantic difference, and autonomously updates the `README.md` and technical documentation to reflect the new reality.

### 🚧 Status: Active Development (Beta)

---

## ⚡ Why I Built This
Modern software engineering has a sync problem: code evolves daily, but documentation is updated monthly (at best). This leads to "documentation drift" and wasted developer hours. 

I built Watchtower to close this loop. It isn't just a summarizer; it's an **agent** that understands context, decides what is relevant for the documentation, and commits the changes back to the repo.

## 🏗️ Architecture

The system is designed to prevent "infinite loops" (where the agent documents its own documentation commits) and ensures high-quality retrieval.

```mermaid
graph TD
    A[User Pushes Code] -->|GitHub Webhook| B(Watchtower Listener);
    B --> C{Origin Check};
    C -- "Commit by Agent?" --> D[Ignore to prevent Loop];
    C -- "Commit by Human" --> E[Fetch Git Diff];
    E --> F[LLM Reasoning Engine];
    F -->|Analyze Impact| G{Docs Need Update?};
    G -- No --> H[Log & Exit];
    G -- Yes --> I[Generate Updated Markdown];
    I --> J[Create Pull Request / Direct Commit];

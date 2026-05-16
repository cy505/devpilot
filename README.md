# DevPilot — Multi-Agent Intelligent Code Review

DevPilot 是一个基于多 Agent 协同的智能代码审查平台。当 GitHub Pull Request 创建时，自动拉起 4 个专业 Agent（安全审查、性能分析、代码质量、合成汇总）进行深度审查，生成统一报告并自动发布到 PR 评论区。

## Architecture

```
GitHub Webhook (PR opened/reopened/synchronize)
        │
        ▼
┌──────────────────┐
│  FastAPI Server  │  ← POST /webhook
└──────┬───────────┘
       │
       ▼
┌──────────────┐
│ Orchestrator  │  ← Fetch PR diff, dispatch tasks
└──┬───┬───┬───┘
   │   │   │
   ▼   ▼   ▼
┌────┐ ┌────┐ ┌────┐
│Sec │ │Perf│ │Qual│   ← 3 agents run IN PARALLEL
│Agent│ │Agent│ │Agent│
└──┬─┘ └──┬─┘ └──┬─┘
   │      │      │
   └──────┼──────┘
          ▼
   ┌──────────┐
   │Synthesize│  ← Deduplicate, sort by severity, merge
   │  Agent   │
   └─────┬────┘
         ▼
   ┌──────────────┐
   │ GitHub Review │  ← POST /repos/{owner}/{repo}/pulls/{pr}/reviews
   └──────────────┘
```

## Agents

| Agent | Focus |
|-------|-------|
| **Security Agent** | SQL injection, XSS, hardcoded secrets, command injection, path traversal, weak crypto |
| **Performance Agent** | N+1 queries, blocking I/O, memory leaks, O(n²) patterns, missing caches |
| **Quality Agent** | Naming, SOLID, error handling, duplicated code, maintainability |
| **Synthesizer Agent** | Merges 3 reports, deduplicates findings, sorts by severity, produces unified report |

## Quick Start

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env with your API keys
```

Required environment variables:
- `MIMO_API_KEY` — Your Xiaomi MiMo API key
- `GITHUB_TOKEN` — GitHub Personal Access Token (needs `repo` scope)
- `GITHUB_WEBHOOK_SECRET` — (optional) Webhook secret for signature verification

### 3. Run the server

```bash
python -m src.main
# Server starts at http://0.0.0.0:8000
```

### 4. Test locally (without webhook)

```bash
# Review any public PR without setting up a webhook:
curl -X POST "http://localhost:8000/review?owner=<owner>&repo=<repo>&pr_number=<number>"
```

### 5. Setup GitHub Webhook (for production)

1. Use ngrok to expose your local server: `ngrok http 8000`
2. Go to your GitHub repo → Settings → Webhooks → Add webhook
3. Payload URL: `https://<your-ngrok-url>/webhook`
4. Content type: `application/json`
5. Events: "Pull requests"
6. Secret: (optional, match with `GITHUB_WEBHOOK_SECRET`)

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/health` | Health check |
| `POST` | `/webhook` | GitHub webhook receiver (auto-triggers on PR events) |
| `POST` | `/review?owner=&repo=&pr_number=` | Manual review trigger (for testing) |

## Token Consumption

Each PR review consumes tokens across 4 agents. Typical usage per agent:

| Agent | Input Tokens | Output Tokens | Total |
|-------|-------------|---------------|-------|
| Security | 3,000–5,000 | 500–1,000 | ~5,000 |
| Performance | 3,000–5,000 | 500–1,000 | ~5,000 |
| Quality | 3,000–5,000 | 500–1,000 | ~5,000 |
| Synthesizer | 5,000–8,000 | 1,000–2,000 | ~8,000 |
| **Total** | — | — | **~20,000–30,000 per review** |

For a team handling 10 PRs/day, daily consumption reaches 200,000–300,000 tokens.

## Tech Stack

- **Framework**: FastAPI + Uvicorn
- **AI Backend**: MiMo API (Anthropic-compatible Messages API)
- **Integration**: GitHub REST API v3
- **Language**: Python 3.11+

## License

MIT

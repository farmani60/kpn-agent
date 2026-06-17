# README — Simple Version (study notes)

This is a plain-English version of `README.md` so you can understand and remember
your own project. This is NOT for submission — `README.md` is the real one.

---

## What this project is (in one breath)

A smart assistant that answers questions about KPN using public KPN data.

- It's an **AI agent** (it can decide which tool to use) built with LangGraph,
  using Azure OpenAI as the brain.
- It has **two tools**, and each tool has its own search database:
  - `search_kpn_news` → reads KPN news from the website.
  - `search_kpn_cla` → reads the KPN staff contract (the CLA) from a PDF.
- It's a **web service** (FastAPI) with one main address: `POST /ask`.
  It remembers each conversation.
- It's packed in **Docker**. One part loads the data, another part answers questions.
- Every answer ends with a **list of sources** (links and page numbers), so you
  can check where the answer came from.

The full "big cloud version" design is in `ARCHITECTURE.md`.

---

## How to run it (what each step does)

**On your own computer (Python 3.12):**

1. Clear old cached files first (just to be safe):
   - delete `__pycache__` folders and empty the `chroma_db` folder.
   ```bash
    find . -name __pycache__ -exec rm -rf {} + 2>/dev/null
    rm -rf chroma_db/*
    ```
2. `cp .env.example .env` → make your settings file, then add your Azure API key.
3. `pip install -r requirements.txt` → install the libraries.
4. `python -m scripts.build_indexes` → load the data into the search databases.
5. `uvicorn src.api:app --reload` → start the web service.

Then ask it a question with a `curl` command (a way to send a question from the
terminal), for example: *"What is KPN's training budget per year?"*

**With Docker (the cleaner way):**

1. Make your `.env` file (same as above).
2. `docker compose build` → build the image.
3. `docker compose run --rm indexer` → load the data.
4. `docker compose up api` → start the service.

**Example questions you can demo:**
- Contract: *"What is the KPN employability budget per year and what can it be used for?"*
- News: *"What is the most recent KPN news or announcement?"*
- Out of scope: *"What is the capital of France?"* (it should politely refuse.)

## Examples

---
  curl — a tool that sends HTTP requests from the terminal. Like a browser, but no visual interface — just raw request/response.
  
  -s — "silent" — hides progress/download stats so the output is clean.

  -X POST — send a POST request (not GET). POST = "I'm sending data to you", GET = "give me something."

  http://localhost:8000/ask — the address. localhost = your own machine, 8000 = the port the FastAPI server is listening on, /ask = the endpoint.

  -H 'content-type: application/json' — a header that tells the server "the data I'm sending is JSON format." Without this, the server may reject it.

  -d '{"question":"..."}' — the actual data being sent. This is the AskRequest body — exactly what AskRequest expects.

  | jq — pipes the raw JSON response into jq, which pretty-prints it with colors and indentation so it's human-readable.

  Because FastAPI gives you a free webpage — go to http://localhost:8000/docs in a browser and you get an interactive UI (Swagger) to test all endpoints.

### CAO
```bash
curl -s -X POST http://localhost:8000/ask \
  -H 'content-type: application/json' \
  -d '{"question":"What is the KPN employability budget per year and what can it be used for?"}' | jq
```

### News
```bash
curl -s -X POST http://localhost:8000/ask \
  -H 'content-type: application/json' \
  -d '{"question":"What is the most recent KPN news or announcement?"}' | jq
```

### Out-of-scope
```bash
curl -s -X POST http://localhost:8000/ask \
  -H 'content-type: application/json' \
  -d '{"question":"What is the capital of France?"}' | jq
```
---

## What each file does (the map)

| File / folder | What it does (simple) |
|---|---|
| `src/config.py` | All settings in one place (keys, sizes, URLs). |
| `src/llm.py` | Connects to the AI brain (Azure chat) and the embeddings (local). |
| `src/vectorstore.py` | The search database wrapper. One database per source. |
| `src/ingestion/base.py` | Shared helpers: cut text into pieces, download with retry. |
| `src/ingestion/cla.py` | Loads the contract PDF → pieces → database. |
| `src/ingestion/news.py` | Reads news web pages → pieces → database. |
| `src/tools.py` | The two tools the agent can use. |
| `src/agent.py` | The AI agent: picks tools, writes the answer. |
| `src/api.py` | The web service (the `/ask` address). |
| `src/logging_setup.py` | Logs written as JSON (easy for monitoring). |
| `scripts/build_indexes.py` | The run-once script that loads all data. |
| `tests/test_smoke.py` | Quick tests (no internet needed). |

---

## The choices I made and why (the important part)

I had about 90 minutes. Here's what I chose and what I skipped.

### Why two tools, not four
The task said "at least two." I picked the two with the most value for the time:
- The **contract (CLA)** is one PDF — the fastest thing to load.
- **News** is messy, real-world web data — it shows I can handle real ingestion
  (reading web pages, finding links, surviving broken pages).

The other two ideas (products, annual report) are in my big design. Adding each
one later is just one new loader file and one new tool. Skipping them was a choice,
not a mistake.

### The embeddings decision (important — they'll ask)
("Embeddings" = turning text into numbers so it can be searched.)

The Azure embedding model they gave me was on a cheap tier with a tight **speed
limit** (tokens per minute). Even after tuning, loading the full contract kept
hitting the limit, so I couldn't load all the data in time.

**So I switched embeddings to a small local model** that runs on my own machine —
no limit, no internet needed, works in Dutch and English. With it, the full
contract (84 pages, 188 pieces) and the news (45 pieces) load in about 10 seconds.
The **chat brain stays on Azure** (that's where their model matters most).

This is a real production pattern, not just a patch: local embeddings give cost
control, privacy, steady speed, and no rate limits when loading. In the big design,
the Azure embedding model runs on "Provisioned Throughput" where the limit problem
goes away — but local embeddings stay a real option. Switching back is one line of
code (I left the Azure version in the file, commented out).

### What is LangChain/LangGraph, and why we used it
**LangChain** is a library that gives you ready-made building blocks for AI
apps — connecting to LLMs, wrapping tools, chunking text, talking to vector
databases — so you don't write that plumbing yourself. **LangGraph** is its
sister library, built for agents: it gives you the ReAct loop, memory
(checkpointing), and message handling out of the box.

**Why I used it:** with 90 minutes, writing the tool-calling loop, retry logic,
and message format by hand would burn most of the time budget on plumbing
instead of the KPN-specific logic. `create_react_agent` gave that for free.

**Other options I considered:**
- **Raw OpenAI/Azure SDK + my own loop** — full control, but I'd hand-write the
  tool-calling loop, retries, and memory. Too slow for 90 minutes.
- **LlamaIndex** — strong for pure RAG, but less mature for multi-tool agents.
- **Semantic Kernel** (Microsoft) — fits Azure well, but smaller community/
  fewer examples than LangChain for agent patterns.

LangChain/LangGraph won on speed-to-build and being the most common pattern
interviewers expect to see.

### Why one AI agent (ReAct), not a team of agents
For only 2–4 tools, one agent is simpler and easier to fix. A team of agents (with
a manager) is only worth the extra complexity at around 10+ tools, or when tools
need very different kinds of thinking. I noted this as the next step.

**How a team of agents would work (the next step):**

Think of it like a company. Right now there is one employee who does everything.
In the multi-agent version:

- There is a **manager agent** (called a "supervisor"). It reads the user's question
  and decides who to send it to. It does not answer itself.
- There are **specialist agents** — one per domain. For example:
  - A "CLA specialist" that only knows about the employment contract.
  - A "News specialist" that only knows about press releases.
  - A "Products specialist" for KPN business products.
- The flow: **user → manager → specialist → manager → user**.
  The manager collects the specialist's answer and writes the final reply.

**Why not do this now?** With only 2 tools, adding a manager just adds a
middle layer with no real benefit — it would be like hiring a manager for a
team of one person. The single agent already picks the right tool on its own.
The rule of thumb: go multi-agent when you have 10+ tools, or when different
questions need genuinely different reasoning styles.

### Why a separate database per source
- Sources are easy: the database name IS the source.
- I can reload one source without touching the others.
- I can measure quality per source.
The downside: the agent has to choose which database to search. I prefer that —
if quality drops, I know exactly which source caused it.

### Why temperature 0
("Temperature" = how random the AI is. 0 = not random.)
Same question always gives the same answer. That makes bugs repeatable and tests
stable. For a facts assistant I don't want random creativity.

### Why JSON logs
Each log line is a JSON object, so it can go straight into Azure monitoring with
no extra work.

---

## What's missing (on purpose) and the real-world fix

| What I skipped | Why | Real-world fix |
|---|---|---|
| Big cloud database | No time; small data | Azure AI Search |
| Re-ranker (sharper results) | Data is small, search is fine | Add a re-ranker model |
| Safety layer | No time | Hide personal data + block bad input |
| Shared memory | Simple was enough | Cosmos DB shared memory |
| Auto data loading | Manual was enough | Scheduled / triggered loading |
| Security & privacy | Demo only; no real users | Azure Key Vault, Entra ID, Private Endpoints |
| Monitoring & alerting | Demo only; no live traffic | Azure Monitor, Application Insights, dashboards |
| Cost & speed control | Demo has no real traffic | Caching, smaller models, token limits |

**What each one means in plain English:**

- **Big cloud database (Azure AI Search):** Right now search is done by Chroma,
  a simple database that runs on my own machine. In production, Azure AI Search
  replaces it — it lives in the cloud, handles millions of documents, supports
  keyword + vector search at the same time (hybrid search), and scales
  automatically. Chroma is fine for a demo; Azure AI Search is what a real
  product uses.

- **Re-ranker (sharper results):** The current search finds the top 5 chunks by
  similarity score. A re-ranker is a second AI model that takes those 5 results
  and re-orders them by which one actually *answers the question best* — not just
  which one is mathematically closest. It's like a second opinion that improves
  accuracy. Not needed when the data is small and well-structured.

  **How it works in simple steps:**
  1. Vector search returns top 5 chunks (fast but rough).
  2. The re-ranker reads the question AND each chunk together and scores them
     (slower but much more accurate).
  3. The top 1–2 re-ranked chunks go to the LLM instead of all 5.

  The result: fewer but better chunks → shorter prompt → more focused answer.
  A common free re-ranker model is `cross-encoder/ms-marco-MiniLM-L-6-v2`
  (runs locally, no API needed). In Azure, this step can run inside
  Azure AI Search as a built-in semantic ranker.

- **What is a guardrail?** A guardrail is a check that runs *before* or *after*
  the LLM call to block bad input or bad output — like a fence on a mountain
  road. Example: block a question asking for someone's SSN, or block an answer
  that leaks a password. **How to add one later:** wrap the `ask()` call in
  `agent.py` with a check (e.g. call Presidio/Content Safety first), and only
  call the agent if the check passes — a few lines of code, no architecture change.

- **Safety layer:** Nothing stops a user from asking the agent to reveal personal
  data or sending a harmful prompt. A safety layer has two parts: (1) **Presidio**
  — scans text and hides names, emails, phone numbers before they reach the LLM;
  (2) **Azure Content Safety** — blocks toxic or harmful inputs. I skipped both
  for speed; in production they run on every request.

- **Shared memory (Cosmos DB):** Right now conversation memory lives in RAM
  (`MemorySaver`). That means if the server restarts, every conversation is
  forgotten. Cosmos DB is a cloud database that stores the memory permanently —
  so a user can continue a conversation hours later, even after a server restart
  or a new deployment.

- **Security & privacy (Azure production hardening):** Right now the API key
  sits in a `.env` file and anyone who can reach `localhost:8000` can ask
  questions. In production, five Azure services lock this down:

  - **Azure Key Vault** — secrets (API keys, passwords) are stored in a secure
    vault, not in files. The app fetches them at startup. If a key leaks, you
    rotate it in one place and every service picks up the new key automatically.

  - **Azure Entra ID (formerly Active Directory)** — controls *who* can call
    the API. Only authenticated KPN employees (or approved apps) get a token;
    everyone else is blocked before the request even reaches the agent.

  - **Private Endpoints** — the database, the AI model, and the API all talk
    to each other over KPN's private internal network, never over the public
    internet. An attacker on the internet cannot even see these services exist.

  - **Microsoft Presidio** — scans every user question for personal data
    (names, email addresses, phone numbers, ID numbers) and anonymizes them
    before they are sent to the LLM. Protects user privacy and helps with GDPR.

  - **Azure Content Safety** — a filter that sits in front of the agent and
    blocks harmful, toxic, or off-policy inputs and outputs. Prevents prompt
    injection attacks where a user tries to trick the agent into doing something
    it shouldn't.

  Together these five layers cover the main production concerns: secrets
  management, authentication, network isolation, privacy (GDPR), and
  content safety.

- **Auto data loading:** Right now someone has to manually run
  `python -m scripts.build_indexes` to refresh the data. In production, this
  runs automatically on a schedule (e.g. every night) or is triggered whenever
  KPN publishes a new document — using Azure Functions or Azure Data Factory.
  No human needed.

- **Cost & speed control:** Every call to the LLM costs money and takes time.
  Four levers to control both:

  | Lever | What it does | Saves |
  |---|---|---|
  | **Answer cache** | Store the answer to a common question; return it instantly next time without calling the LLM | Cost + speed |
  | **Smaller model for simple questions** | Use GPT-4o-mini for easy questions, GPT-4o only for hard ones | Cost |
  | **Limit `top_k`** | Send fewer chunks to the LLM (we use 5); fewer tokens = cheaper + faster | Cost + speed |
  | **Streaming** | Send the answer word-by-word as it is generated so the user sees output immediately, even if the full answer takes 5 seconds | Speed (feels faster) |

  In the demo, none of these are needed — one user, occasional requests.
  In production with hundreds of users per hour, they matter a lot.

- **Monitoring & alerting:** Knowing the agent is alive is not the same as
  knowing it is working *well*. Here is what monitoring looks like at each level:

  **In the demo (what we already have):**
  - Every request writes a structured JSON log line — question length, which
    tools were called, whether it succeeded or failed, how long it took.
    Logs are printed to the terminal (stdout) — no file, no cloud.
  - The `/health` endpoint tells you the server is alive.
  - You can read logs in the terminal and spot errors manually.

  **In production without Azure (open-source options):**
  - **Prometheus + Grafana** — collect numbers (requests per minute, response
    time, error rate) and show them on a live dashboard. Free and self-hosted.
  - **LangSmith** (by LangChain) — records every agent run: which tools were
    called, what the LLM said at each step, how long each step took. Good for
    debugging bad answers.

  **In production with Azure:**
  - **Application Insights** — the JSON logs we already write ship here
    automatically. You can search them, build charts, and set alerts
    (e.g. "alert me if error rate goes above 5%").
  - **Azure Monitor** — watches the whole system: CPU, memory, API latency,
    number of requests. One dashboard for everything.
  - **Azure Log Analytics** — lets you query logs like a database:
    "show me all questions where no tool was called" or "average response
    time per hour today."

  **What to do if performance drops:**

  | Symptom | Likely cause | Fix |
  |---|---|---|
  | Answers are wrong or vague | Search returning bad chunks | Check chunk size, re-index, or add a re-ranker |
  | Agent ignores a tool | Tool docstring is unclear | Rewrite the docstring to be more specific |
  | Slow responses | LLM latency or rate limits | Check Azure quota, add retries, or upgrade tier |
  | Agent hallucinates | No relevant chunks found | Add more data, lower `top_k` threshold |
  | High error rate | Azure outage or key expired | Check Key Vault, rotate keys, check Azure status page |

The point: these are **choices because of time**, each with a clear plan, not
things I forgot.

---

## Testing

`pytest -q` runs quick tests. They do NOT call Azure or the internet — they just
check the code imports and that text-cutting works.

---

## One-line summary to remember

> "A small, working KPN assistant that proves the full path — load data, search,
> answer with sources — and a clear plan for the big production version."

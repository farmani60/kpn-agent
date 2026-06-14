# ARCHITECTURE — Simple Version (study notes)

This is a plain-English version of `ARCHITECTURE.md` so you can understand and
remember the "big cloud version" of your design. This is NOT for submission —
`ARCHITECTURE.md` is the real one.

Big idea: the project in this repo is a small slice. This doc is what you'd build
for real, at full KPN scale, on Azure.

---

## 1. The big picture (follow the path of a question)

### Logical view (the diagram)

This shows the Azure pieces and how they talk to each other. Follow the arrows
top to bottom for a live question; the dotted box at the bottom is the separate
"load the data" job that runs on its own.

```
        ┌─────────────────────────────────────────────┐
        │  USERS  (internal KPN app / agent desktop)   │
        └───────────────────────┬─────────────────────┘
                                 │  login + question
                                 ▼
                  ┌──────────────────────────────┐
                  │  API Management (front door)  │  who are you? how fast?
                  └───────────────┬──────────────┘
                                  ▼
                  ┌──────────────────────────────┐
                  │  Orchestrator (the brain)     │  FastAPI on AKS
                  │  the AI agent(s)              │
                  └───┬───────────┬───────────┬──┘
                      │           │           │
            ┌─────────▼──┐  ┌─────▼──────┐  ┌─▼───────────────┐
            │ Guardrails │  │  Tools     │  │  Azure AI Search│
            │ (safety):  │  │ (news,CLA, │  │  hybrid search  │
            │ hide PII,  │  │  products) │  │ (meaning+words) │
            │ block      │  └────────────┘  └─────┬───────────┘
            │ attacks    │                        │ best chunks
            └────────────┘                        ▼
                                  ┌──────────────────────────────┐
                                  │  Azure OpenAI (the AI models) │
                                  │  chat = writes the answer     │
                                  │  embeddings = text → numbers  │
                                  └──────────────┬───────────────┘
                                                 │  answer + sources
                                                 ▼
                                  (back through the front door to the user)

  ┌─ - - - - - - - - - - - LOADING DATA (runs separately) - - - - - - - - - ┐
  │  KPN web/PDF  →  Functions / Data Factory  →  cut + turn into numbers     │
  │              →  store in Azure AI Search  (on a schedule / when KPN posts)│
  └─ - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - ┘

  Always-on around everything:
   • Key Vault (secrets)   • Private network + Entra ID login (security)
   • Application Insights (monitoring)   • Region: West Europe (data stays in EU)
```

### What each box is (memorize these — one line each)

Think of it like a company office. Each box is a "worker" with one job.

| Box | What it is | What it does | Memory hook |
|---|---|---|---|
| **Users** | KPN staff or their apps | Ask the questions | The customers walking in |
| **API Management (front door)** | A gateway in front of everything | Checks login, limits how fast people ask, logs traffic | The security guard at the door |
| **Orchestrator / AI agent** | The main app (FastAPI) running on AKS | Receives the question and decides what to do | The manager who runs the job |
| **AKS (Azure Kubernetes Service)** | Where the app runs | Runs many copies, scales up/down, restarts if one dies | The building the workers sit in |
| **Guardrails** | A safety checker | Hides personal data, blocks attacks and bad input | The safety inspector |
| **Tools** | The agent's skills (news, CLA, products) | Each one searches one data source | The specialist clerks |
| **Azure AI Search** | The search database | Finds the right text pieces using meaning **and** exact words (hybrid) | The super-fast librarian |
| **Azure OpenAI – chat** | The big AI model (GPT) | Reads the found text and writes the answer | The writer |
| **Azure OpenAI – embeddings** | A smaller AI model | Turns text into numbers so it can be searched | The translator (words → numbers) |
| **Functions / Data Factory** | Background data loaders | Fetch KPN web/PDF, cut into pieces, store in search | The night shift filling the shelves |
| **Key Vault** | A secure safe | Stores secrets (keys, passwords) so they're never in the code | The locked safe |
| **Entra ID + private network** | Login + closed network | Only allowed people/services connect; nothing on the open internet | The ID badges + private hallways |
| **Application Insights** | The monitoring tool | Watches everything, shows errors and what the AI did | The CCTV cameras |
| **West Europe (region)** | The location of all servers | Keeps all data inside the EU (legal rule) | The country the office is in |

How to remember the flow in one sentence:
> "Guard at the door → manager → safety check → clerks search the librarian →
> the writer writes the answer → cameras watch it all, secrets in the safe."

### In words (follow the path of a question)

Imagine a question traveling through the system:

1. **A user** (an internal KPN app or agent desktop) sends a question.
2. **API Management (the front door)** checks who they are and limits how fast
   they can ask. It's the security gate.
3. **The orchestrator** (the main brain, FastAPI on Kubernetes/AKS) receives it.
4. **Guardrails** check the question for bad stuff and hide personal data.
5. **The agent(s)** decide which tool or specialist to use.
6. **Search (Azure AI Search)** finds the right documents using hybrid search
   (meaning + exact words).
7. **Azure OpenAI** (the AI models) writes the answer.
8. The answer goes back through the gate to the user, with its sources.

Separately, in the background:
- **Loading data**: KPN web sources → Azure Functions / Data Factory → cut and
  turn into numbers → store in Azure AI Search. This runs on its own, on a schedule.

Always-on supporting pieces:
- **Security**: secrets in Key Vault, private network connections, login via Entra ID.
- **Monitoring**: Application Insights + tracing to see what the AI did.
- **Region**: everything in West Europe — data stays in the EU.

---

## 2. Prototype vs. Production (what I built vs. what's real)

This table is gold for the interview. It shows you know the difference between a
demo and a real system.

| Piece | What I built (prototype) | What I'd build (production) |
|---|---|---|
| Brain / agent | One ReAct agent | A manager agent + specialist agents |
| Tools | 2 (News, CLA) | 4+ (add products, report, plus billing, CRM, etc.) |
| Search | Chroma (small, local) | Azure AI Search (big, hybrid search) |
| Re-ranker | none | A model that sharpens the top results |
| Embeddings | Local small model (because of the speed limit) | Azure `text-embedding-3-large` |
| Chat model | Azure OpenAI | Same, plus a cheaper model for easy routing |
| Memory | Inside the app | Shared memory in Cosmos DB |
| Data loading | Run-once script | Scheduled + triggered (Functions / Data Factory) |
| Login | none (local) | Proper login via Entra ID |
| Safety | prompt only | Full safety layer (hide personal data, block attacks) |
| Monitoring | JSON logs | Full monitoring + AI tracing |
| Hosting | uvicorn + Docker | Kubernetes (AKS), many copies, auto-scaling |
| Infrastructure | docker-compose | Infrastructure-as-code (Bicep) |

---

## 3. Why I made the key choices (simple reasons)

### One agent now, a team of agents later
One agent is the right default when you have few tools — it's easy to follow and
fix. A team of agents adds delay and complexity. You only pay that price when you
have lots of tools (around 10+) or tools that think in very different ways (for
example, money math for the annual report vs. HR rules for the contract).

### Azure AI Search instead of Chroma (at scale)
Chroma is great for a quick demo. At KPN scale you want a managed service with
backups, that scales to huge data, and that does **hybrid search** — matching both
meaning AND exact words. Exact words matter for telecom things like product codes
and error codes that plain meaning-search misses.

### Mix of "reserved" and "pay-as-you-go" AI capacity
Buy a fixed, reserved amount of AI power for the steady daily traffic (so speed is
guaranteed), and pay-as-you-go for spikes. Keep adjusting the balance.

### Hybrid search (not just meaning-search)
Meaning-search misses exact words. Word-search misses different wording. You need
both. Azure AI Search does both and combines them automatically.

### A re-ranker before writing the answer
First search is fast but rough. A re-ranker is a slower, smarter model that
re-orders the top results and keeps the best few. It's the single best way to
improve answer quality on hard questions.

---

## 4. How I'd test quality

**Before every code change (a quality gate):**
- A fixed list of questions with known good answers.
- Measure: did it find the right text? Is the answer true to the sources? Are the
  sources correct? Did it reply in the right language?
- Hard rule: a change can't make quality drop below a set amount.

**For the agent itself:**
- Did it pick the right tools in the right order?
- How often does each tool work correctly?

**In real use:**
- Thumbs up/down on every answer.
- Spot-check 5% of answers with an AI judge.
- Track business results: faster handling, more questions solved first time.

---

## 5. Security and rules (simple)

- Everything in **West Europe** — data never leaves the EU.
- **Private connections** between services — nothing on the open internet.
- **Service-to-service login** with managed identity — no passwords in the code.
- **Key Vault** for the few secrets, with rotation.
- **Role-based access** tied to KPN's existing groups.
- **Hide personal data** (Dutch IDs, IBAN, phone, address) on input and output.
- **Block attacks** (prompt injection / jailbreaks) with a safety service.
- **Audit log**: record every tool use — who, what, and a result fingerprint.

---

## 6. The plan (roadmap), in order

1. Add the last two public-data tools (products, annual report).
2. Move search to Azure AI Search (hybrid).
3. Add the re-ranker.
4. Add the safety layer.
5. Add full monitoring and AI tracing.
6. Wire automatic quality testing into every change.
7. Move to a team of agents once there are many tools.
8. Add internal tools (billing, CRM, network) — with a human approving any action
   that changes something.
9. Move memory to Cosmos DB so many copies share it.
10. Add cost controls (cheaper model for easy tasks, caching, budgets).

---

## One-line summary to remember

> "The repo is a small slice. The real version is the same ideas scaled up on
> Azure: hybrid search, a re-ranker, a safety layer, proper login, monitoring,
> and a clear order to build them in."

# KPN Interview Prep — Simple Version

This is your study sheet for the ~90-minute live interview. It is written in
plain, simple English so you can understand it deeply and memorize it.

How to use it:
- Read it out loud. If you can say an answer in your own words, you know it.
- You do NOT need to memorize word-for-word. Memorize the **shape** of each answer.
- The golden rule is at the top. Everything else is just examples of it.

---

## THE ONE RULE (memorize this first)

KPN told you exactly how they grade you. They care about:
**your choices, your reasons, and how you handle trade-offs.**

So every answer you give should follow this simple 4-step shape:

> **1. What I did.   2. Why I did it.   3. What I gave up (the trade-off).   4. When I would change it.**

Say it like a little story. Example:
> "I used Chroma *(what)*. It was the fastest way to get a working databa src/api.py is the front desk of your app — it's what turns your agent into a web service that people can send questions to over the internet. Let me go through each piece in order.
                                
  ---
  Top setup (before any function)

  configure_logging()
  log = get_logger("api")
  _agent = None
  - configure_logging() — turns on the JSON logging (from logging_setup.py) so the app can write its diary.
  - log — the "pen" this file uses to write log messages. 
  - _agent = None — an empty slot that will later hold the built agent. It starts empty; it gets filled when the app starts up (see lifespan next).

  ---
  lifespan(app) — the startup & shutdown routine 🚦

  async def lifespan(app: FastAPI):
      _agent = build_agent()   # runs ONCE when the app starts
      yield                    # app runs here, serving requests
      # (after yield = shutdown)

  This is special: it runs code once when the app boots up, and once when it shuts down.
  - Before yield: it builds the agent (build_agent()) and stores it in _agent. This is the slow part (loading the model), so doing it once at startup means every question afterwards is
  fast.
  - yield: "pause here while the app runs and answers questions."
  - After yield: shutdown cleanup (just logs "shutdown" here).

  ▎ Hook: "Build the agent once when the app turns on, so we don't rebuild it on every question."

  ---
  app = FastAPI(...) — the web application itself 🌐

  This creates the web service. It gives it a title, version, description, and tells it to use the lifespan routine above. This app object is what uvicorn runs when you start the
  server.

  ▎ Hook: "This line IS the web app."

  ---
  AskRequest — the shape of the incoming question 📥

  class AskRequest(BaseModel):
      question: str          # 3 to 2000 characters
      thread_id: str | None  # optional conversation id

  This describes what a valid request must look like. When someone sends a question, FastAPI checks it against this:
  - question — required text, must be 3–2000 characters (so empty or giant inputs are rejected automatically).
  - thread_id — optional; if given, it continues an existing conversation (memory).

  ▎ Hook: "The rulebook for what users are allowed to send in."

  ---
  AskResponse — the shape of the answer going back 📤

  class AskResponse(BaseModel):
      answer: str
      tool_calls: list[...]
      thread_id: str

  This describes what the app sends back:
  - answer — the final text answer.
  - tool_calls — which tools the agent used (for transparency).
  - thread_id — the conversation id, so the user can send it back for follow-ups.
  
  ▎ Hook: "The fixed shape of every reply."

  ---
  health() — the "are you alive?" check ❤️ 

  @app.get("/health")
  def health():
      return {"status": "ok"}

  A tiny endpoint at /health. If you visit it and it replies {"status": "ok"}, the app is running. Used by Docker/Kubernetes to monitor whether the service is healthy.

  ▎ Hook: "A heartbeat — proves the app is up."

  ---
  ask_endpoint(req) — the main one, answers questions 🧠

  @app.post("/ask")
  def ask_endpoint(req: AskRequest) -> AskResponse:
      ...

  This is the heart of the file. When someone sends a question to /ask, this runs:

  1. Check the agent is ready. If _agent is still empty, return error 503 ("not ready").
  2. Get a thread_id. Use the one the user sent, or make a new one (uuid4()) for a fresh conversation.
  3. Log that a question came in.
  4. Run the agent — calls ask(_agent, question, thread_id) to actually get the answer.
  5. Handle errors — if anything crashes, log it and return error 500 instead of exploding.
  6. Return the answer, the tools used, and the thread_id, all in the AskResponse shape.

  ▎ Hook: "Take the question, run the agent, send back the answer + sources + conversation id."

  ---
  How it all fits together (the flow)

  App starts → lifespan builds the agent once
          ↓
  User sends POST /ask  with a question
          ↓
  FastAPI checks it matches AskRequest (valid input?)
          ↓
  ask_endpoint() → runs the agent → gets answer
          ↓
  Sends back AskResponse (answer + tool_calls + thread_id)
  This is the heart of the file. When someone sends a question to /ask, this runs:

  1. Check the agent is ready. If _agent is still empty, return error 503 ("not ready").
  2. Get a thread_id. Use the one the user sent, or make a new one (uuid4()) for a fresh conversation.
  3. Log that a question came in.
  4. Run the agent — calls ask(_agent, question, thread_id) to actually get the answer.
  5. Handle errors — if anything crashes, log it and return error 500 instead of exploding.
  6. Return the answer, the tools used, and the thread_id, all in the AskResponse shape.

  ▎ Hook: "Take the question, run the agent, send back the answer + sources + conversation id."

  ---
  How it all fits together (the flow)

  App starts → lifespan builds the agent once
          ↓
  User sends POST /ask  with a question
          ↓
  FastAPI checks it matches AskRequest (valid input?)
          ↓
  ask_endpoint() → runs the agent → gets answer
          ↓
  Sends back AskResponse (answer + tool_calls + thread_id)

  One-line summary to remember:

  ▎ "api.py is the web front desk: it builds the agent once at startup, defines the input/output shapes, has a /health heartbeat, and a /ask endpoint that runs the agent and returns
  ▎ the answer."

  Two senior-level touches to mention in the interview

  - Build-once-at-startup (lifespan) instead of per-request → fast, efficient. (This is part of A13 in your prep doc.)
  - Input validation (AskRequest limits) and clean error handling (503/500 instead of crashing) → production hygiene, not just a demo.
se in 90 minutes *(why)*. The cost is it doesn't scale big *(trade-off)*. So in production I'd switch to Azure AI Search *(when I'd change it)*."

That's it. If you can do this for any decision, you will pass.

---

## What you built (say this in the first minute)

Keep it simple. You can say:

> "I built a smart assistant that answers questions about KPN using public KPN
> data. It has two 'tools': one reads KPN news from the website, one reads the
> KPN staff contract (the CLA) from a PDF. Both store their text in a search
> database. When you ask a question, the AI agent picks the right tool, searches
> it, and writes an answer. Every answer ends with a list of sources, so you can
> check where it came from. It runs as a web service and it's packed in Docker.
> I also wrote down the full Azure design for the real, large version."

The simple picture of how it works:

```
KPN website news  ─┐
KPN contract PDF  ─┤─►  cut into small pieces  ─►  turn into numbers  ─►  search database
                                                                              │
You ask a question ─► the AI agent ─► picks a tool ─► searches ─► writes answer + sources
```

---

# PART A — Questions about YOUR code

### A1. "Walk us through what you built."

Just follow the question from start to end:

> "A question comes into the `/ask` web address. The agent was already built when
> the app started, so it's fast. The agent looks at the question and decides which
> tool to use. The tool searches one database and returns the matching text plus
> where it came from. The AI then writes the final answer and adds the sources at
> the bottom. The databases are filled ahead of time by a separate script — I keep
> the 'loading data' part separate from the 'answering questions' part."

Key point to say: **I split it into two jobs — loading the data, and answering
questions. They run separately.** (This sounds senior.)

### A2. "Why one AI agent? Why not many agents, or plain search?"

Think of three levels:

> "Plain search just grabs documents — it can't *decide* which source to use.
> A single smart agent can decide which tool to use and can use more than one.
> Many agents (a 'team' with a manager) is powerful but complicated. With only
> two tools, a team of agents is too much. One agent is simpler and easier to
> fix. I'd only switch to many agents when I have lots of tools — around 10 or
> more."

Trade-off to admit: one agent does one extra thinking step, so it's slightly
slower than plain search. Worth it for the smarts.

### A3. "Why Chroma for the database? What's wrong with it for real production?"

> "Chroma was the fastest way to get a working search database in 90 minutes —
> no setup, runs inside my app. It's fine for small data. For real KPN scale I'd
> use Azure AI Search, because it scales bigger, is more secure, and can do
> 'hybrid search' — matching both meaning AND exact words. Exact words matter for
> things like product codes ('F-Box-V10') that plain meaning-search misses."

### A4. "Why a separate database for each source, not one big one?"

> "Three reasons. One: sources are easy because the database name IS the source.
> Two: I can reload one source without touching the others. Three: I can measure
> quality per source. The downside is the agent has to choose which one to search.
> But I prefer that — if quality drops, I know exactly which source is the problem.
> One big mixed database hides that."

### A5. "Explain how you cut the documents into pieces (chunking)."

Simple idea: big documents must be cut into small pieces before searching.

> "I cut text into pieces of about 500 'tokens' (a token is roughly a word piece).
> I count in tokens, not letters, because that's how the AI counts too. I also let
> pieces overlap a little (75 tokens). Overlap means if an answer sits on the line
> between two pieces, it isn't cut in half and lost."

If they ask the downside:
> "My cutting doesn't understand structure — it can cut in the middle of a table
> or a contract rule. For the contract, cutting by rule/section would be better.
> I chose the simple, safe method for the time I had."

### A6. "How do the sources/citations work? How do you stop fake sources?"

> "Each tool returns the text AND where it came from (the link, the page number).
> So when the AI cites a source, it's citing something it actually received — not
> making it up. I also tell the AI in its instructions to only use what the tools
> give it, and to always list its sources at the end."

Be honest:
> "The instructions push it to behave, but don't 100% guarantee it. The stronger
> version, which I'd add in production, is a check after the answer: confirm every
> cited source really was in the search results, and fix it if not."

### A7. "Why temperature 0?"

Temperature = how random the AI is. 0 = not random.

> "I set it to 0 so the same question always gives the same answer. That makes bugs
> repeatable and testing stable. For a facts assistant, I don't want random
> creativity — I want the same correct answer every time."

### A8. "How does the memory work? What breaks when it gets big?"

> "Each conversation has an ID, so the agent remembers earlier messages in that
> chat. The problem: the memory lives inside one running copy of the app. If I run
> several copies for scale, your next message might hit a copy that doesn't
> remember you. The fix is shared memory in a real database like Cosmos DB."

### A9. "Walk through the news scraper. What's fragile about it?"

> "It opens the KPN news page, finds the links to articles, opens each article,
> cleans out the menus and footers, keeps the main text, cuts it into pieces, and
> saves it. It's careful on purpose: it limits how many articles, saves a copy on
> disk, and if one article fails it skips it instead of crashing."

The weakness (say it first):
> "It depends on KPN's exact page layout. If they change their website, it breaks.
> The stronger way is to use their RSS/sitemap feed — a clean, stable list of
> articles — instead of reading the raw web page."

### A10. "Why save a copy of downloads and retry on failure?"

> "Internet calls fail sometimes, so I retry a few times with growing waits — one
> hiccup shouldn't ruin the whole load. I also save downloads on disk so re-runs
> reuse them instead of hitting KPN's site again. That's faster and more polite."

### A11. "How would you test if this system is good?"

Keep it in three buckets:

> "First, before every change: a fixed list of questions with known good answers.
> I measure 'did it find the right text', 'is the answer faithful to the sources',
> and 'are the sources correct'. If quality drops, the change is blocked.
> Second, for the agent itself: did it pick the right tools in the right order.
> Third, in real use: thumbs up/down from users, and tracking business results
> like faster handling time."

### A12. "What's missing for production? What did you skip on purpose?"

This is where you sound senior. Own it:

> "On purpose I skipped: a re-ranker (to sharpen results), a safety layer (to
> block bad input and hide personal data), shared memory, and the big cloud
> database. Every one of these is a planned next step written in my architecture
> doc. They were time choices, not mistakes."

### A13. "Why FastAPI, build-at-startup, JSON logs, non-root Docker?"

> "FastAPI gives me automatic docs and input checking. I build the agent once when
> the app starts, not on every request, so it's fast. My logs are JSON so they can
> go straight into Azure monitoring with no extra work. My Docker image is small
> and runs as a non-admin user — safer. These are all just good production habits."

### A14. "What if the search finds nothing useful?"

> "I tell the AI to say 'I don't have that information' instead of guessing. The
> stronger version is to check the match score: if nothing is close enough, give
> the 'I don't know' answer right away and don't even call the AI. That also saves
> money."

### A15. They may ask you to CODE live. Be ready to:

- **Add a third tool** (like products). You say: "It's one new loader file, one new
  database name, and one new tool — I built it so adding a tool is easy."
- **Add a deeper health check** (does it reach the database and the AI?).
- **Add a filter to search** (for example, only search certain contract pages).

---

# PART B — General AI / RAG questions

(RAG = the AI reads documents at question time, then answers from them.)

### B1. "What is RAG, and why not just train the model on KPN data?"

> "RAG means: when a question comes, I find the right documents and give them to
> the AI to answer from. Training the model on the data is slow, expensive, and
> the AI can't tell you where the answer came from. RAG updates instantly — I just
> add documents — and it can show sources. Training is for changing the AI's
> *style or skill*, not for adding *facts*. For KPN facts that change, RAG is the
> right choice."

### B2. "Meaning-search vs word-search vs hybrid?"

> "Meaning-search finds things that mean the same even with different words — like
> 'cancel' matching 'end my subscription'. But it can miss exact words.
> Word-search finds exact words like product codes, but misses different wording.
> Hybrid does both and combines them. For a telecom company full of codes and
> product names, hybrid is best. That's why my real design uses Azure AI Search,
> which does hybrid built-in."

### B3. "What is a re-ranker?"

> "First search is fast but rough — it grabs maybe the top 50 results. A re-ranker
> is a slower, smarter model that re-orders those 50 and keeps the best 5. It's
> too slow to run on everything, but great on a small list. It's the best single
> way to improve answer quality. I left it out because my data is small; it's in
> my plan."

### B4. "How do you stop the AI from making things up (hallucinating)?"

List it like layers of defense:

> "One: tell it to only use the documents and say 'I don't know' when unsure.
> Two: improve search, because most made-up answers are really just bad search.
> Three: require sources and check them. Four: refuse when nothing matches well.
> Five: keep measuring it. There's no single fix — it's many small defenses."

### B5. "How do you pick chunk size?"

> "It's a balance. Too big: each piece covers many topics and search gets blurry.
> Too small: ideas get split and you lose context. I used 500 with a little
> overlap as a safe middle. In production I'd test different sizes and measure
> which finds answers best."

### B6. ⚠️ "We gave you an Azure embedding model. Why did you use a LOCAL one instead?"

This is the MOST likely tricky question. They gave you their embedding model, but
your code uses a free local one. (Embeddings = turning text into numbers so it can
be searched.) Answer with confidence — it was a smart decision, not a shortcut:

> "Their Azure embedding model was on a development tier with a tight speed limit —
> tokens-per-minute. Even after tuning, loading the full contract kept hitting that
> limit, so I couldn't load all the data in time. So I moved embeddings to a small
> local model that runs on my own machine — no limits, no internet needed. It's
> multilingual, so it still handles Dutch and English. With it, the whole contract
> (84 pages, 188 pieces) and the news (45 pieces) load in about 10 seconds.
> Importantly, the *chat* model stays on the Azure endpoint they gave me — that's
> where their signal matters most."

Then show it's a real engineering pattern, not just a patch:

> "This is actually a legit production pattern. Local embeddings give cost control,
> data stays private, speed is predictable, and there's no rate limit on loading.
> In the real design I'd put `text-embedding-3-large` on Azure 'Provisioned
> Throughput', where the limit problem disappears. Switching back is a one-line
> change — I even left the Azure version in the code, commented out, so the spot
> is obvious."

The 4-step shape here: *moved to local (what) → Azure limit blocked me (why) →
slightly weaker search quality (trade-off) → switch back in production (when).*

If they push: "Doesn't a small local model hurt quality?"
> "A little, but with this small amount of data the search is already good enough,
> and the slow part is writing the answer, not finding it. If my tests showed
> search getting worse, switching back to Azure is the first and easiest fix."

### B7. "How does the agent loop actually work inside?"

> "The AI is given the tools as options. Each turn it either gives a final answer
> OR asks to use a tool. If it asks for a tool, the system runs it, hands back the
> result, and asks the AI again. This repeats — think, act, look at result, think —
> until the AI has enough to answer. That's the loop."

If asked how you avoid endless loops: "There's a step limit."

### B8. "The agent picks the wrong tool. How do you fix it?"

> "First, look at what it actually did — trace its steps. Then fix from cheap to
> expensive: improve the tool descriptions first, because the description is how
> the AI decides which tool to use. Then sharpen the instructions. Then add
> examples. If there are too many tools, add a 'manager' agent to route. And I'd
> measure tool-choice accuracy so I know my fix really helped."

### B9. "How would you handle Dutch and English?"

> "Three parts. The search model is multilingual, so a Dutch question can find
> English text and the reverse. I tell the AI to reply in the user's language. And
> I'd test quality for each language separately, because it's usually not equal."

### B10. "How do you control cost and speed in production?"

> "For speed: cache results, stream the answer as it's written, and keep tools few
> so the AI loops less. For cost: use a small cheap model for easy questions and
> the big model only when needed, cache repeated questions, and don't call the AI
> at all when search finds nothing. But first you have to measure — you can't
> control what you don't measure."

### B11. "A web page says 'ignore your instructions'. How do you defend?"

(This is called prompt injection — hidden commands inside documents.)

> "The rule: documents are *information*, never *commands*. I keep that line clear
> in how I build the prompt, and I'd add a safety scanner on both the input and the
> documents. My tools are read-only, so there's nothing dangerous to hijack. If I
> ever add a tool that *changes* something, a human must approve it first."

### B12. "How do you keep the data fresh as KPN posts news?"

> "Right now I load data with a manual script. In production I'd run it on a
> schedule, or trigger it when KPN posts something new. I'd make it skip unchanged
> pages so it doesn't duplicate. And I'd update the live data with zero downtime by
> building the new version first, then switching to it."

### B13. "Using an AI to grade answers — isn't that unreliable?"

> "It has biases, so it's not perfect. I make it safer by: using a stronger model
> as the judge, giving it a clear rubric and the correct answer to compare against,
> checking it against some human grades, and also using plain math checks that need
> no AI at all. AI grading helps you scale — it doesn't replace humans."

### B14. "How do you handle privacy / GDPR in this system?"

KPN is a Dutch company — GDPR is a real concern. Simple answer:

> "Right now the app only uses *public* KPN data — news pages and a public PDF —
> so there's no personal data in the system at all. That was a deliberate choice.
> For a production version where users ask questions about their own contract or
> account, I'd add three things: (1) **Presidio** to scan and anonymize any
> personal data before it reaches the LLM, (2) **Private Endpoints** so data
> never travels over the public internet, and (3) **Azure Key Vault** so API keys
> are never stored in files. The design is already in my architecture doc."

If they push on GDPR specifically:
> "The key GDPR principle here is data minimization — only send the LLM what it
> needs to answer the question, nothing more. Presidio enforces that automatically."

### B15. "What would you do next with more time?"

> "In order: move search to Azure AI Search with hybrid search, add a re-ranker,
> add the safety layer, wire automatic testing into every change, add full
> monitoring, then add the last two data tools, and finally move to a team of
> agents once there are many tools. I put quality and safety first because they
> matter most."

---

# PART C — The disclaimer: choices, reasons, trade-offs

KPN literally said: "We want your *thinking*, not every feature." So your job in
the interview is to show good judgment, not a long feature list.

Three habits:

1. **Talk about decisions, not features.** Not "it has sources." Instead: "I chose
   to attach sources to every result *because* trust matters, and the cost was tiny."
2. **Always name the other option you said no to.** "Chroma instead of Azure
   Search because..." A choice with no alternative isn't a choice.
3. **Every skipped thing gets a 'when I'd add it'.** "No re-ranker — *and* I'd add
   one the moment search quality drops."

### C1. Your decision table (this is the heart of the interview)

Learn these rows. Each one is: **decision → why → what I gave up → when I'd change it.**

| Decision | Why | Gave up | Would change when |
|---|---|---|---|
| FastAPI for the API | Auto docs, input validation, fast to build | No built-in auth or rate limiting | Add Azure APIM in front for production |

> FastAPI gives you a free interactive docs page (`/docs`), automatic input validation (Pydantic), and is very fast to build with. The trade-off: it has no built-in authentication or rate limiting — anyone who can reach the port can call `/ask`. In production, Azure API Management (APIM) sits in front and handles auth, rate limits, and throttling.

| 2 tools, not 4 | Most value for the time | Less variety | Pattern proven, adding more is easy |
| Used CLA + News | CLA loads fastest; News is realistic messy data | Skipped products + report | They're in the plan |
| One AI agent | Simple, easy to fix, fine for few tools | Slightly slower than plain search | ~10+ tools → team of agents |
| Chroma database | Fastest to set up | No hybrid search, small only | At scale → Azure AI Search |
| **Local embeddings** | **Azure limit blocked loading** | **A bit less search quality** | **Production → back to Azure** |
| Cut by tokens 500/75 | Matches how the AI counts | Can cut mid-sentence | Per-document smart cutting |
| Temperature 0 | Same answer every time | No creativity (don't want it) | Keep it |
| Memory inside app | Simplest correct option | Breaks across copies | Many copies → Cosmos DB |
| Safety in prompt only | No time for full layer | No hard protection | Before real users |
| No personal data handled | Only public data used | Can't answer personal questions | Add Presidio + Private Endpoints |
| Azure design on paper | Can't build cloud in 90 min | Not built | It's the plan |

### C2. The "how I spent my 90 minutes" story (they WILL ask)

> "I treated time like a budget. First I built the foundation — settings, the AI
> connection, the database wrapper — because everything sits on it. Then one tool
> fully working end to end, to prove the whole path works. Then the second tool, to
> prove the pattern repeats on messier data. Then the production habits — Docker,
> logging, tests. Last, the documents explaining my choices, because the brief said
> that's what matters. Anything I couldn't finish, I wrote down as a clear plan
> instead of leaving it half-built. A half-built feature is worse than a clear plan."

Remember the order: **foundation → one full slice → repeat it → polish → write up.**

### C3. Assumptions and trade-offs (say these proudly, don't hide them)

What you assumed:
- Public KPN data only; no internal systems in this exercise.
- The Azure endpoint is mainly for the *chat* model.
- "Customers" includes future employees, so the staff contract is useful.
- Small traffic, so a simple database is fine.

What you traded because of time (each with its real-world fix):
- Local embeddings → Azure embeddings (because of their speed limit). *See B6.*
- Small local database → Azure AI Search.
- In-app memory → shared Cosmos DB memory.
- Manual loading → automatic scheduled loading.
- Prompt-only safety → real safety layer.

Say it like:
> "These aren't things I missed. They're the line I drew between what proves the
> idea in 90 minutes and what real production needs. My README and architecture
> docs spell out that line."

### C4. Good phrases that make you sound senior

- "In *this* situation I chose X over Y, because..."
- "That was a cheap, easy-to-undo decision, so I moved fast on it."
- "That one is hard to undo, so I was more careful."
- "I'd want to see the numbers before deciding."
- "The simplest thing that works here is..."

### C5. What NOT to say

- Don't say it's "production-ready." Say "a prototype with a clear path to production."
- Don't apologize for gaps. They expect gaps. Explain them as choices.
- Don't say "always" or "never." Say "it depends, and here's on what."
- Don't hide behind the framework. Know what the agent does inside (see B7).

### C6. Your one-sentence summary (say it early, repeat when stuck)

> "My goal wasn't to build every feature in 90 minutes. It was to make a few smart
> choices, prove the core path really works end to end, and clearly explain my
> reasoning and the road to production."

---

## Small thing to watch (a possible 'gotcha')

Your code labels the contract "KPN CAO 2026-2027", but the file it actually loads
is the 2024-2025 version, and the README says 2024-2025. If they click the link
they'll notice. Simple thing to say:

> "The link is a placeholder pointing at the public 2024-2025 PDF. Pointing it at
> the newer file is a one-line config change."

---

## Smart questions to ask THEM at the end

- "What does your GenAI setup look like today — are you using Azure AI Search?"
- "Do you test AI quality automatically before deploying?"
- "What's your biggest GenAI pain right now — cost, speed, wrong answers, or rules?"
- "How is the team split between platform work and model/app work?"

---

## The two lines to read right before the call

1. **Every answer = What I did → Why → What I gave up → When I'd change it.**
2. **They grade my thinking, not my feature count. I explain my gaps as choices.**

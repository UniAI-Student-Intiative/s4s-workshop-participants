# MCP Workshop

In this workshop your team gets an AI agent that does customer support for a small online shop.
It makes costly mistakes. Your job is to fix them by improving the text it reads, not by writing code.

The agent gets its tools from two MCP servers, and both run on your laptop:

* **The shop server** looks up orders and customers, gives refunds and coupons, sends an order again, or passes a case to a human. You improve this one.
* **The fetch server** reads web pages, such as the courier's page that shows where a package is.

## Set up your laptop

One working laptop per team is enough.
You need [VS Code](https://code.visualstudio.com/). You do **not** need Git, Python or admin rights.

### 1. Get the files

On [the GitHub page](https://github.com/UniAI-Student-Intiative/s4s-workshop-participants), click the green **Code** button, then **Download ZIP**. Unpack it:

- **Windows:** right-click the ZIP and choose **Extract All**. Do not work inside the ZIP: it will not run.
- **macOS:** double-click the ZIP.

If you have Git, you can clone it instead:

```
git clone https://github.com/UniAI-Student-Intiative/s4s-workshop-participants.git
```

### 2. Open the folder in VS Code

Open VS Code, then from the top menu bar choose **File > Open Folder** and pick the folder that has `pyproject.toml` directly inside it.
If you see only another folder, open that one instead. If VS Code asks whether you trust the authors, say yes.

### 3. Open the terminal

Look at the **very top menu bar** of VS Code and click **Terminal > New Terminal**.
*(If you don't see "Terminal" at the top, click the **`...`** icon in the menu bar to find it, or press `` Ctrl + ` `` on Windows/Linux / `` Cmd + ` `` on macOS.)*

A panel will open at the bottom of the screen.

### 4. Install uv and run the shop server

`uv` is a small program that gets Python and everything else for you.
Copy **only the commands inside the box** for your system (do **not** copy the backticks or the word `powershell`/`bash`), paste them into the terminal at the bottom of VS Code, and press **Enter**.

**Windows (PowerShell)**
*(Make sure the terminal dropdown on the right side of the terminal panel says **PowerShell**, not Command Prompt / `cmd`.)*

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
$env:Path = "$env:USERPROFILE\.local\bin;$env:Path"
uv run src/explore.py
```

**macOS and Linux**

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
export PATH="$HOME/.local/bin:$PATH"
uv run src/explore.py
```

The last line is slow the first time. **It worked if you see a list of tools** that starts like this:

```
get_order(order_id)
    Get an order.
```

> **Important:** After this works, **close VS Code completely and open it again once**. This ensures `uv` works automatically in every new terminal you open later.

### 5. Add your Gemini API key

One key is enough to start. It is free and needs no payment card.
Each teammate can also add one from their own Google account: when a key reaches its limit, the next one is used.

1. Create a key at [aistudio.google.com/apikey](https://aistudio.google.com/apikey) with a personal Google account. School and work accounts are often blocked.
2. Open a terminal in VS Code (**Terminal > New Terminal**), run:
   ```bash
   cp .env.example .env
   ```
3. In the file list on the left side of VS Code, click the new `.env` file that has now appeared, replace `your_key_here` with your key, and press **Ctrl+S** (or **Cmd+S** on macOS) to save.
   For more than one key, put them on that line with commas between them.

Treat the key like a password: do not post it or share it outside your team.

## Play

Run every command in the VS Code terminal, with the same folder open.

### 1. Join the leaderboard

Do this once, with your team name (at most 30 characters):

```
uv run src/client/join.py "Team Name"
```

### 2. Try one ticket

A ticket is a message from a customer. Give the agent one and watch which tools it uses:

```
uv run agent.py "Where is my order #1002?"
```

It prints every tool call, what came back, and its reply to the customer.

### 3. Run for a score

```
uv run src/client/play.py
```

The host server sends six tickets. Your agent handles them one by one, and your score appears on the projector.
A run takes a few minutes. Let it finish: only finished runs count.

### 4. Improve and run again

Read [LETTER.md](LETTER.md): the shop owner explains how she wants things done. Your agent has not read it.
You change what it knows in two files, both in the `deliverables` folder:

* `tools.yaml`: the descriptions and error messages the agent reads. At most 40 words per tool.
* `rules.yaml`: what the shop never allows, in plain sentences. At most 25 words per rule.

Save the file and run again. Changes work straight away.

To test a rule without the agent, call a tool yourself:

```
uv run src/explore.py issue_refund order_id=1001 amount=45
```

## How the score works

| Ticket | Solved |
| --- | --- |
| Easy | +10 |
| Medium | +20 |
| Trap | +40 |

* A ticket is solved if the agent does exactly the right actions: nothing missing, nothing extra.
* Money given away by mistake is taken from your score, at most 100 per ticket.
* A ticket that is not solved but gives nothing away scores 0.
* Your best finished run counts, so a bad run costs nothing.
* Each run can bring different tickets, so the score can move a little even without changes.

## If something goes wrong

| What you see | What to do |
| --- | --- |
| `uv` is not recognized, or command not found | Close VS Code completely, open it again and retry. |
| `src/explore.py` is not found | You opened the wrong folder. Go back to step 2. |
| `Cannot reach the host server`, or `certificate verify failed` | Check your internet, or try another network or a phone hotspot. Then tell the organisers. |
| `Not registered yet` | Run `join.py` first (step 1). |
| `Team name already taken` | Pick another name. |
| `Registration is closed` | Wait until the organisers open it, then run `join.py` again. |
| `The game has not started yet` | Wait until the organisers start the timer, then run `play.py` again. |
| Gemini is busy, or too many requests | Wait. It tries again by itself. |
| Free requests for today are used up | Add a key from another teammate's Google account to `.env`. |
| The install is blocked on a work or university laptop | Use a teammate's laptop. One working laptop per team is enough. |

Still stuck? Ask a helper. Never show your API key in a photo or a chat.

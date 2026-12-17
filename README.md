# MCP Workshop

In this workshop your team gets an AI agent that does customer support for a small online shop.
It makes costly mistakes. Your job is to fix them by improving the text it reads, not by writing code.

---

## Part 1: Set up your laptop (please do this at home)

It takes a few minutes and downloads some files, so use a good internet connection.
You need [VS Code](https://code.visualstudio.com/). You do **not** need Git, Python or admin rights.

### 1. Get the files

Download the workshop ZIP from the link the organisers sent you, then unpack it:

- **Windows:** right-click the ZIP and choose **Extract All**. Do not work inside the ZIP: it will not run.
- **macOS:** double-click the ZIP.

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
Each teammate can also add one: when a key reaches its limit, the next one is used.

1. Create a key at [aistudio.google.com/apikey](https://aistudio.google.com/apikey) with a Google account.
2. Open a terminal in VS Code (**Terminal > New Terminal**), run:
   ```bash
   cp .env.example .env
   ```
3. In the file list on the left side of VS Code, click the new `.env` file that has now appeared, replace `your_key_here` with your key, and press **Ctrl+S** (or **Cmd+S** on macOS) to save.
   For more than one key, put them on that line with commas between them.

Treat the key like a password: do not post it or share it outside your team.

### 6. You're done with home setup!

If:
- `uv run src/explore.py` printed the list of tools, **and**
- your Gemini API key is saved in `.env`,

you don't need to do anything else at home. You can close VS Code and bring your laptop to the workshop.

---
## Part 2: On the day of the workshop

1. Open **VS Code**. It usually reopens the same folder automatically. If not, go to **File > Open Folder** and pick the workshop folder again (the one with `pyproject.toml`).
2. Open the terminal (**Terminal > New Terminal**).
3. **Join the live leaderboard** with your team name:
   ```powershell
   uv run src/client/join.py "Team Name"
   ```
   *(If `uv` is not recognized in the new terminal, run the quick line for your system first, then retry `join.py`:)*
   - **Windows (PowerShell):** `$env:Path = "$env:USERPROFILE\.local\bin;$env:Path"`
   - **macOS / Linux:** `export PATH="$HOME/.local/bin:$PATH"` 
    ---

## The files you edit

Only these two, both in the `deliverables` folder:

* `tools.yaml`: the descriptions and error messages the agent reads.
* `rules.yaml`: what the shop never allows, in plain sentences.

Save the file and run again. Changes work straight away.

## If something goes wrong

| What you see | What to do |
| --- | --- |
| `uv` is not recognized, or command not found | Close VS Code completely, open it again and retry. |
| `src/explore.py` is not found | You opened the wrong folder. Go back to step 2. |
| The install is blocked on a work or university laptop | Use a teammate's laptop. One working laptop per team is enough. |

Still stuck? Send the organisers a photo of the error, or come a few minutes early. Hide your API key first.

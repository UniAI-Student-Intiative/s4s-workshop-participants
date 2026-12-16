# MCP Workshop

In this workshop your team gets an AI agent that does customer support for a small online shop.
It makes costly mistakes. Your job is to fix them by improving the text it reads, not by writing code.

## Set up your laptop (please do this at home)

It takes a few minutes and downloads some files, so use a good internet connection.
You need [VS Code](https://code.visualstudio.com/). You do **not** need Git, Python or admin rights.

### 1. Get the files

Download the workshop ZIP from the link the organisers sent you, then unpack it:

* **Windows:** right-click the ZIP and choose **Extract All**. Do not work inside the ZIP: it will not run.
* **macOS:** double-click the ZIP.

### 2. Open the folder in VS Code

Choose **File > Open Folder** and pick the folder that has `pyproject.toml` directly inside it.
If you see only another folder, open that one instead. If VS Code asks whether you trust the authors, say yes.

### 3. Install uv and run the shop server

uv is a small program that gets Python and everything else for you.
Choose **Terminal > New Terminal** and paste the lines for your system.

**Windows**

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

### 4. Add your Gemini API key

One key is enough to start. It is free and needs no payment card.
Each teammate can also add one: when a key reaches its limit, the next one is used.

1. Create a key at [aistudio.google.com/apikey](https://aistudio.google.com/apikey) with a Google account.
2. In the VS Code terminal, run `cp .env.example .env`
3. Open the new `.env` file, replace `your_key_here` with your key, and save.
   For more than one key, put them on that line with commas between them.

Treat the key like a password: do not post it or share it outside your team.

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

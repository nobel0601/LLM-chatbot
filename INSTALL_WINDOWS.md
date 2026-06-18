# Installing on Windows — Beginner's Guide
# 在 Windows 上安裝與使用指南（新手版）

This guide walks you through running the **Taiwan Building Code RAG** chatbot
(建築技術規則 RAG 諮詢系統) on a Windows 10 or 11 PC, step by step.

No programming experience needed — you'll mostly download two apps and
double-click three files. Everything runs **100% on your own computer**: no API
keys, and no internet needed once it's set up.

---

## What gets installed

| Thing | What it is |
|-------|------------|
| **Python** | The language the app is written in. |
| **Ollama** | The local AI engine that runs the language model on your PC. |
| Python packages + AI models | Downloaded automatically by the scripts. |

## Before you start — checklist

- ✅ Windows 10 or 11, **64-bit**
- ✅ About **15 GB of free disk space** (the AI models are large)
- ✅ A stable internet connection (for the one-time download)
- ✅ **8 GB RAM** minimum, 16 GB recommended

> ⏱️ Total time: roughly **30–60 minutes**, almost all of it just waiting for
> downloads. You only do this once.

---

## Step 1 — Install Python

1. Go to **<https://www.python.org/downloads/windows/>**
2. Download the latest **Python 3.12** → *"Windows installer (64-bit)"*.
   (3.10–3.13 also work.)
3. Run the downloaded file.
4. ⚠️ **VERY IMPORTANT:** On the first screen, **tick the box
   "Add python.exe to PATH"** at the bottom — *then* click **Install Now**.
   If you skip this, the scripts won't be able to find Python.
5. When it finishes, click **Close**.

**Check it worked:** Press the **Windows key**, type `cmd`, open **Command
Prompt**, and type:

```
python --version
```

You should see something like `Python 3.12.x`. If you instead get an error or the
Microsoft Store pops open, re-run the installer and make sure **Add to PATH** is
ticked.

## Step 2 — Install Ollama (the AI engine)

1. Go to **<https://ollama.com/download/windows>**
2. Click **Download for Windows**, run `OllamaSetup.exe`, and click through it.
3. After installing, Ollama runs quietly in the background — you'll see a small
   **llama icon near the clock** (bottom-right of the screen).

That's all here; the scripts download the actual AI model for you in Step 4.

## Step 3 — Put the project folder on your PC

- If you got the project as a **.zip**: right-click it → **Extract All…** →
  pick a simple location such as `C:\LLM_test`.
- Open the folder until you can see the file **`1_install_windows.bat`**
  (it lives inside the `taiwan_building_code_rag` folder).

> 💡 Tip: Avoid extremely long folder paths or syncing folders like OneDrive.
> A short path such as `C:\LLM_test\taiwan_building_code_rag` avoids problems.

## Step 4 — Install the app (just double-click)

Double-click **`1_install_windows.bat`**.

- A black window opens and starts installing. It downloads **2–3 GB** of Python
  packages and then the **~4.7 GB** AI model, so it may take **10–30 minutes**.
  Let it run.
- If you see **"Windows protected your PC"** (SmartScreen): click
  **More info → Run anyway**. This warning appears for *any* downloaded script;
  you can open the `.bat` in Notepad to read exactly what it does.
- When it prints **STEP 1 COMPLETE**, this step is done.

> If it says Ollama wasn't found: finish Step 2, then **close the window and
> double-click `1_install_windows.bat` again** to download the model.

## Step 5 — Build the search database (double-click)

Double-click **`2_build_database.bat`**.

- This reads the building-code PDFs and builds the searchable database. The first
  run also downloads a **~1.3 GB** search model, so give it a few minutes.
- When it prints **STEP 2 COMPLETE**, continue.

## Step 6 — Start the app (double-click)

Double-click **`3_start_app.bat`**.

- Your web browser opens automatically at **<http://localhost:8501>**.
- Type a building-code question in Traditional Chinese, for example:
  `鋼筋混凝土的單位重量是多少？`
- The **first** answer takes a bit longer (the model warms up); after that it's
  quicker.

**To stop the app:** click the black window and press **Ctrl + C**, or just close
the window.

---

## Using it again later

Steps 1–5 are one-time. After that, to use the chatbot just **double-click
`3_start_app.bat`**. (Make sure the Ollama llama icon is showing near the clock —
it normally starts automatically with Windows.)

## Troubleshooting

**"Python was not found" / the Microsoft Store opens instead**
Python isn't on PATH. Re-run the Python installer, tick **Add python.exe to
PATH**, restart your PC, and try again.

**"Windows protected your PC" when double-clicking a `.bat`**
Normal SmartScreen warning for downloaded files. Click **More info → Run anyway**.

**The app opens but can't answer / shows a red error / says it can't connect**
The Ollama engine isn't running. Open the Start menu, launch **Ollama**, wait for
the llama icon near the clock, then ask again. To confirm the model is installed,
open Command Prompt and run `ollama list` — you should see `qwen2.5:7b` in the
list.

**"model 'qwen2.5:7b' not found"**
Open Command Prompt and run: `ollama pull qwen2.5:7b`

**The black window flashed and closed before I could read it**
Open Command Prompt, drag the `.bat` file into the window, and press Enter — now
any error stays on screen. (The scripts already `pause` at the end, so this is
rare.)

**Garbled characters in the black window**
Harmless — the chatbot in your browser still shows correct Chinese. The scripts
switch the window to UTF-8 automatically.

**"Port 8501 is already in use"**
The app is already running in another window. Close other black windows (or
restart the PC), then run `3_start_app.bat` again.

**`pip install` failed / network errors during Step 4**
Usually a flaky connection. Just run `1_install_windows.bat` again.

**Antivirus prompts about Python or Ollama**
Allow them — these are standard, widely used open-source tools.

## Updating or rebuilding

- Changed or added PDFs in `data_source\`? Re-run **`2_build_database.bat`**.
- Want a stronger (but slower) model? Run `ollama pull qwen2.5:14b`, then edit
  `config.py` and set `OLLAMA_MODEL = "qwen2.5:14b"`.

## Uninstalling

- Delete the project folder — this removes the app, the `.venv`, and the database.
- To remove the AI model too: open Command Prompt and run `ollama rm qwen2.5:7b`.
- To remove Ollama or Python entirely: **Settings → Apps → Installed apps**.

---

Want the technical details (architecture, configuration options, the test suite)?
See **[README.md](README.md)**.

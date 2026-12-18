# Nova

Nova is a voice and keyboard assistant for Windows. It opens and closes apps,
switches Chrome tabs, and answers open questions with an optional local
language model. It was built from the same offline design as a Linux sibling
project, Sherpa — nothing here was tested on a real Windows machine during
development, so every step below should be followed in order and checked as
you go, not skipped.

## 1. Clone the project

```powershell
git clone https://github.com/YOUR-USERNAME/nova.git
cd nova
```

(Use whichever URL the project actually ends up at — adjust this line once
it has a real home.)

## 2. Set up a virtual environment

Windows uses a different activation command than Linux does:

```powershell
python -m venv .venv
.venv\Scripts\activate
```

You should see `(.venv)` appear at the start of your prompt once it's active.

## 3. Install the Python packages

```powershell
pip install -r requirements.txt
```

For running the tests later, also install:

```powershell
pip install -r requirements-dev.txt
```

## 4. Download the Vosk speech model

This is what lets Nova understand speech; it's separate from text-to-speech,
which uses Windows' own built-in voices and needs no download.

```powershell
mkdir $env:LOCALAPPDATA\Nova\models
cd $env:LOCALAPPDATA\Nova\models
Invoke-WebRequest -Uri "https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip" -OutFile "vosk-model-small-en-us-0.15.zip"
Expand-Archive -Path "vosk-model-small-en-us-0.15.zip" -DestinationPath "."
del "vosk-model-small-en-us-0.15.zip"
cd -   # back to the nova project folder
```

This lands the model at `%LOCALAPPDATA%\Nova\models\vosk-model-small-en-us-0.15`,
which is where `speech.py` looks by default. If it's put somewhere else, set
the `NOVA_VOSK_MODEL` environment variable to that folder before running Nova.

**Fallback mirror**, if the main link is slow or unreachable (same
unmodified file, hosted on Hugging Face):

```powershell
Invoke-WebRequest -Uri "https://huggingface.co/grimso/vosk-models/resolve/main/vosk-model-small-en-us-0.15.zip" -OutFile "vosk-model-small-en-us-0.15.zip"
```

## 5. Confirm the test suite passes on this machine

```powershell
python -m pytest
```

This should show every test passing. These tests mock Windows-specific calls
(`subprocess`, `tasklist`), so a pass here confirms the logic is sound, not
that any particular app path is correct on this machine — that's checked in
step 8.

## 6. Pick a voice (optional)

Nova speaks using Windows' own SAPI5 voices through `pyttsx3`, so there's
nothing to download. To see what's installed and pick a different one:

```powershell
python list_voices.py
```

Set the voice you want with:

```powershell
setx NOVA_VOICE "<the voice id printed above>"
```

(open a new terminal afterwards, since `setx` only affects new sessions)

## 7. Confirm the microphone works

Test with Windows' own **Voice Recorder** app before testing Nova. If that
picks up your voice clearly, Nova's microphone code should work too. If it
doesn't, that's a Windows/hardware issue to fix first.

## 8. Try it — typed commands first, then voice

Typed commands are easiest to debug, since they need no extra setup:

```powershell
python main.py
```

Then type: `open notepad`, `close notepad`, `open chrome`.

If an app isn't found, Nova will say which environment variable to set, for
example:

```powershell
setx NOVA_MT5 "C:\Program Files\MetaTrader 5 - YourBroker\terminal64.exe"
```

(again, open a new terminal afterwards for `setx` to take effect)

Test each of the 8 apps one at a time: Notepad, cmd, Python, Chrome,
MetaTrader, KNIME, Power BI, pgAdmin — opening and closing each.

Test Chrome tabs specifically: `open gmail`, then `open gmail` again (it
should switch to the existing tab, not open a second one), then `close gmail`.

Only once typed commands all work, try voice: say "hey nova".

## 9. Things specific to this machine to watch for

- **MetaTrader's install folder** includes the broker's name, so `NOVA_MT5`
  will almost certainly need to be set manually.
- **Power BI**: if it was installed from the Microsoft Store rather than the
  standalone installer, its `.exe` has no fixed path at all — `NOVA_POWER_BI`
  must be set, and the value may need a short search (Store apps often live
  under `%LOCALAPPDATA%\Microsoft\WindowsApps\` or a package-specific folder
  under `Program Files\WindowsApps`).
- **pgAdmin's version number** is part of its install path, so confirm
  `NOVA_PGADMIN` points at the actual installed version rather than assuming
  the guessed path is right.
- **Antivirus/Windows Defender** can flag a program that starts other
  programs via `subprocess`, especially on first run. If an action silently
  fails or is very slow the first time, check for a blocked-app notification.

## Running Nova day-to-day

```powershell
python main.py
```

For voice-only use with no keyboard, `voice_only.py` can be run instead, and
set up to start automatically at login via Windows' Task Scheduler. If it's
started that way, check `nova.log` in the project folder for anything that
went wrong, since there's no console window to print to.

## Status

This is an early build: opening and closing 8 named apps, Chrome tab
control, and chat (with an optional local language model for open
questions). MetaTrader trade placement and research-to-PDF are planned but
not built yet.
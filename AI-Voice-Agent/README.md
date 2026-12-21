# What I Built

This guide covers how the AI patient works, how to run a test, and where to find the results.

I built an AI patient in Python that calls Pretty Good AI's receptionist to test how it handles requests like booking a visit, rescheduling an appointment, or asking for a prescription refill. The agent places calls through LiveKit over SIP and can only dial the assessment number, +1-805-439-8008.

Each scenario gives the patient a goal and lets it adapt to what the receptionist says. For example, in one test the patient starts with "I need to change something for next week." Once the receptionist asks for details, the patient requests Thursday morning, then switches to Friday afternoon. This tests whether the receptionist clarifies a vague request and remembers the patient's latest availability.

After each call, I use the transcript to find exchanges worth reviewing, listen to the recording to verify what the patient heard, and check the call summary to see how the call ended. I documented the issues I found in the [bug report](BUG_REPORT.md).

## Setup

1. Create the assessment test account at https://pgai.us/athena. Use fictional data and follow the assessment PDF for account setup.
2. Configure a LiveKit Cloud project with Agent Insights audio recording enabled and an outbound SIP trunk backed by a PSTN provider. Configure one verified outbound caller ID and reuse it for every test call. See [LiveKit outbound calling](https://docs.livekit.io/telephony/making-calls/outbound-calls/).
3. Use a compatible Python installation (Python 3.14.6 was used for local verification) and run the following from the project directory.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Fill in the project, trunk, and OpenAI credentials in `.env`. Keep that file local.

## Place a call

Start the worker in one terminal.

```powershell
.\.venv\Scripts\python.exe caller.py dev
```

Once the worker registers, dispatch one call from a second terminal.

```powershell
.\.venv\Scripts\python.exe run_call.py new-visit
```

Wait for each call to finish before dispatching the next. Review the first call for audio quality, pacing, and its outcome before running the remaining scenarios. Get the full scenario list with `run_call.py --help`.

The worker writes `artifacts/<room>/outcome.json` after cleanup. It includes whether the call connected, the end reason, the estimated connected duration in seconds, the hangup result, and whether each artifact was saved, missing, or had an error. A saved transcript can contain only the scenario header if no speech was captured.

The worker writes `transcript.txt` as the conversation runs and saves `audio.ogg` after the session closes when the SDK produces audio. Check that both speakers are audible and that the transcript matches the recording. Transcript timestamps start at dialing and mark when LiveKit commits each turn. Use the audio itself for evidence timestamps. Retry incomplete calls individually. Review and explicitly stage only the intended evidence in the private submission repository, since the artifacts directory is ignored by default.

## Architecture

The dispatcher requests a dedicated LiveKit room per scenario. The worker starts a voice session and connects the office via a stored SIP trunk. OpenAI transcription, a small text LLM, and TTS form separate pipeline stages. A single provider keeps credential setup simple. Scenario objectives keep the patient focused while allowing the LLM to adapt to unexpected replies. Silero VAD drives turn detection locally to avoid a network round trip for speech detection. Short replies reduce time spent talking and give the office natural openings to respond.

The worker binds audio input to the office SIP participant, waits for its greeting, and lets LiveKit handle interruptions. The patient can end a completed conversation after its goodbye plays. Office disconnects, session closure, errors, the assistant turn limit, and the three-minute deadline measured from dialing also end the job. The worker deletes the dedicated room to disconnect the phone leg and then finalizes the artifacts. The SIP request includes a maximum duration as a fallback.

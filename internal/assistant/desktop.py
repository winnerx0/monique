"""Monique's Linux desktop chat, powered by the OpenAI API."""

import json
import os
import queue
import subprocess
import threading
import tkinter as tk
from tkinter import ttk
from tkinter.scrolledtext import ScrolledText
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ENDPOINT = "https://api.openai.com/v1/responses"
MODEL = os.environ.get("OPENAI_MODEL", "").strip() or "gpt-4.1-mini"


def reply(messages):
    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("Set OPENAI_API_KEY before launching Monique.")
    payload = json.dumps({"model": MODEL, "input": messages, "store": False})
    request = Request(
        ENDPOINT,
        data=payload.encode(),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"},
    )
    try:
        with urlopen(request, timeout=120) as response:
            result = json.load(response)
        content = "\n".join(
            part["text"] if part["type"] == "output_text" else part["refusal"]
            for item in result["output"] if item["type"] == "message"
            for part in item["content"] if part["type"] in ("output_text", "refusal")
        ).strip()
    except HTTPError as error:
        messages_by_status = {
            401: "OpenAI rejected the API key. Check OPENAI_API_KEY.",
            403: "OpenAI denied access. Check your project and key permissions.",
            404: "OpenAI could not find the model. Check OPENAI_MODEL and model access.",
            429: "OpenAI rate limit or quota reached. Check usage and billing, then retry.",
        }
        raise RuntimeError(
            messages_by_status.get(error.code, f"OpenAI returned HTTP {error.code}.")
        ) from error
    except OSError as error:
        raise RuntimeError("Could not reach OpenAI. Check your connection and retry.") from error
    except (ValueError, KeyError, TypeError) as error:
        raise RuntimeError("OpenAI returned an unreadable response.") from error
    if not content:
        raise RuntimeError("OpenAI returned no text.")
    return content


def spotify_now_playing():
    try:
        player = subprocess.run(
            ["playerctl", "--player=spotify", "metadata", "--format",
             "{{status}}\t{{title}}\t{{artist}}"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=2, check=True,
        )
    except FileNotFoundError:
        return "Install playerctl for Spotify Now Playing", False
    except (OSError, subprocess.SubprocessError):
        return "Spotify is idle or closed", True

    fields = player.stdout.rstrip("\r\n").split("\t", 2)
    if len(fields) != 3 or not fields[1].strip() or fields[0] not in ("Playing", "Paused"):
        return "Spotify is idle or closed", True
    status, title, artist = fields
    track = " · ".join(" ".join(part.split()) for part in (title, artist) if part.strip())
    return (f"Paused · {track}" if status == "Paused" else track), True


class Chat:
    def __init__(self, root):
        self.root = root
        self.history = []
        self.results = queue.Queue()
        root.title("Monique")
        root.geometry("440x540")
        root.minsize(310, 340)
        self.spotify_results = queue.Queue()
        panel = ttk.Frame(root, padding=16)
        panel.pack(fill="both", expand=True)
        ttk.Label(panel, text="Monique", font=("TkDefaultFont", 18, "bold")).pack(anchor="w")
        self.status = tk.StringVar(value=f"OpenAI · {MODEL}")
        ttk.Label(panel, textvariable=self.status, wraplength=275).pack(
            anchor="w", pady=(4, 12)
        )
        spotify_panel = ttk.Frame(panel)
        spotify_panel.pack(fill="x", pady=(0, 12))
        ttk.Label(spotify_panel, text="Spotify", font=("TkDefaultFont", 10, "bold")).pack(anchor="w")
        self.spotify = tk.StringVar(value="Checking playback…")
        ttk.Label(spotify_panel, textvariable=self.spotify, wraplength=275).pack(anchor="w")
        self.transcript = ScrolledText(
            panel, wrap="word", state="disabled", padx=10, pady=10,
            font="TkDefaultFont", spacing3=4
        )
        self.transcript.tag_configure("speaker", font=("TkDefaultFont", 10, "bold"))
        self.transcript.pack(fill="both", expand=True)
        composer = ttk.Frame(panel)
        composer.pack(fill="x", pady=(12, 0))
        self.prompt = ttk.Entry(composer)
        self.prompt.pack(side="left", fill="x", expand=True)
        self.prompt.bind("<Return>", self.send)
        self.button = ttk.Button(composer, text="Send", command=self.send)
        self.button.pack(side="left", padx=(8, 0))
        self.prompt.focus_set()
        self.poll_spotify()

    def poll_spotify(self):
        def read_playback():
            self.spotify_results.put(spotify_now_playing())

        threading.Thread(target=read_playback, daemon=True).start()
        self.root.after(50, self.receive_spotify)

    def receive_spotify(self):
        try:
            label, retry = self.spotify_results.get_nowait()
        except queue.Empty:
            self.root.after(50, self.receive_spotify)
            return
        self.spotify.set(label)
        if retry:
            self.root.after(3000, self.poll_spotify)

    def append(self, speaker, text):
        self.transcript.configure(state="normal")
        self.transcript.insert("end", f"{speaker}\n", "speaker")
        self.transcript.insert("end", f"{text}\n\n")
        self.transcript.configure(state="disabled")
        self.transcript.see("end")

    def send(self, event=None):
        if self.button.instate(["disabled"]):
            return
        text = self.prompt.get().strip()
        if not text:
            return
        message = {"role": "user", "content": text}
        self.prompt.delete(0, "end")
        self.append("You", text)
        self.button.state(["disabled"])
        self.status.set("Thinking…")
        messages = [*self.history, message]

        def request():
            try:
                self.results.put((reply(messages), None))
            except RuntimeError as error:
                self.results.put((None, str(error)))

        threading.Thread(target=request, daemon=True).start()
        self.root.after(50, self.receive, message)

    def receive(self, message):
        try:
            answer, error = self.results.get_nowait()
        except queue.Empty:
            self.root.after(50, self.receive, message)
            return
        if error:
            self.status.set(error)
            if not self.prompt.get():
                self.prompt.insert(0, message["content"])
        else:
            self.history.extend([message, {"role": "assistant", "content": answer}])
            self.append("Monique", answer)
            self.status.set(f"OpenAI · {MODEL}")
        self.button.state(["!disabled"])


if __name__ == "__main__":
    root = tk.Tk()
    Chat(root)
    root.mainloop()

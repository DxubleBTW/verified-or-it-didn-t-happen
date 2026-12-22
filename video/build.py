"""Builds the walkthrough video from slides/slides.pptx: one still per slide, the speaker notes as the voice, and captions.

    uv run --no-project --python 3.12 --with python-pptx --with pyrnnoise python video/build.py

Needs Windows, PowerPoint and ffmpeg. Recordings are denoised with RNNoise. Also writes video/script.md, the text to read aloud.
The voice is the Windows speech voice unless video/voice/ holds a recording named 01, 02, ... (m4a, mp3 or wav); a
recording replaces the computer voice for that slide. video/takes.json says which parts of each recording are used, in
order, and holds its captions, written from what was said, with the time in the recording at which each one starts.
"""
import json
import re
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from pptx import Presentation
from pyrnnoise import RNNoise

HERE = Path(__file__).resolve().parent
DECK = HERE.parent / "slides" / "slides.pptx"
PAUSE = 0.35  # seconds after each sentence
TAIL = 0.7  # extra seconds at the end of each slide
LEAD = 0.25  # seconds of picture before a recording starts
LOUD = -16  # target loudness of a recording, in LUFS
DRY = 0.06  # share of the untouched recording left under the denoised one, so that pauses are quiet but not dead
LATE = 960  # samples by which RNNoise delays its output at 48 kHz

EXPORT = r"""param($deck, $out)
$had = @(Get-Process POWERPNT -ErrorAction SilentlyContinue).Count
$app = New-Object -ComObject PowerPoint.Application
$p = $app.Presentations.Open($deck, -1, 0, 0)
$p.Export($out, "PNG", 1920, 1080)
$p.Close()
if ($had -eq 0 -and $app.Presentations.Count -eq 0) { $app.Quit() }
"""
SPEAK = r"""param($list)
Add-Type -AssemblyName System.Speech
$v = New-Object System.Speech.Synthesis.SpeechSynthesizer
$v.SelectVoice("Microsoft Zira Desktop")
foreach ($row in [IO.File]::ReadAllLines($list, [Text.Encoding]::UTF8)) { $a = $row.Split("`t"); $v.SetOutputToWaveFile($a[0]); $v.Speak($a[1]) }
$v.Dispose()
"""


def run(*args):
    done = subprocess.run([str(a) for a in args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if done.returncode:
        raise RuntimeError(f"{args[0]} failed: {done.stderr[-1500:]}")


def powershell(folder, name, script, *args):
    f = folder / name
    f.write_text(script, encoding="utf-8")
    run("powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", f, *args)


def seconds(f):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)], capture_output=True, text=True)
    return float(out.stdout)


def loudness(f):
    done = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(f), "-af", "highpass=f=70,ebur128", "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", done.stderr)[-1])


def clean(source, parts, name, tmp):
    """Denoise a recording, keep only the given parts of it and bring it to the target loudness."""
    raw, voice, joined, out = (tmp / f"{name}_{x}.wav" for x in ("raw", "voice", "joined", "clean"))
    run("ffmpeg", "-y", "-i", source, "-af", f"highpass=f=70,volume={-22 - loudness(source):.1f}dB", "-ac", "1", "-ar", "48000", "-c:a", "pcm_s16le", raw)
    for _ in RNNoise(sample_rate=48000).denoise_wav(str(raw), str(voice)):
        pass
    chain = f"[0:a]volume={DRY}[d];[1:a]atrim=start_sample={LATE},asetpts=PTS-STARTPTS,volume={1 - DRY}[w];[d][w]amix=inputs=2:normalize=0,asplit={len(parts)}" + "".join(f"[s{k}]" for k in range(len(parts))) + ";"
    for k, (a, b) in enumerate(parts):
        fade_in, fade_out = (0.05 if k == 0 else 0.012), (0.1 if k == len(parts) - 1 else 0.012)
        chain += f"[s{k}]atrim={a}:{b},asetpts=PTS-STARTPTS,afade=t=in:d={fade_in},afade=t=out:st={b - a - fade_out:.3f}:d={fade_out}[p{k}];"
    chain += "".join(f"[p{k}]" for k in range(len(parts))) + f"concat=n={len(parts)}:v=0:a=1,acompressor=threshold=-24dB:ratio=2:attack=10:release=200[o]"
    run("ffmpeg", "-y", "-i", raw, "-i", voice, "-filter_complex", chain, "-map", "[o]", "-c:a", "pcm_s16le", joined)
    run("ffmpeg", "-y", "-i", joined, "-af", f"volume={LOUD - loudness(joined):.1f}dB,aresample=192000,alimiter=limit=0.7:level=false,aresample=48000", "-c:a", "pcm_s16le", out)
    return out


def played(t, parts):
    """The time in the edited recording at which second t of the original is heard."""
    before = 0.0
    for a, b in parts:
        if t < b:
            return before + max(0.0, t - a)
        before += b - a
    return before


def stamp(t):
    ms = round(t * 1000)
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"


def main():
    notes = [s.notes_slide.notes_text_frame.text for s in Presentation(DECK).slides]
    sentences = [re.split(r"(?<=[.?!])\s+(?=[A-Z])", n.strip()) for n in notes]
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        powershell(tmp, "export.ps1", EXPORT, DECK, tmp / "png")
        own = {int(f.stem) - 1: f for f in sorted((HERE / "voice").glob("[0-9][0-9].*")) if f.suffix.lower() in (".wav", ".m4a", ".mp3")}
        lines = [f"{tmp / f'{i:02}_{k:02}.wav'}\t{s}" for i, group in enumerate(sentences) if i not in own for k, s in enumerate(group)]
        if lines:
            (tmp / "lines.txt").write_text("\n".join(lines), encoding="utf-8")
            powershell(tmp, "speak.ps1", SPEAK, tmp / "lines.txt")
        takes = json.loads((HERE / "takes.json").read_text(encoding="utf-8")) if (HERE / "takes.json").exists() else {}
        with ThreadPoolExecutor(5) as pool:
            cleaned = {i: pool.submit(clean, own[i], takes[f"{i + 1:02}"]["parts"], f"{i + 1:02}", tmp) for i in own if f"{i + 1:02}" in takes}
        cleaned = {i: f.result() for i, f in cleaned.items()}
        captions, clock, jobs, lengths = [], 0.0, [], []
        for i, group in enumerate(sentences):
            take = takes.get(f"{i + 1:02}") if i in own else None
            if take:
                parts = take["parts"]
                group = [c[1] for c in take["captions"]]
                at = [played(c[0], parts) for c in take["captions"]] + [sum(b - a for a, b in parts)]
                spans = [LEAD + at[1], *(b - a for a, b in zip(at[1:], at[2:]))]
                inputs, chain = ["-i", cleaned[i]], f"[1:a]adelay={round(LEAD * 1000)}:all=1[v];"
            elif i in own:
                total = seconds(own[i])
                spans = [total * len(s) / sum(map(len, group)) for s in group]
                inputs, chain = ["-i", own[i]], "[1:a]highpass=f=70,loudnorm=I=-16:TP=-1.5:LRA=11[v];"
            else:
                files = [tmp / f"{i:02}_{k:02}.wav" for k in range(len(group))]
                with ThreadPoolExecutor(6) as pool:
                    spans = [x + PAUSE for x in pool.map(seconds, files)]
                inputs = [a for f in files for a in ("-i", f)]
                chain = "".join(f"[{k + 1}:a]apad=pad_dur={PAUSE}[a{k}];" for k in range(len(files)))
                chain += "".join(f"[a{k}]" for k in range(len(files))) + f"concat=n={len(files)}:v=0:a=1[v];"
            at = clock
            for s, d in zip(group, spans):
                captions.append((at, at + d - 0.05, s))
                at += d
            length = round((sum(spans) + TAIL) * 30) / 30
            clock += length
            lengths.append(length)
            jobs.append(["ffmpeg", "-y", "-loop", "1", "-framerate", "30", "-i", tmp / "png" / f"Slide{i + 1}.PNG", *inputs, "-filter_complex",
                         f"{chain}[v]aresample=48000,apad[a];[0:v]format=yuv420p,fade=t=in:d=0.25[p]", "-map", "[p]", "-t", f"{length:.4f}",
                         "-map_metadata", "-1", "-c:v", "libx264", "-tune", "stillimage", "-crf", "20", tmp / f"{i:02}.mp4",
                         "-map", "[a]", "-t", f"{length:.4f}", "-c:a", "pcm_s16le", "-ac", "2", tmp / f"{i:02}.wav"])
        with ThreadPoolExecutor(3) as pool:
            list(pool.map(lambda j: run(*j), jobs))
        srt = "\n".join(f"{n}\n{stamp(a)} --> {stamp(b)}\n{s}\n" for n, (a, b, s) in enumerate(captions, 1))
        script = ["# Walkthrough script", "", "One recording per slide. Name each file after its slide number: 01.m4a, 02.m4a and so on.", ""]
        titles = [next(" ".join(x.text_frame.text.split()) for x in s.shapes if x.is_placeholder and x.placeholder_format.type in (1, 3)) for s in Presentation(DECK).slides]
        for i, (title, note) in enumerate(zip(titles, notes)):
            script += [f"## {i + 1:02}. {title} (about {5 * round(lengths[i] / 5)} seconds)", "", note.strip(), ""]
        (HERE / "script.md").write_text("\n".join(script), encoding="utf-8", newline="\n")
        (HERE / "walkthrough.srt").write_text(srt, encoding="utf-8", newline="\n")
        for kind in ("mp4", "wav"):  # the sound is joined before it is encoded, because joining encoded pieces adds a small delay at each slide
            (tmp / f"{kind}.txt").write_text("".join(f"file '{i:02}.{kind}'\n" for i in range(len(notes))), encoding="utf-8")
        run("ffmpeg", "-y", "-f", "concat", "-i", tmp / "mp4.txt", "-f", "concat", "-i", tmp / "wav.txt", "-i", HERE / "walkthrough.srt", "-map", "0", "-map", "1", "-map", "2",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-c:s", "mov_text",
            "-metadata", "title=Verified or It Didn't Happen", "-metadata", "artist=Avery Lee", "-movflags", "+faststart", HERE / "walkthrough.mp4")
        print(f"{len(notes)} slides, {clock:.0f} s, own recordings: {len(own)}")


if __name__ == "__main__":
    main()

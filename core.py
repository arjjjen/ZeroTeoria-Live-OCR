"""Screen recorder: grabs frames with Pillow and pipes them to FFmpeg (libx264)."""

import os, subprocess, threading, time, wave
from pathlib import Path
from datetime import datetime


def output_root():
    """Base folder for recordings and reports; ZEROTEORIA_OUTPUT_DIR overrides ~/Videos/ZeroTeoria."""
    return Path(os.environ.get("ZEROTEORIA_OUTPUT_DIR") or Path.home() / "Videos" / "ZeroTeoria")


def even_size(rect):
    return max(2, (rect[2] - rect[0]) // 2 * 2), max(2, (rect[3] - rect[1]) // 2 * 2)


class Recorder:
    def __init__(
        self, rect_provider, folder, fps=15, mic=False, grab=None, ffmpeg=None, frame_callback=None
    ):
        self.rect_provider = rect_provider
        self.folder = Path(folder)
        self.fps = fps
        self.mic = mic
        self.grab = grab
        self.ffmpeg = ffmpeg
        self.frame_callback = frame_callback
        self.stop_event = threading.Event()
        self.ready = threading.Event()
        self.error = ""
        self.warning = ""
        self.frames = 0
        self.started = None
        self.path = None
        self.thread = None

    def start(self):
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def stop(self):
        self.stop_event.set()

    @property
    def elapsed(self):
        return max(0, time.monotonic() - self.started) if self.started else 0

    def _run(self):
        proc = None
        audio = None
        wav = None
        err = None
        video = None
        mic_path = None
        logfile = None
        try:
            from PIL import ImageGrab

            if not self.ffmpeg:
                import imageio_ffmpeg

                self.ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
            self.folder.mkdir(parents=True, exist_ok=True)
            stem = "ZeroTeoria-" + datetime.now().strftime("%Y%m%d-%H%M%S-%f")[:19]
            video = self.folder / (stem + "-video.mp4")
            mic_path = self.folder / (stem + "-mic.wav")
            final = self.folder / (stem + ".mp4")
            logfile = self.folder / (stem + "-ffmpeg.log")
            w, h = even_size(self.rect_provider())
            grab = self.grab or (lambda bbox: ImageGrab.grab(bbox=bbox, all_screens=True))
            if self.mic:
                try:
                    import sounddevice as sd

                    wav = wave.open(str(mic_path), "wb")
                    wav.setnchannels(1)
                    wav.setsampwidth(2)
                    wav.setframerate(48000)

                    def callback(indata, frames, timing, status):
                        if status:
                            self.warning = "Microfono: " + str(status)
                        wav.writeframesraw(bytes(indata))

                    audio = sd.RawInputStream(
                        samplerate=48000, channels=1, dtype="int16", callback=callback
                    )
                except Exception as e:
                    self.warning = "Microfono non disponibile: " + str(e)
                    audio = None
            err = open(logfile, "wb")
            proc = subprocess.Popen(
                [
                    self.ffmpeg,
                    "-hide_banner",
                    "-loglevel",
                    "error",
                    "-y",
                    "-f",
                    "rawvideo",
                    "-pix_fmt",
                    "rgb24",
                    "-s",
                    f"{w}x{h}",
                    "-r",
                    str(self.fps),
                    "-i",
                    "pipe:0",
                    "-an",
                    "-c:v",
                    "libx264",
                    "-preset",
                    "ultrafast",
                    "-crf",
                    "23",
                    "-pix_fmt",
                    "yuv420p",
                    "-movflags",
                    "+faststart",
                    str(video),
                ],
                stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,
                stderr=err,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            self.started = time.monotonic()
            last = None
            if audio:
                try:
                    audio.start()
                except Exception as e:
                    self.warning = "Microfono non avviato: " + str(e)
                    audio.close()
                    audio = None
            self.ready.set()
            while not self.stop_event.is_set():
                now = time.monotonic()
                target = int((now - self.started) * self.fps) + 1
                if target <= self.frames:
                    self.stop_event.wait(min(0.03, (self.frames / self.fps) - (now - self.started)))
                    continue
                if target - self.frames > self.fps * 5:
                    raise RuntimeError("Registrazione troppo lenta: video parziale salvato.")
                im = grab(self.rect_provider()).convert("RGB")
                if im.size != (w, h):
                    im = im.resize((w, h))
                if self.frame_callback:
                    try:
                        self.frame_callback(im, now - self.started)
                    except Exception as e:
                        self.warning = "Analisi: " + str(e)
                frame = im.tobytes()
                while self.frames < target - 1 and not self.stop_event.is_set():
                    proc.stdin.write(last or frame)
                    self.frames += 1
                proc.stdin.write(frame)
                self.frames += 1
                last = frame
        except Exception as e:
            self.error = str(e)
        finally:
            self.ready.set()
            if audio:
                try:
                    audio.stop()
                    audio.close()
                except Exception:
                    pass
            if wav:
                try:
                    wav.close()
                except Exception:
                    pass
            if proc:
                try:
                    proc.stdin.close()
                    code = proc.wait(timeout=45)
                except Exception:
                    proc.kill()
                    code = proc.wait()
                    self.error = self.error or "Encoder interrotto."
                if code:
                    self.error = self.error or "FFmpeg non ha completato il filmato."
            if err:
                err.close()
            if video and video.exists() and video.stat().st_size > 0:
                self.path = video
                if mic_path and mic_path.exists() and mic_path.stat().st_size > 100:
                    try:
                        result = subprocess.run(
                            [
                                self.ffmpeg,
                                "-hide_banner",
                                "-loglevel",
                                "error",
                                "-y",
                                "-i",
                                str(video),
                                "-i",
                                str(mic_path),
                                "-c:v",
                                "copy",
                                "-c:a",
                                "aac",
                                "-af",
                                "apad",
                                "-shortest",
                                "-movflags",
                                "+faststart",
                                str(final),
                            ],
                            capture_output=True,
                            timeout=120,
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                        )
                        if result.returncode == 0:
                            self.path = final
                            video.unlink()
                            mic_path.unlink()
                        else:
                            self.warning = (
                                "Audio separato: mux non riuscito; file originali conservati."
                            )
                    except Exception:
                        self.warning = "Audio separato: file originali conservati."
                elif not self.error:
                    video.rename(final)
                    self.path = final
            if logfile and logfile.exists() and not logfile.stat().st_size:
                logfile.unlink()

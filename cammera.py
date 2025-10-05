import cv2
import tkinter as tk
from tkinter import messagebox
from PIL import Image, ImageTk
import datetime
import threading
import subprocess  # This is needed for playing sound on macOS

class CameraApp:
    def __init__(self, window, window_title):
        self.window = window
        self.window.title(window_title)
        self.video_source = 0  # Default camera

        self.vid = cv2.VideoCapture(self.video_source)
        self.recording = False
        self.out = None
        self.running = False
        self.prev_frame = None
        self.motion_alarm_playing = False

        self.canvas = tk.Canvas(window, width=640, height=480)
        self.canvas.pack()

        self.btn_play = tk.Button(window, text="▶ Play", width=10, command=self.start_camera)
        self.btn_play.pack(side=tk.LEFT, padx=5, pady=10)

        self.btn_pause = tk.Button(window, text="⏸ Pause", width=10, command=self.pause_camera)
        self.btn_pause.pack(side=tk.LEFT, padx=5, pady=10)

        self.btn_record = tk.Button(window, text="⏺ Record", width=10, command=self.toggle_recording)
        self.btn_record.pack(side=tk.LEFT, padx=5, pady=10)

        self.btn_exit = tk.Button(window, text="❌ Exit", width=10, command=self.on_closing)
        self.btn_exit.pack(side=tk.LEFT, padx=5, pady=10)

        self.window.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.update()
        self.window.mainloop()

    def start_camera(self):
        if not self.running:
            self.running = True
            self.prev_frame = None  # reset for motion detection

    def pause_camera(self):
        self.running = False

    def toggle_recording(self):
        if not self.recording:
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')  # MP4 format
            filename = f"cctv_{timestamp}.mp4"
            self.out = cv2.VideoWriter(filename, fourcc, 20.0, (640, 480))
            self.recording = True
            self.btn_record.config(text="⏹ Stop")
            messagebox.showinfo("Recording", f"Recording started: {filename}")
        else:
            self.recording = False
            self.btn_record.config(text="⏺ Record")
            if self.out is not None:
                self.out.release()
                self.out = None
                messagebox.showinfo("Recording", "Recording stopped.")

    def detect_motion(self, frame):
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        gray = cv2.GaussianBlur(gray, (21, 21), 0)
        motion_detected = False

        if self.prev_frame is None:
            self.prev_frame = gray
            return frame, motion_detected

        diff = cv2.absdiff(self.prev_frame, gray)
        _, thresh = cv2.threshold(diff, 25, 255, cv2.THRESH_BINARY)
        dilated = cv2.dilate(thresh, None, iterations=2)
        contours, _ = cv2.findContours(dilated, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        for contour in contours:
            if cv2.contourArea(contour) < 2000:
                continue
            (x, y, w, h) = cv2.boundingRect(contour)
            cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 2)
            motion_detected = True

        self.prev_frame = gray
        return frame, motion_detected

    def update(self):
        ret, frame = self.vid.read()
        if ret and self.running:
            frame = cv2.resize(frame, (640, 480))

            # Motion detection
            frame, motion_detected = self.detect_motion(frame)
            if motion_detected and not self.motion_alarm_playing:
                threading.Thread(target=self.play_alarm, daemon=True).start()

            # Add timestamp BEFORE writing to video
            timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            cv2.putText(frame, timestamp, (10, 470),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)

            # Overlay REC if recording
            if self.recording:
                cv2.putText(frame, "REC", (10, 40),
                            cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 255), 3)
                if self.out:
                    self.out.write(frame)  # Now timestamp + REC will be written

            # Convert to Tkinter
            img = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            img = Image.fromarray(img)
            imgtk = ImageTk.PhotoImage(image=img)
            self.canvas.create_image(0, 0, anchor=tk.NW, image=imgtk)
            self.canvas.imgtk = imgtk

        self.window.after(15, self.update)

    def play_alarm(self):
        self.motion_alarm_playing = True
        try:
            # Play alarm.mp3 using macOS built-in afplay
            subprocess.Popen(["afplay", "alarm.mp3"])
        except Exception as e:
            print("Error playing alarm:", e)
        self.motion_alarm_playing = False

    def on_closing(self):
        if self.recording and self.out is not None:
            self.out.release()
        self.vid.release()
        self.window.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    CameraApp(root, "CCTV Camera with Motion Detection & Alarm")

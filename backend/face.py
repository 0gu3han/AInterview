import cv2
import time
import json
import numpy as np
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision


def lm_xy(face_landmarks, idx, w, h):
    lm = face_landmarks[idx]
    return int(lm.x * w), int(lm.y * h)

def draw_polyline(frame, face_landmarks, indices, w, h, closed=False):
    pts = [lm_xy(face_landmarks, i, w, h) for i in indices]
    for i in range(len(pts) - 1):
        cv2.line(frame, pts[i], pts[i+1], (0, 255, 255), 1)
    if closed and len(pts) > 2:
        cv2.line(frame, pts[-1], pts[0], (0, 255, 255), 1)

# Basit kontur indeksleri (468 landmark şemasına göre)
FACE_OVAL = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288,
             397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136,
             172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109]

LIPS_OUTER = [61, 146, 91, 181, 84, 17, 314, 405, 321, 375, 291]
LEFT_EYEBROW = [70, 63, 105, 66, 107]
RIGHT_EYEBROW = [300, 293, 334, 296, 336]

def clamp01(x):
    return max(0.0, min(1.0, x))

def smile_and_tension_scores(face_landmarks, w, h):
    # Smile proxy:
    # - mouth width: corner to corner (61-291)
    # - mouth opening: upper-lower lip center (13-14)
    x61, y61 = lm_xy(face_landmarks, 61, w, h)
    x291, y291 = lm_xy(face_landmarks, 291, w, h)
    x13, y13 = lm_xy(face_landmarks, 13, w, h)
    x14, y14 = lm_xy(face_landmarks, 14, w, h)

    mouth_width = np.hypot(x291 - x61, y291 - y61)
    mouth_open = np.hypot(x14 - x13, y14 - y13) + 1e-6

    # Ratio yüksekse genelde gülümseme ihtimali artar (ama konuşma da etkiler)
    smile_ratio = mouth_width / mouth_open

    # Skora map (çok kaba): 2.5 düşük, 4.0+ yüksek gibi
    smile = clamp01((smile_ratio - 2.5) / (4.0 - 2.5))

    # Tension proxy (öfke/sinir yerine "gerginlik"):
    # - brow inner distance (70-300) küçülürse kaşlar "yakın" (furrow) olabilir
    x70, y70 = lm_xy(face_landmarks, 70, w, h)
    x300, y300 = lm_xy(face_landmarks, 300, w, h)
    brow_inner_dist = np.hypot(x300 - x70, y300 - y70)

    # normalize için göz arası mesafe (33-263) referans
    x33, y33 = lm_xy(face_landmarks, 33, w, h)
    x263, y263 = lm_xy(face_landmarks, 263, w, h)
    eye_dist = np.hypot(x263 - x33, y263 - y33) + 1e-6

    brow_ratio = brow_inner_dist / eye_dist  # küçülürse gerginlik artabilir

    # ayrıca dudak sıkılık proxy: mouth_open çok küçükse (konuşmuyorken) + gerginlik
    tight_lips = clamp01((0.03 - (mouth_open / eye_dist)) / 0.03)  # çok kaba

    # brow_ratio: 0.9+ rahat, 0.7 altı daha "furrow" gibi
    brow_tension = clamp01((0.9 - brow_ratio) / (0.9 - 0.7))

    tension = clamp01(0.7 * brow_tension + 0.3 * tight_lips)

    return smile, tension, smile_ratio, brow_ratio

MODEL_PATH = "face_landmarker.task"     # aynı klasörde olmalı
OUTPUT_JSONL = "metrics.jsonl"

# FaceMesh indeksleri (FaceLandmarker da aynı 468 landmark şemasını döndürür)
LEFT_EYE  = [33, 160, 158, 133, 153, 144]
RIGHT_EYE = [362, 385, 387, 263, 373, 380]

EAR_THRESHOLD = 0.21     # 0.18-0.25 arası denersin
CONSEC_FRAMES = 2        # blink saymak için göz kaç frame kapalı kalsın

WINDOW_SEC = 10.0        # 10 saniyelik pencere

latest_result = None

def callback(result: vision.FaceLandmarkerResult, output_image: mp.Image, timestamp_ms: int):
    global latest_result
    latest_result = result

def euclidean(p1, p2):
    return np.linalg.norm(np.array(p1) - np.array(p2))

def eye_aspect_ratio(face_landmarks, eye_indices, w, h):
    pts = []
    for idx in eye_indices:
        lm = face_landmarks[idx]  # normalized
        pts.append((lm.x * w, lm.y * h))
    p1, p2, p3, p4, p5, p6 = pts
    A = euclidean(p2, p6)
    B = euclidean(p3, p5)
    C = euclidean(p1, p4)
    if C == 0:
        return 0.0
    return (A + B) / (2.0 * C)

class WindowStats:
    def __init__(self, window_sec: float):
        self.window_sec = window_sec
        self.reset()

    def reset(self):
        self.start_t = time.time()
        self.frames = 0
        self.face_frames = 0
        self.ear_values = []
        self.blinks = 0
        self.fps_values = []

    def elapsed(self):
        return time.time() - self.start_t

    def ready(self):
        return self.elapsed() >= self.window_sec

    def to_json(self):
        duration = max(self.elapsed(), 1e-6)
        face_present_pct = (self.face_frames / max(self.frames, 1)) * 100.0
        fps_avg = float(np.mean(self.fps_values)) if self.fps_values else 0.0

        ear_mean = float(np.mean(self.ear_values)) if self.ear_values else None

        # blink_per_min: window içindeki blink'i dakikaya ölçekle
        blinks_per_min = (self.blinks / duration) * 60.0

        # basit “coach meter” skor: sadece demo (face present + blink)
        score = 50
        if face_present_pct > 80: score += 15
        if blinks_per_min < 10: score -= 5       # çok az blink (donuk)
        if blinks_per_min > 30: score -= 15      # çok fazla blink (yorgun/stres proxy)
        score = int(max(0, min(100, score)))

        return {
            "timestamp_iso": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "window_sec": self.window_sec,
            "frames": self.frames,
            "face_present_pct": round(face_present_pct, 1),
            "fps_avg": round(fps_avg, 1),
            "ear_mean": round(ear_mean, 4) if ear_mean is not None else None,
            "blink_count_window": int(self.blinks),
            "blink_per_min": round(blinks_per_min, 1),
            "coach_meter": score,
            "notes": {
                "blink_is_proxy": "Blink rate is a rough proxy; lighting, eye dryness, fatigue can affect it."
            }
        }

def coach_label(score: int):
    if score >= 80: return "🔥 Great"
    if score >= 60: return "✅ Good"
    if score >= 40: return "🟡 Ok"
    if score >= 20: return "🟠 Needs work"
    return "🔴 Struggling"

def main():
    global latest_result

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Kamera acilamadi!")
        return

    # Tasks FaceLandmarker
    base_options = python.BaseOptions(model_asset_path=MODEL_PATH)
    options = vision.FaceLandmarkerOptions(
        base_options=base_options,
        running_mode=vision.RunningMode.LIVE_STREAM,
        num_faces=1,
        output_face_blendshapes=False,
        output_facial_transformation_matrixes=False,
        result_callback=callback,
    )
    landmarker = vision.FaceLandmarker.create_from_options(options)

    prev_time = time.time()
    fps = 0.0

    # blink state
    ear_low_frames = 0

    stats = WindowStats(WINDOW_SEC)

    # JSONL file open
    f = open(OUTPUT_JSONL, "a", encoding="utf-8")

    while True:
        ret, frame = cap.read()
        if not ret:
            print("Frame alinamadi!")
            break

        h, w = frame.shape[:2]

        # FPS
        now = time.time()
        dt = now - prev_time
        prev_time = now
        if dt > 0:
            fps = 1.0 / dt

        stats.frames += 1
        stats.fps_values.append(fps)

        # FaceLandmarker detect_async
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        timestamp_ms = int(time.time() * 1000)
        landmarker.detect_async(mp_image, timestamp_ms)

        face_detected = bool(
            latest_result and latest_result.face_landmarks and len(latest_result.face_landmarks) > 0
        )

        ear_avg = None

        if face_detected:
            stats.face_frames += 1
            face_lms = latest_result.face_landmarks[0]  # list of NormalizedLandmark
            # ---- Draw "mesh-like" contours (lightweight)
            draw_polyline(frame, face_lms, FACE_OVAL, w, h, closed=True)
            draw_polyline(frame, face_lms, LIPS_OUTER, w, h, closed=True)
            draw_polyline(frame, face_lms, LEFT_EYEBROW, w, h, closed=False)
            draw_polyline(frame, face_lms, RIGHT_EYEBROW, w, h, closed=False)

            # ---- Smile / tension scores (probabilistic)
            smile, tension, smile_ratio, brow_ratio = smile_and_tension_scores(face_lms, w, h)

            cv2.putText(frame, f"Smile likelihood: {smile*100:.0f}%", (20, 210),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255,255,255), 2)
            cv2.putText(frame, f"Tension likelihood: {tension*100:.0f}%", (20, 245),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255,255,255), 2)

            # small playful label
            if smile > 0.7:
                cv2.putText(frame, "😄 Looks like a smile", (20, 280),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255,255,255), 2)
            elif tension > 0.7:
                cv2.putText(frame, "😤 Tension high (maybe stress/focus)", (20, 280),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255,255,255), 2)
            else:
                cv2.putText(frame, "🙂 Neutral-ish", (20, 280),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255,255,255), 2)

            left_ear = eye_aspect_ratio(face_lms, LEFT_EYE, w, h)
            right_ear = eye_aspect_ratio(face_lms, RIGHT_EYE, w, h)
            ear_avg = (left_ear + right_ear) / 2.0
            stats.ear_values.append(ear_avg)

            # Blink logic
            if ear_avg < EAR_THRESHOLD:
                ear_low_frames += 1
            else:
                if ear_low_frames >= CONSEC_FRAMES:
                    stats.blinks += 1
                ear_low_frames = 0

            # debug eye points
            for idx in LEFT_EYE + RIGHT_EYE:
                lm = face_lms[idx]
                x, y = int(lm.x * w), int(lm.y * h)
                cv2.circle(frame, (x, y), 2, (0, 255, 0), -1)
        else:
            ear_low_frames = 0

        # ---------------- Overlay ----------------
        cv2.putText(frame, f"FPS: {fps:.1f}", (20, 35),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255,255,255), 2)

        cv2.putText(frame, f"Face: {'YES' if face_detected else 'NO'}", (20, 70),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255,255,255), 2)

        if ear_avg is not None:
            cv2.putText(frame, f"EAR: {ear_avg:.3f} (thr {EAR_THRESHOLD})", (20, 105),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,255,255), 2)

        # Fun / cool: Coach-o-meter + micro warnings
        # (window json'undan anlık score çıkaralım diye küçük hesap)
        tmp_json = stats.to_json()
        score = tmp_json["coach_meter"]
        label = coach_label(score)
        cv2.putText(frame, f"Coach-o-Meter: {score}/100 {label}", (20, 140),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255,255,255), 2)

        # playful nudges
        blpm = tmp_json["blink_per_min"]
        if face_detected and blpm > 30:
            cv2.putText(frame, "💧 Hydrate / relax (blink high)", (20, 175),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255,255,255), 2)
        if not face_detected:
            cv2.putText(frame, "👀 Come back to frame", (20, 175),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255,255,255), 2)

        cv2.imshow("Interview Analyzer - Tasks + Blink + Window JSON", frame)

        # window complete -> write JSONL
        if stats.ready():
            payload = stats.to_json()
            f.write(json.dumps(payload, ensure_ascii=False) + "\n")
            f.flush()
            print("WINDOW JSON:", payload)
            stats.reset()

        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break

    f.close()
    cap.release()
    cv2.destroyAllWindows()
    landmarker.close()

if __name__ == "__main__":
    main()

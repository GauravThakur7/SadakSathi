import threading
import time

try:
    import cv2  # Optional; if not present we run a no-op detector
except Exception:
    cv2 = None

# Thread-safe shared counts per approach
# Keys: 0:right, 1:down, 2:left, 3:up
# Values: dict with keys 'car','bus','truck','rickshaw','bike'
_shared_counts = {
    0: {'car': 0, 'bus': 0, 'truck': 0, 'rickshaw': 0, 'bike': 0},
    1: {'car': 0, 'bus': 0, 'truck': 0, 'rickshaw': 0, 'bike': 0},
    2: {'car': 0, 'bus': 0, 'truck': 0, 'rickshaw': 0, 'bike': 0},
    3: {'car': 0, 'bus': 0, 'truck': 0, 'rickshaw': 0, 'bike': 0},
}
_lock = threading.Lock()
_running = False


def get_counts():
    with _lock:
        # Return a deep-ish copy to avoid callers mutating internal state
        return {
            k: v.copy() for (k, v) in _shared_counts.items()
        }


def _no_op_loop(update_interval_sec: float = 0.5):
    global _running
    # Placeholder that leaves counts at zero but keeps the thread alive
    while _running:
        time.sleep(update_interval_sec)


def start_detection(source=0, rois=None, stop_lines=None):
    """
    Start a background detection thread.

    Parameters:
    - source: RTSP/url/path/int for camera; defaults to 0. If OpenCV is missing, runs a no-op.
    - rois: dict mapping approach index (0..3) to lists of polygon points defining queue zones.
    - stop_lines: optional per-approach pixel thresholds to decide 'waiting' vs 'crossed'.

    This scaffold doesn't implement actual detection yet; it preserves a stable API.
    Integrate your detector+tracker and update _shared_counts under the lock.
    """
    global _running
    if _running:
        return
    _running = True

    if cv2 is None:
        thread = threading.Thread(target=_no_op_loop, name="detector-noop", daemon=True)
        thread.start()
        return

    def _loop():
        global _running
        cap = cv2.VideoCapture(source)
        if not cap.isOpened():
            # Fallback to no-op if camera couldn't open
            _no_op_loop()
            return
        try:
            while _running:
                ok, _frame = cap.read()
                if not ok:
                    time.sleep(0.1)
                    continue
                # TODO: Run detection+tracking here and populate counts by approach
                # For now, leave zeros to avoid biasing timings
                with _lock:
                    # Keep existing zeros; replace with computed counts in real integration
                    pass
                time.sleep(0.1)
        finally:
            cap.release()

    thread = threading.Thread(target=_loop, name="detector-cv", daemon=True)
    thread.start()


def stop_detection():
    global _running
    _running = False


"""
🛡️ 樂齡防傾倒監測系統 v3.0 - 遠端監控版（公開版）
==================================================
在父母家中電腦運行，你可以遠端查看即時影像並接收 LINE 通知

功能：
- 即時影像串流（瀏覽器查看）
- AI 跌倒偵測
- LINE 通知 + 截圖
- Gemini AI 分析
- 定時截圖回報
- 設定檔儲存/載入

使用方式：
1. 安裝套件：pip install flask flask-cors opencv-python mediapipe requests --break-system-packages
2. 執行：python remote_monitor.py
3. 開啟瀏覽器：http://127.0.0.1:8085
4. 使用啟動器輸入你的 API 金鑰
5. 使用 Ngrok 穿透後可遠端存取
"""

from flask import Flask, Response, render_template_string, jsonify, request
from flask_cors import CORS
import cv2
import mediapipe as mp
import numpy as np
import threading
import time
import requests
import base64
import json
import os
import socket
from datetime import datetime

# ==================== 設定檔路徑 ====================
CONFIG_FILE = "config.json"

# 預設設定
DEFAULT_CONFIG = {
    # LINE Bot 設定（請自行填入）
    "line_token": "",
    "line_user_id": "",
    
    # Gemini AI 設定（請自行填入）
    "gemini_api_key": "",
    
    # ImgBB 設定（請自行填入）
    "imgbb_api_key": "",
    
    # 偵測參數
    "angle_threshold": 35,      # 傾斜角度閾值
    "frame_threshold": 15,      # 連續異常幀數
    "cooldown_seconds": 60,     # 通知冷卻時間（秒）
    
    # 定時回報（小時，0=關閉）
    "report_interval_hours": 1,
    
    # 伺服器設定
    "host": "0.0.0.0",         # 允許外部連線
    "port": 8085,
    
    # 攝影機
    "camera_index": 0,
}

# ==================== 載入/儲存設定 ====================
def load_config():
    """從設定檔載入設定"""
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                saved = json.load(f)
                # 合併預設值（確保新增的設定項有預設值）
                config = DEFAULT_CONFIG.copy()
                config.update(saved)
                print(f"✅ 已載入設定檔: {CONFIG_FILE}")
                return config
        except Exception as e:
            print(f"⚠️ 載入設定檔失敗: {e}")
    print("📝 使用預設設定")
    return DEFAULT_CONFIG.copy()

def save_config(config):
    """儲存設定到檔案"""
    try:
        # 只儲存 API 相關設定，不儲存系統設定
        save_data = {
            "line_token": config.get("line_token", ""),
            "line_user_id": config.get("line_user_id", ""),
            "gemini_api_key": config.get("gemini_api_key", ""),
            "imgbb_api_key": config.get("imgbb_api_key", ""),
            "angle_threshold": config.get("angle_threshold", 35),
            "frame_threshold": config.get("frame_threshold", 15),
            "cooldown_seconds": config.get("cooldown_seconds", 60),
            "report_interval_hours": config.get("report_interval_hours", 1),
        }
        with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump(save_data, f, indent=2, ensure_ascii=False)
        print(f"✅ 設定已儲存: {CONFIG_FILE}")
        return True
    except Exception as e:
        print(f"❌ 儲存設定失敗: {e}")
        return False

def get_local_ip():
    """取得本機 IP 位址"""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except:
        return "127.0.0.1"

# 載入設定
CONFIG = load_config()

app = Flask(__name__)
CORS(app)  # 允許所有跨域請求

# MediaPipe
mp_pose = mp.solutions.pose
pose = mp_pose.Pose(
    static_image_mode=False,
    model_complexity=1,
    smooth_landmarks=True,
    min_detection_confidence=0.5,
    min_tracking_confidence=0.5
)
mp_drawing = mp.solutions.drawing_utils

# 全域變數
camera = None
is_running = False
current_frame = None
current_status = {"status": "waiting", "angle": 0, "message": "等待啟動"}
abnormal_frame_count = 0
last_alert_time = 0
last_report_time = time.time()
initial_head_height = None
head_height_history = []
alert_count = 0
frame_lock = threading.Lock()

# ==================== 攝影機與偵測 ====================
def calculate_torso_angle(shoulder_mid, hip_mid):
    dx = abs(shoulder_mid[0] - hip_mid[0])
    dy = abs(shoulder_mid[1] - hip_mid[1])
    if dy < 0.001:
        return 90
    return np.degrees(np.arctan(dx / dy))

def calculate_head_height(nose_y, hip_y):
    global initial_head_height, head_height_history
    diff = hip_y - nose_y
    head_height_history.append(diff)
    if len(head_height_history) > 30:
        head_height_history.pop(0)
    if initial_head_height is None and len(head_height_history) >= 15:
        initial_head_height = sum(head_height_history[:15]) / 15
    return diff / initial_head_height if initial_head_height else 1

def process_frame(frame):
    global abnormal_frame_count, last_alert_time, current_status, alert_count
    
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    results = pose.process(rgb_frame)
    
    if not results.pose_landmarks:
        current_status = {"status": "searching", "angle": 0, "message": "🔍 搜尋中..."}
        cv2.putText(frame, "Searching...", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 2)
        return frame
    
    landmarks = results.pose_landmarks.landmark
    h, w = frame.shape[:2]
    
    ls, rs = landmarks[11], landmarks[12]
    lh, rh = landmarks[23], landmarks[24]
    nose = landmarks[0]
    
    if ls.visibility > 0.5 and rs.visibility > 0.5 and lh.visibility > 0.5 and rh.visibility > 0.5:
        shoulder_mid = ((ls.x + rs.x) / 2, (ls.y + rs.y) / 2)
        hip_mid = ((lh.x + rh.x) / 2, (lh.y + rh.y) / 2)
        
        angle = calculate_torso_angle(shoulder_mid, hip_mid)
        head_height = calculate_head_height(nose.y, hip_mid[1])
        
        # 畫骨架
        mp_drawing.draw_landmarks(frame, results.pose_landmarks, mp_pose.POSE_CONNECTIONS,
            mp_drawing.DrawingSpec(color=(0, 255, 255), thickness=2, circle_radius=3),
            mp_drawing.DrawingSpec(color=(0, 212, 255), thickness=2))
        
        # 畫軀幹中線
        sm_px = (int(shoulder_mid[0] * w), int(shoulder_mid[1] * h))
        hm_px = (int(hip_mid[0] * w), int(hip_mid[1] * h))
        
        is_abnormal = angle > CONFIG["angle_threshold"] or head_height < 0.5
        severity = "danger" if angle > CONFIG["angle_threshold"] * 1.5 or head_height < 0.5 else "warning"
        
        if is_abnormal:
            abnormal_frame_count += 1
            color = (0, 0, 255)
            
            if abnormal_frame_count >= CONFIG["frame_threshold"]:
                now = time.time()
                if now - last_alert_time > CONFIG["cooldown_seconds"]:
                    alert_count += 1
                    threading.Thread(target=trigger_alert, args=(frame.copy(), angle, severity), daemon=True).start()
                    last_alert_time = now
                current_status = {"status": "danger", "angle": angle, "message": f"🚨 危險！{angle:.1f}°"}
            else:
                pct = int(abnormal_frame_count / CONFIG["frame_threshold"] * 100)
                current_status = {"status": "warning", "angle": angle, "message": f"⚠️ 偵測中 {pct}%"}
                color = (0, 165, 255)
        else:
            abnormal_frame_count = max(0, abnormal_frame_count - 2)
            color = (0, 255, 0)
            current_status = {"status": "normal", "angle": angle, "message": f"😊 正常 {angle:.1f}°"}
        
        cv2.line(frame, sm_px, hm_px, color, 6)
        cv2.putText(frame, f"Angle: {angle:.1f}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2)
        cv2.putText(frame, f"Head: {head_height:.2f}", (10, 70), cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2)
    
    return frame

def camera_thread():
    global current_frame, is_running, camera, last_report_time
    
    camera = cv2.VideoCapture(CONFIG["camera_index"])
    camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    
    if not camera.isOpened():
        print("❌ 無法開啟攝影機！")
        return
    
    print("✅ 攝影機已啟動")
    is_running = True
    
    while is_running:
        ret, frame = camera.read()
        if ret:
            frame = cv2.flip(frame, 1)
            processed = process_frame(frame)
            with frame_lock:
                current_frame = processed.copy()
            
            # 定時回報
            if CONFIG["report_interval_hours"] > 0:
                if time.time() - last_report_time > CONFIG["report_interval_hours"] * 3600:
                    threading.Thread(target=send_scheduled_report, args=(frame.copy(),), daemon=True).start()
                    last_report_time = time.time()
        
        time.sleep(0.03)
    
    camera.release()

def generate_frames():
    while True:
        with frame_lock:
            if current_frame is not None:
                ret, buffer = cv2.imencode('.jpg', current_frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
                if ret:
                    yield (b'--frame\r\nContent-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
        time.sleep(0.05)

# ==================== 通知功能 ====================
def upload_to_imgbb(frame):
    if not CONFIG["imgbb_api_key"]:
        print("⚠️ ImgBB API 未設定")
        return None
    try:
        _, buffer = cv2.imencode('.jpg', frame)
        b64 = base64.b64encode(buffer).decode('utf-8')
        r = requests.post(f"https://api.imgbb.com/1/upload?key={CONFIG['imgbb_api_key']}", data={"image": b64}, timeout=30)
        if r.status_code == 200:
            return r.json()["data"]["url"]
    except Exception as e:
        print(f"❌ ImgBB 上傳失敗: {e}")
    return None

def analyze_with_gemini(frame):
    if not CONFIG["gemini_api_key"]:
        return "（Gemini API 未設定）"
    try:
        _, buffer = cv2.imencode('.jpg', frame)
        b64 = base64.b64encode(buffer).decode('utf-8')
        r = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash-exp:generateContent?key={CONFIG['gemini_api_key']}",
            json={"contents": [{"parts": [
                {"inline_data": {"mime_type": "image/jpeg", "data": b64}},
                {"text": "請用繁體中文簡短描述這張圖片中人物的姿態和狀況（30字內），判斷是否正常站立或可能跌倒。"}
            ]}]},
            timeout=30
        )
        if r.status_code == 200:
            return r.json()["candidates"][0]["content"]["parts"][0]["text"]
    except Exception as e:
        print(f"❌ Gemini 分析失敗: {e}")
    return "（分析失敗）"

def send_line_message(messages):
    if not CONFIG["line_token"] or not CONFIG["line_user_id"]:
        print("⚠️ LINE 設定未完成")
        return False
    try:
        r = requests.post("https://api.line.me/v2/bot/message/push",
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {CONFIG['line_token']}"},
            json={"to": CONFIG["line_user_id"], "messages": messages},
            timeout=30
        )
        if r.status_code == 200:
            print("✅ LINE 通知已發送")
            return True
        else:
            print(f"❌ LINE 發送失敗: {r.status_code}")
    except Exception as e:
        print(f"❌ LINE 錯誤: {e}")
    return False

def trigger_alert(frame, angle, severity):
    print(f"🚨 觸發警報！角度: {angle:.1f}°, 程度: {severity}")
    now = datetime.now().strftime("%Y/%m/%d %H:%M:%S")
    
    messages = []
    
    # 上傳截圖
    img_url = upload_to_imgbb(frame)
    if img_url:
        messages.append({"type": "image", "originalContentUrl": img_url, "previewImageUrl": img_url})
    
    # 文字訊息
    severity_text = "🚨 嚴重" if severity == "danger" else "⚠️ 中度"
    messages.append({
        "type": "text",
        "text": f"🚨 跌倒警示！\n\n⏰ {now}\n📐 傾斜角度: {angle:.1f}°\n⚡ 程度: {severity_text}\n\n請立即確認長輩安全！\n\n🛡️ 樂齡防傾倒系統"
    })
    
    send_line_message(messages)

def send_scheduled_report(frame):
    print("📸 發送定時回報...")
    now = datetime.now().strftime("%Y/%m/%d %H:%M:%S")
    
    messages = []
    
    # 上傳截圖
    img_url = upload_to_imgbb(frame)
    if img_url:
        messages.append({"type": "image", "originalContentUrl": img_url, "previewImageUrl": img_url})
    
    # Gemini 分析
    analysis = analyze_with_gemini(frame)
    
    messages.append({
        "type": "text",
        "text": f"📸 定時現況回報\n\n⏰ {now}\n\n🤖 AI 分析：\n{analysis}\n\n🛡️ 樂齡防傾倒系統"
    })
    
    send_line_message(messages)

# ==================== 網頁介面 ====================
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="zh-TW">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>🛡️ 樂齡守護 - 遠端監控</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: -apple-system, sans-serif; background: #0a0a1a; color: white; min-height: 100vh; }
        .container { max-width: 800px; margin: 0 auto; padding: 20px; }
        h1 { text-align: center; background: linear-gradient(135deg, #00d4ff, #7b2cbf); -webkit-background-clip: text; -webkit-text-fill-color: transparent; font-size: 28px; margin-bottom: 10px; }
        .subtitle { text-align: center; color: #888; margin-bottom: 20px; }
        .video-container { position: relative; background: #12122a; border-radius: 20px; overflow: hidden; box-shadow: 0 0 40px rgba(0, 212, 255, 0.2); }
        .video-container img { width: 100%; display: block; }
        .status-bar { display: flex; justify-content: space-between; padding: 15px; background: rgba(0,0,0,0.5); }
        .status { padding: 8px 16px; border-radius: 20px; font-weight: bold; }
        .status.normal { background: #00ff88; color: #000; }
        .status.warning { background: #ffcc00; color: #000; }
        .status.danger { background: #ff3366; color: #fff; animation: pulse 0.5s infinite; }
        .status.searching { background: #00d4ff; color: #000; }
        @keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.5; } }
        .info-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 15px; margin-top: 20px; }
        .info-card { background: #12122a; border-radius: 15px; padding: 20px; text-align: center; }
        .info-value { font-size: 32px; font-weight: bold; color: #00d4ff; }
        .info-label { font-size: 12px; color: #888; margin-top: 5px; }
        .btn { width: 100%; padding: 15px; border: none; border-radius: 12px; font-size: 16px; font-weight: bold; cursor: pointer; margin-top: 15px; }
        .btn-primary { background: linear-gradient(135deg, #00d4ff, #0099cc); color: white; }
        .btn-danger { background: linear-gradient(135deg, #ff3366, #cc0033); color: white; }
        .config-info { background: #12122a; border-radius: 15px; padding: 20px; margin-top: 20px; font-size: 14px; }
        .config-info h3 { color: #00d4ff; margin-bottom: 10px; }
        .config-item { display: flex; justify-content: space-between; padding: 8px 0; border-bottom: 1px solid #222; }
    </style>
</head>
<body>
    <div class="container">
        <h1>🛡️ 樂齡守護</h1>
        <p class="subtitle">遠端監控系統 v3.0</p>
        
        <div class="video-container">
            <img src="/video_feed" alt="即時影像">
            <div class="status-bar">
                <span class="status" id="statusBadge">連線中...</span>
                <span style="color: #888;" id="timeDisplay">--:--:--</span>
            </div>
        </div>
        
        <div class="info-grid">
            <div class="info-card">
                <div class="info-value" id="angleValue">--°</div>
                <div class="info-label">傾斜角度</div>
            </div>
            <div class="info-card">
                <div class="info-value" id="alertCount">0</div>
                <div class="info-label">今日警示</div>
            </div>
            <div class="info-card">
                <div class="info-value" id="uptime">--</div>
                <div class="info-label">運行時間</div>
            </div>
        </div>
        
        <button class="btn btn-primary" onclick="sendTestReport()">📸 立即回報</button>
        <button class="btn btn-danger" onclick="sendTestAlert()">🧪 測試警報</button>
        
        <div class="config-info">
            <h3>⚙️ 系統設定</h3>
            <div class="config-item"><span>角度閾值</span><span>{{ angle_threshold }}°</span></div>
            <div class="config-item"><span>通知冷卻</span><span>{{ cooldown }}秒</span></div>
            <div class="config-item"><span>定時回報</span><span>每{{ report_interval }}小時</span></div>
            <div class="config-item"><span>LINE 通知</span><span id="lineStatus">檢查中...</span></div>
            <div class="config-item"><span>Gemini AI</span><span id="geminiStatus">檢查中...</span></div>
            <div class="config-item"><span>ImgBB 截圖</span><span id="imgbbStatus">檢查中...</span></div>
        </div>
        
        <div class="config-info" style="margin-top: 15px;">
            <h3>🌐 連線資訊</h3>
            <div class="config-item"><span>本機</span><span>http://127.0.0.1:{{ port }}</span></div>
            <div class="config-item"><span>區網</span><span>http://{{ local_ip }}:{{ port }}</span></div>
        </div>
    </div>
    
    <script>
        const startTime = Date.now();
        
        function updateStatus() {
            fetch('/api/status')
                .then(r => r.json())
                .then(data => {
                    const badge = document.getElementById('statusBadge');
                    badge.textContent = data.message;
                    badge.className = 'status ' + data.status;
                    document.getElementById('angleValue').textContent = data.angle.toFixed(1) + '°';
                    document.getElementById('alertCount').textContent = data.alert_count;
                    
                    document.getElementById('lineStatus').textContent = data.line_ok ? '✅ 已設定' : '❌ 未設定';
                    document.getElementById('geminiStatus').textContent = data.gemini_ok ? '✅ 已設定' : '❌ 未設定';
                    document.getElementById('imgbbStatus').textContent = data.imgbb_ok ? '✅ 已設定' : '❌ 未設定';
                });
        }
        
        function updateTime() {
            const now = new Date();
            document.getElementById('timeDisplay').textContent = now.toLocaleTimeString('zh-TW');
            
            const elapsed = Math.floor((Date.now() - startTime) / 1000);
            const h = Math.floor(elapsed / 3600);
            const m = Math.floor((elapsed % 3600) / 60);
            document.getElementById('uptime').textContent = h + '時' + m + '分';
        }
        
        function sendTestReport() {
            fetch('/api/report').then(r => r.json()).then(d => alert(d.message));
        }
        
        function sendTestAlert() {
            fetch('/api/test_alert').then(r => r.json()).then(d => alert(d.message));
        }
        
        setInterval(updateStatus, 1000);
        setInterval(updateTime, 1000);
        updateStatus();
        updateTime();
    </script>
</body>
</html>
"""

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE,
        angle_threshold=CONFIG["angle_threshold"],
        cooldown=CONFIG["cooldown_seconds"],
        report_interval=CONFIG["report_interval_hours"] or "關閉",
        port=CONFIG["port"],
        local_ip=get_local_ip()
    )

@app.route('/video_feed')
def video_feed():
    return Response(generate_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/api/status')
def api_status():
    return jsonify({
        **current_status,
        "alert_count": alert_count,
        "line_ok": bool(CONFIG["line_token"] and CONFIG["line_user_id"]),
        "gemini_ok": bool(CONFIG["gemini_api_key"]),
        "imgbb_ok": bool(CONFIG["imgbb_api_key"])
    })

@app.route('/api/config', methods=['GET'])
def api_get_config():
    """取得設定（隱藏敏感資訊）"""
    return jsonify({
        "line_token_set": bool(CONFIG["line_token"]),
        "line_user_id_set": bool(CONFIG["line_user_id"]),
        "gemini_api_key_set": bool(CONFIG["gemini_api_key"]),
        "imgbb_api_key_set": bool(CONFIG["imgbb_api_key"]),
        "angle_threshold": CONFIG["angle_threshold"],
        "frame_threshold": CONFIG["frame_threshold"],
        "cooldown_seconds": CONFIG["cooldown_seconds"],
        "report_interval_hours": CONFIG["report_interval_hours"],
    })

@app.route('/api/config', methods=['POST'])
def api_set_config():
    """更新設定"""
    global CONFIG
    try:
        data = request.json
        
        # 更新 API 金鑰（只在有提供時更新）
        if data.get("line_token"):
            CONFIG["line_token"] = data["line_token"]
        if data.get("line_user_id"):
            CONFIG["line_user_id"] = data["line_user_id"]
        if data.get("gemini_api_key"):
            CONFIG["gemini_api_key"] = data["gemini_api_key"]
        if data.get("imgbb_api_key"):
            CONFIG["imgbb_api_key"] = data["imgbb_api_key"]
        
        # 更新偵測參數
        if "angle_threshold" in data:
            CONFIG["angle_threshold"] = int(data["angle_threshold"])
        if "frame_threshold" in data:
            CONFIG["frame_threshold"] = int(data["frame_threshold"])
        if "cooldown_seconds" in data:
            CONFIG["cooldown_seconds"] = int(data["cooldown_seconds"])
        if "report_interval_hours" in data:
            CONFIG["report_interval_hours"] = int(data["report_interval_hours"])
        
        # 儲存設定
        if save_config(CONFIG):
            return jsonify({"status": "ok", "message": "✅ 設定已儲存！"})
        else:
            return jsonify({"status": "error", "message": "⚠️ 設定已更新但儲存失敗"})
    except Exception as e:
        return jsonify({"status": "error", "message": f"❌ 錯誤: {str(e)}"})

@app.route('/api/config/clear', methods=['POST'])
def api_clear_config():
    """清除所有 API 設定"""
    global CONFIG
    CONFIG["line_token"] = ""
    CONFIG["line_user_id"] = ""
    CONFIG["gemini_api_key"] = ""
    CONFIG["imgbb_api_key"] = ""
    
    # 刪除設定檔
    if os.path.exists(CONFIG_FILE):
        os.remove(CONFIG_FILE)
        
    return jsonify({"status": "ok", "message": "✅ 設定已清除！"})

@app.route('/api/report')
def api_report():
    with frame_lock:
        if current_frame is not None:
            threading.Thread(target=send_scheduled_report, args=(current_frame.copy(),), daemon=True).start()
            return jsonify({"status": "ok", "message": "📸 回報已發送！"})
    return jsonify({"status": "error", "message": "❌ 無法擷取畫面"})

@app.route('/api/test_alert')
def api_test_alert():
    with frame_lock:
        if current_frame is not None:
            threading.Thread(target=trigger_alert, args=(current_frame.copy(), 99.9, "danger"), daemon=True).start()
            return jsonify({"status": "ok", "message": "🚨 測試警報已發送！"})
    return jsonify({"status": "error", "message": "❌ 無法擷取畫面"})

# ==================== 啟動 ====================
if __name__ == "__main__":
    local_ip = get_local_ip()
    
    print("=" * 50)
    print("🛡️ 樂齡防傾倒監測系統 v3.0 - 遠端監控版")
    print("=" * 50)
    print(f"📡 本機位址: http://127.0.0.1:{CONFIG['port']}")
    print(f"🌐 區網位址: http://{local_ip}:{CONFIG['port']}")
    print("=" * 50)
    print("💡 使用 Ngrok 可取得公網連結:")
    print(f"   ngrok http {CONFIG['port']}")
    print("=" * 50)
    
    # 檢查 API 設定狀態
    print("\n📋 API 設定狀態:")
    print(f"   LINE Token:  {'✅' if CONFIG['line_token'] else '❌'}")
    print(f"   LINE UserID: {'✅' if CONFIG['line_user_id'] else '❌'}")
    print(f"   Gemini API:  {'✅' if CONFIG['gemini_api_key'] else '❌'}")
    print(f"   ImgBB API:   {'✅' if CONFIG['imgbb_api_key'] else '❌'}")
    print("")
    
    # 啟動攝影機執行緒
    cam_thread = threading.Thread(target=camera_thread, daemon=True)
    cam_thread.start()
    
    # 啟動 Flask
    app.run(host=CONFIG["host"], port=CONFIG["port"], threaded=True, debug=False)

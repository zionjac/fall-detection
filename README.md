# 🛡️ 樂齡守護 - 防傾倒監測系統 v3.0 by SoneWang

![Version](https://img.shields.io/badge/Version-3.0-blue)
![License](https://img.shields.io/badge/License-MIT-green)
![Python](https://img.shields.io/badge/Python-3.8+-yellow)

一套使用 AI 姿態偵測的長者防跌倒系統，支援本機監測與遠端監控功能。

## ✨ 功能特色

- 🎯 **AI 姿態偵測** - 使用 MediaPipe 即時分析人體姿態
- 📐 **傾斜角度監測** - 偵測軀幹傾斜角度，預警跌倒風險
- 📱 **LINE 即時通知** - 發生異常立即推送通知到手機
- 🤖 **Gemini AI 分析** - 使用 AI 分析現場狀況
- 📸 **定時截圖回報** - 定時發送現況報告
- 🌐 **區網連線** - 同一網路內的手機可直接連線

## 📁 檔案說明

| 檔案 | 說明 |
|------|------|
| `remote_monitor.py` | Python 伺服器（核心程式） |
| `FallDetect_Launcher.bat` | 圖形化啟動器 |
| `start.bat` | 簡易啟動器 |
| `app.html` | 手機 APP（可部署到 GitHub Pages） |
| `index.html` | 本機監測版 |
| `remote_client.html` | 獨立遠端客戶端 |
| `config.json` | 設定檔（自動產生） |

## 🚀 快速開始

### 1️⃣ 安裝環境

```bash
# 安裝 Python 套件
pip install flask flask-cors opencv-python mediapipe requests --break-system-packages
```

### 2️⃣ 取得 API 金鑰

你需要取得以下 API 金鑰：

| API | 用途 | 取得網址 |
|-----|------|----------|
| LINE Channel Access Token | 發送 LINE 通知 | [LINE Developers](https://developers.line.biz/console/) |
| LINE User ID | 接收通知的用戶 | LINE Developers Bot 設定 |
| Gemini API Key | AI 影像分析 | [Google AI Studio](https://aistudio.google.com/apikey) |
| ImgBB API Key | 截圖上傳 | [ImgBB API](https://api.imgbb.com/) |

### 3️⃣ 啟動系統

1. 雙擊 `FallDetect_Launcher.bat`
2. 切換到 **API Settings** 分頁
3. 輸入你的 API 金鑰
4. 點擊 **Save**
5. 切換回 **Control** 分頁
6. 點擊 **START** 啟動服務

### 4️⃣ 連線使用

**本機使用：**
- 開啟瀏覽器：`http://127.0.0.1:8085`

**區網使用（手機連線）：**
1. 確認手機與電腦在同一 WiFi
2. 查看啟動器顯示的 LAN URL（如 `http://192.168.x.x:8085`）
3. 手機瀏覽器輸入該網址

## 📱 手機 APP 部署

將以下檔案上傳到 GitHub Pages：

- `app.html`
- `index.html`
- `remote_client.html`

然後用手機瀏覽器開啟：
```
https://你的帳號.github.io/你的專案/app.html
```

## ⚙️ 偵測參數

| 參數 | 預設值 | 說明 |
|------|--------|------|
| 角度閾值 | 35° | 超過此角度視為異常 |
| 連續幀數 | 15 幀 | 連續異常幀數才觸發警報 |
| 冷卻時間 | 60 秒 | 兩次警報的最小間隔 |
| 回報間隔 | 1 小時 | 定時截圖回報間隔 |
| 伺服器 Port | 8085 | 可自訂 |

## 🔧 設定檔

設定會自動儲存到 `config.json`：

```json
{
  "line_token": "your_token_here",
  "line_user_id": "your_user_id_here",
  "gemini_api_key": "your_api_key_here",
  "imgbb_api_key": "your_api_key_here",
  "port": 8085,
  "angle_threshold": 35,
  "frame_threshold": 15,
  "cooldown_seconds": 60,
  "report_interval_hours": 1
}
```

## 📊 API 端點

| 端點 | 方法 | 說明 |
|------|------|------|
| `/` | GET | 監控網頁 |
| `/video_feed` | GET | 即時影像串流 |
| `/api/status` | GET | 系統狀態 |
| `/api/config` | GET | 取得設定 |
| `/api/config` | POST | 更新設定 |
| `/api/config/clear` | POST | 清除設定 |
| `/api/report` | GET | 發送回報 |
| `/api/test_alert` | GET | 測試警報 |

## 🔒 安全注意事項

- ⚠️ **不要將你的 API 金鑰上傳到公開的 GitHub**
- ⚠️ `config.json` 應加入 `.gitignore`
- ⚠️ 建議在安全的網路環境使用

## 📝 .gitignore 建議

```gitignore
config.json
*.pyc
__pycache__/
```

## 🛠️ 疑難排解

### 攝影機無法開啟
- 確認沒有其他程式佔用攝影機
- 嘗試修改 `camera_index` (0, 1, 2...)

### LINE 通知失敗
- 確認 Channel Access Token 正確
- 確認 User ID 正確（以 U 開頭）
- 確認 Bot 已加入好友

### 手機無法連線
- 確認手機與電腦在同一 WiFi 網路
- 確認 Port 沒有被防火牆阻擋
- 嘗試暫時關閉 Windows 防火牆測試

## 📄 授權

MIT License

## 👨‍💻 作者

Made By Sone Wang - 2025 1208

---

🛡️ **守護長者安全，讓關懷無距離**

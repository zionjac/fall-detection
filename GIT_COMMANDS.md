# 🛡️ 樂齡守護系統 - Git 上傳指令

## 📋 完整指令（複製貼上即可）

### 方法一：新建 Repository(極度推薦)

```bash
# 1. 進入專案資料夾
cd fall-detection-public

# 2. 初始化 Git
git init

# 3. 設定使用者資訊（如果還沒設定過）(你的Github帳號與登入的電郵)
git config user.name "你的名字"
git config user.email "你的email@example.com"

# 4. 加入所有檔案
git add .

# 5. 建立第一次 commit
git commit -m "🛡️ 樂齡守護系統 v3.0 公開版"

# 6. 建立 main 分支
git branch -M main

# 7. 連結到 GitHub（請先在 GitHub 建立新的 Repository）
git remote add origin https://github.com/你的帳號/fall-detection.git

# 8. 推送到 GitHub
git push -u origin main
```

---

### 方法二：覆蓋現有 Repository

```bash
# 1. 進入專案資料夾
cd fall-detection-public

# 2. 初始化 Git
git init

# 3. 加入所有檔案
git add .

# 4. 建立 commit
git commit -m "🛡️ 樂齡守護系統 v3.0 公開版 - 完全重構"

# 5. 建立 main 分支
git branch -M main

# 6. 連結到現有 GitHub Repository
git remote add origin https://github.com/你的帳號/fall-detection.git

# 7. 強制推送（覆蓋遠端所有內容）
git push -u origin main --force
```

---

### 方法三：更新現有 Repository（保留歷史）

```bash
# 1. Clone 現有 Repository
git clone https://github.com/你的帳號/fall-detection.git
cd fall-detection

# 2. 刪除舊檔案（保留 .git 資料夾）
rm -rf *.py *.html *.bat *.md

# 3. 複製新檔案進來
# （手動複製 fall-detection-public 內的所有檔案到這裡）

# 4. 加入所有變更
git add .

# 5. 建立 commit
git commit -m "🛡️ v3.0 公開版 - 移除機敏資料、新增圖形化啟動器"

# 6. 推送
git push origin main
```

---

## 📁 確認上傳的檔案

```
fall-detection-public/
├── FallDetect_Launcher.bat   ← 圖形化啟動器（雙擊執行）
├── launcher.py               ← GUI 主程式
├── remote_monitor.py         ← Python 伺服器
├── start.bat                 ← 簡易啟動器
├── app.html                  ← 手機 APP
├── index.html                ← 本機監測版
├── remote_client.html        ← 遠端客戶端
├── README.md                 ← 說明文件
└── .gitignore                ← Git 忽略檔（會自動忽略 config.json）
```

---

## ⚠️ 上傳前確認清單

| 確認項目 | 狀態 |
|----------|------|
| ❌ 不包含 config.json | ✅ |
| ❌ 不包含 ngrok.exe | ✅ |
| ❌ 不包含任何 API Key | ✅ |
| ❌ 不包含 LINE User ID | ✅ |
| ❌ 不包含個人 IP | ✅ |
| ✅ 包含 .gitignore | ✅ |

---

## 🌐 GitHub Pages 設定（手機 APP）

上傳後，到 GitHub Repository：

1. **Settings** → **Pages**
2. **Source** 選擇 `main` 分支
3. **Save**
4. 等待幾分鐘後，手機可用以下網址：

```
https://你的帳號.github.io/fall-detection/app.html
```

---

## 🔒 重要提醒

```diff
- 絕對不要上傳 config.json！
- 這個檔案包含你的 API 金鑰
- .gitignore 已設定會自動忽略此檔案
```

如果不小心上傳了 config.json，請立即：
1. 重新產生所有 API 金鑰
2. 從 GitHub 刪除該檔案
3. 清除 Git 歷史紀錄

# Car Music Manager — Windows 桌面版

GUI 使用原本的兩階段 FFmpeg 處理和音檔驗證核心，提供繁體中文介面，不覆蓋原始檔。

## 最簡單的使用方式

1. 到 GitHub **Actions → Windows desktop GUI**，開啟成功的工作流程。
2. 從 **Artifacts** 下載 `CarMusicManager-Windows`。
3. **將 ZIP 完整解壓縮**，不要只移動 EXE。
4. 雙擊 `CarMusicManager.exe`，不必輸入命令。

此為免安裝資料夾版；FFmpeg 和 ffprobe 放在同一發行包的 `ffmpeg` 子資料夾。請保留其餘檔案。Windows SmartScreen 可能會提示未簽章，請自行確認檔案來自你的 GitHub 儲存庫。

## 轉換音檔

- 點「加入音檔」或「加入資料夾」。
- 選擇輸出資料夾，例如車用 USB、電腦音樂資料夾，或已同步的 Google Drive 資料夾。
- 點「開始轉換」，完成的 MP3 會採用 256 kbps CBR、44.1 kHz stereo、-16 LUFS 音量設定。
- 點「驗證音檔」可以測試原始或已轉換音檔是否能完整解碼。
- 選「匯出報告」可將最近一次處理結果儲存為 CSV 或 JSON。

同名輸出檔預設略過，不覆蓋既有 MP3。GUI 不修改、刪除或搬移輸入檔。

## 網址查詢

「網址資訊查詢」分頁可預覽 YouTube 影片／播放清單的標題、頻道與時長，僅讀取資訊而不下載影音。請使用已合法取得的音檔進行轉換。原本的 CLI 工作流程沒有被移除。

## 直接從原始碼開啟（備用）

若未使用 Actions 的發行包：安裝 Python 3.11 以上及 FFmpeg，首次雙擊 `SETUP_GUI.cmd`，之後雙擊 `START_GUI.cmd`。只需設定一次。

## FFmpeg

Windows 發行包內的 FFmpeg 工具由 Gyan 的 essentials build 提供，授權及專案資訊見 `ffmpeg` 子資料夾和
https://www.gyan.dev/ffmpeg/builds/ ；FFmpeg 原始碼：https://ffmpeg.org/download.html 。

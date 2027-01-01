# Car Music Manager 1.1 — Windows 桌面版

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

## 授權音檔下載

若創作者提供了你有權下載及轉換的 HTTPS 音檔直連：

1. 選「授權音檔下載」分頁，貼上直接指向 MP3/M4A/AAC/FLAC/WAV/OGG 檔案的網址。
2. 選擇原檔與 MP3 的儲存位置，確認授權。
3. 點「下載並轉換 MP3」；也可以選「只下載並加入清單」。

YouTube 影片頁面（包括 youtu.be、YouTube 串流網域）不屬於音檔直連，程式不從這些網址擷取影音。
下載前驗證 URL、檔案類型及大小，完全解碼確認音檔可用後才保存；既有檔案不覆蓋。
每檔上限 1 GiB；未完成、非音檔、無法解碼的下載不會發布為有效音檔。
音檔下載來源資料夾與 MP3 輸出資料夾分開，選擇的路徑會保存在使用者本機設定中，不儲存音檔網址。

## 新版

右上方「新版下載頁」會開啟 GitHub 的 Windows 打包流程。下載新的成功發行包並解壓縮即可使用，仍不是自動替換 EXE 的更新機制。設定保存在本機使用者的 CarMusicManager 設定目錄，不受解壓縮位置影響。

## 直接從原始碼開啟（備用）

若未使用 Actions 的發行包：安裝 Python 3.11 以上及 FFmpeg，首次雙擊 `SETUP_GUI.cmd`，之後雙擊 `START_GUI.cmd`。只需設定一次。

## FFmpeg

Windows 發行包內的 FFmpeg 工具由 Gyan 的 essentials build 提供，授權及專案資訊見 `ffmpeg` 子資料夾和
https://www.gyan.dev/ffmpeg/builds/ ；FFmpeg 原始碼：https://ffmpeg.org/download.html 。

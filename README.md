# QA Manual Testing & Twitch WAP Automation

本專案彙整 **手動測試（Manual QA Test）** 與 **自動化測試（Automation QA Test）** 兩大部分的測試文件、成果截圖與 Python 自動化測試框架範例。

> **線上互動式 Allure 測試報告（GitHub Pages）**：[點此檢視 Allure 報告](https://aa66777aa-jpg.github.io/twitch-wap-qa-automation/)

---

## 專案目錄結構

```text
twitch-wap-qa-automation/
├── .github/
│   └── workflows/
│       └── pages.yml                      # GitHub Actions 自動部署 Pages workflow
├── docs/
│   └── index.html                         # Allure 3 單檔 HTML 測試報告（GitHub Pages 靜態頁）
├── README.md                              # 總覽說明文件
├── Manual QA test/                        # 手動測試（計算機測試報告與異常截圖）
│   ├── Calculator Test Result.xlsx        # 計算機測試案例與結果（Excel）
│   ├── Calculator Test Result.pdf         # 計算機測試案例與結果（PDF）
│   └── Error Screenshot/                  # 測試異常與參考截圖（P1.png ~ P5.png）
└── Automation QA test/                     # 自動化測試（Twitch WAP 自動化測試框架）
    ├── Readme.md                          # 自動化測試專案詳細說明
    ├── spec.md                            # 技術與測試規格書
    ├── demo.gif                           # 本地執行測試錄影展示
    ├── pyproject.toml                     # uv 專案設定、相依套件與 pytest / Allure 設定
    ├── uv.lock                            # uv 鎖定相依版本檔
    ├── requirements.txt                   # 相依套件清單
    ├── Justfile                           # 常用指令捷徑（sync、test、allure、clean 等）
    ├── config.yaml                        # 執行環境設定（headless、模擬裝置、逾時、網址）
    ├── located.yaml                       # 集中管理的 XPath 元素定位器
    └── tests/                             # pytest + Selenium + Allure 測試實作
```

---

## 1. 手動測試（Manual QA Test）

針對計算機應用程式進行功能、邊界條件與異常操作測試，共涵蓋 **21 項測試案例**（**16 Pass**、**3 Fail**、**2 Doubt**）。

### 交付文件
- **測試報告**：[Calculator Test Result.xlsx](Manual%20QA%20test/Calculator%20Test%20Result.xlsx) / [Calculator Test Result.pdf](Manual%20QA%20test/Calculator%20Test%20Result.pdf)
- **異常與參考截圖**：[Error Screenshot/](Manual%20QA%20test/Error%20Screenshot/)（`P1.png` ~ `P5.png`）

### 重點異常與建議摘要
| 編號 | 測試項目 | 結果 | 說明與建議 | 截圖 |
| :---: | --- | :---: | --- | :---: |
| #11 | Maximum number of bits supported | **Fail** | 輸入 `9,999,999,999,999,999` 顯示為 `10000000000000000`。超出 15 位精確運算上限且未限制輸入位數，建議加入最大輸入位數限制。 | `P1`, `P2`, `P3` |
| #17 | Divide by zero | **Fail** | 輸入 `10/0=` 會導致計算機應用程式閃退（Crash），建議參考 Windows 計算機顯示錯誤訊息。 | `P5` |
| #19 | Overflow | **Fail** | 極大數相乘超出顯示範圍時無法顯示結果且未提示錯誤，建議限制最大位數並顯示溢位錯誤訊息。 | `P3`, `P4` |
| #10 | Verify Clear Key（長按） | **Doubt** | 長按清除鍵會一併清除歷史計算紀錄，從 UX 角度此功能不夠明顯，建議於規格書中補充說明。 | - |
| #16 | Negative number operations | **Doubt** | `10/(-5)=` 括號負數運算目前不支援。 | - |

---

## 2. 自動化測試（Automation QA Test）

針對 **Twitch WAP（行動版網頁）** 所建置的 Python 端對端（E2E）自動化測試框架。

![demo](Automation%20QA%20test/demo.gif)

- **線上 Allure 測試報告**：[https://aa66777aa-jpg.github.io/twitch-wap-qa-automation/](https://aa66777aa-jpg.github.io/twitch-wap-qa-automation/)
- **詳細專案文件**：[Automation QA test/Readme.md](Automation%20QA%20test/Readme.md)
- **技術與測試規格書**：[Automation QA test/spec.md](Automation%20QA%20test/spec.md)

### 技術架構
- **語言與套件管理**：Python >= 3.11、`uv`（`pyproject.toml` + `uv.lock`）
- **測試與自動化工具**：`Selenium`、`pytest`、`Allure 3`
- **執行環境**：Google Chrome 行動裝置模擬器（預設 `Pixel 7`）
- **設計模式**：Page Object Model（`HomePage`、`Toolbar`、`CategoryPage`、`StreamerPage`）搭配獨立 YAML 設定與定位器管理

### 測試流程
1. 前往 Twitch 行動版網頁（並先驗證網站 HTTP 200 可達）。
2. 點擊搜尋圖示並輸入 `StarCraft II`。
3. 進入 StarCraft II 分類頁後向下捲動 2 次。
4. 選擇可視範圍內任一位實況主。
5. 等待實況主頁面與影片載入完成（若有可選彈窗／Modal 會安全關閉），並擷取螢幕截圖附加至 Allure 報告。

### 快速開始
```bash
cd "Automation QA test"

# 安裝相依套件並建立虛擬環境
uv sync

# 執行自動化測試（headless）
uv run pytest

# 以顯示瀏覽器視窗模式執行
uv run pytest --headed

# 使用 Justfile 執行測試並產生 Allure 3 報告
just test
just allure
```

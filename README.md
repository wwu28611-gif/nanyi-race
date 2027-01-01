# 南藝賽車大賽

**[點這裡直接玩](https://wwu28611-gif.github.io/nanyi-race/)**（手機、電腦都可以）

**手機會卡**：選單最下面按「改用陽春版」，或在網址後面加 `?lite`。

以國立臺南藝術大學校園做的賽車遊戲，非校方官方作品。

**聯機**：選單按「跟朋友連線」→ 開房間，把 5 位數房號或連結傳給朋友，2～4 人一起跑。用 PeerJS（MIT 授權）讓玩家直接互連，不需要自己的伺服器；程式在 `網頁版賽車/src/net.js`。

| 資料夾 | 內容 |
|---|---|
| `網頁版賽車` | `site` 是成品，用網頁伺服器打開 `index.html`；`src` 是原始碼和烘焙工具 |
| `校園開車` | 沒有賽車元素的校園自由開車、走路版 |
| `手機App` | 安卓 App 外殼和打包腳本（離線可玩，簽章檔不放這裡） |
| `電腦版` | 把網頁版包成 Windows 程式用的設定（Electron 33.2.1） |
| `Unreal版` | Unreal 5.8 的 C++ 專案、建關卡腳本、轉檔工具 |

Unreal 版的模型和貼圖（約 440 MB）太大，沒有放進來，在電腦的 `D:\UE5Projects\NanyiRace\RawAssets`。

素材來源：地圖 © OpenStreetMap 貢獻者；地形 Terrain Tiles；材質 ambientCG、Poly Haven；葉片 ez-tree；汽車模型 Car Concept，Eric Chadwick／DGG，CC BY 4.0（有精簡）。

配樂（去程韋瓦第《夏》第三樂章、回程《瑤族舞曲》）是別人的演奏錄音，沒有放進來。

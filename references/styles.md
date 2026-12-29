# 風格

先給使用者看 `assets/styles.jpg`。`recap.json` 的 `style` 填代號，簡報用同一組顏色和字體。**風格只決定怎麼畫，畫成什麼圖由資料決定**（見 [video.md](video.md)）。

| 代號 | 名稱 | 看起來 | 適合 | 參照 |
|---|---|---|---|---|
| `terrain` | 發光地形 | 黑底，數量越多越亮，帶等高線 | AI 使用、作息、逐日紀錄 | [Spotify Wrapped 2026](https://the-brandidentity.com/project/why-spotify-looked-to-topographic-maps-for-the-wrapped-2026-identity) |
| `riso` | 兩色孔版 | 紙色上只有藍和紅兩種墨，重疊變深色 | 兩個人或兩件事的對照 | [Hiromu Oka](https://www.itsnicethat.com/articles/hiromu-oka-hodo-station-process-animation-051222) |
| `poster` | 大字海報 | 滿版亮色，數字撐滿畫面 | 數字很大、想要有力 | [Wrapped 2024](https://www.itsnicethat.com/features/spotify-wrapped-2024-graphic-design-041224) |
| `sketch` | 手繪資料 | 米色方格紙，用筆畫一條條畫出來 | 日記、旅行、心情 | [Dear Data](https://www.pentagram.com/work/dear-data) |
| `report` | 個人年報 | 深藍、珊瑚、米白，襯線大數字 | 筆記、文字多、安靜的主題 | [Feltron 年報](https://feltron.com/FAR14.html) |
| `mix` | 色塊混搭 | 滿版亮色，疊上孔版網點和半透明圓球，資料放在玻璃卡片上 | 想要熱鬧、像音樂 app 的年度回顧 | Spotify Wrapped、孔版印刷、半透明科幻 |

參照只借原則，不要照抄圖形、商標和文字。

- 換資料的顏色：`recap.json` 加 `"colors": ["#6A55C9","#E0572B"]`（`terrain` 和 `riso` 不適用，`mix` 最多三色）。同一個畫面裡，每組資料的顏色要分得開，也要看得出和底色不同。
- 試看別的風格不用改檔：`render.py recap.json --out 試看 --stills 3,7 --style sketch`。
- 完整色碼在 `assets/studio.html` 的 `STYLES`，筆法在 `PR`。使用者想要清單以外的風格，先找兩三個參照給他看，再複製一組改，改完每種場景都截圖看過。
- 字體是 Google Fonts，第一次要連網路。

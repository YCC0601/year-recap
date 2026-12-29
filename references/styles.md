# 風格

先給使用者看 `assets/styles.jpg`。`recap.json` 的 `style` 填代號，簡報用同一組顏色和字體。

| 代號 | 名稱 | 看起來 | 適合 |
|---|---|---|---|
| `blocks` | 大色塊 | 深色底、三個亮色、超大數字 | AI 使用、數字多的回顧 |
| `riso` | 孔版印刷 | 米色紙、螢光粉和藍、網點、套色故意歪一點 | 作品、讀書、活動 |
| `glass` | 半透明科幻 | 深藍底、玻璃球和玻璃卡片 | AI、科技、深夜感 |
| `mix` | 三種混搭 | 大色塊加網點加玻璃球 | 想要最有份量的畫面 |
| `journal` | 手帳 | 橫線紙、紙膠帶、手寫字 | 日記、旅行、聊天 |
| `editorial` | 雜誌 | 黑白、宋體、一點紅 | 筆記、文字多、安靜的主題 |

- 換資料的顏色：`recap.json` 加 `"colors": ["#A58BFF","#FF6B35","#C8F031"]`。同一組資料在每一頁都用同一個顏色。
- 試看別的風格不用改檔：`render.py recap.json --out 試看 --stills 3,7 --style journal`。
- 完整色碼在 `assets/studio.html` 的 `STYLES`。使用者想要清單以外的風格，在那裡複製一組改，改完每種場景都截圖看過。
- 字體是 Google Fonts 的 Noto Sans TC、Noto Serif TC、Unbounded、LXGW WenKai TC，第一次要連網路。

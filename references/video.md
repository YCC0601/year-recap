# 影片

`recap.json`：

```json
{"title":"小安的 2026 回顧","year":2026,"style":"sketch","file":"小安_2026回顧","series":"stats.json","scenes":[ … ]}
```

`file` 是 mp4 檔名。`series` 填 `stats.json` 的檔名（和 `recap.json` 放同一個資料夾），數字會自動帶入。三組以內看得最清楚。超過五組會自動改成排行和深淺表格，也可以用 `--merge` 合併。

## 場景

每個場景可以加 `"scheme": 0到4`（換底色，相鄰的不要一樣）和 `"seconds"`（改長度）。`\n` 是換行。

| type | 欄位 | 用途 |
|---|---|---|
| `cover` | title, sub | 開場。第一格就看得到標題 |
| `big` | pre, post, value（不寫就是全部加總）, note | 一個大數字跳上去 |
| `split` | title, note | 各組佔多少，至少兩組 |
| `months` | title, focus（標出第幾月）, note | 每月變化 |
| `hours` | title, note | 一天或一週的作息。只有日期時自動改看星期幾 |
| `days` | title, note | 全年每一天有沒有紀錄、多不多，要有逐日資料 |
| `duo` | title, names:[我的稱呼, 對方代稱], chat, note | 兩個人的聊天：每月各說多少、誰先開口。chat 是 stats.json 裡的對話名稱，只有一段可以不寫 |
| `bars` | title, items:[{label, value, text, color}], note | 星期、主題、排行，最多 7 條 |
| `arc` | title, items:[{when, level, text}], high, low, note | 心情或狀態的起伏。level 1 到 5，沒寫日記的月份填 null，線會斷開。text 只寫三到五個轉折點，note 寫明「依日記內容判讀」 |
| `roles` | title, items:[{name, when, line, text}] | 各組的角色，順序和 series 一樣 |
| `moments` | title, items:[{when, text}] | 一個接一個的大事，3 到 5 個 |
| `skill` | n, name, line, quotes:[{when, text}] | 一個主題，兩句原話。引號會自動加。聊天紀錄在 when 寫日期和代稱 |
| `compare` | title, a:{head, main, text}, b:{…}, note | 年初和年底 |
| `persona` | pre, title, line, facts:[{value, text}] | 稱號和三個數字 |
| `team` | title, hub, nodes:[…], note | 中間一個、周圍最多十個，適合團隊或關係圖 |
| `end` | title, sub | 結尾一句話 |

## 圖表會自己跟著資料換

`big`、`split`、`months`、`hours`、`cover`、`end` 不用指定圖表。引擎先看資料，再選形式，截圖完成時會印出每個場景選了什麼、為什麼：

| 要看的事 | 資料長這樣 | 畫成 |
|---|---|---|
| 全年多少 | 400 筆以內 | `units`：一筆一個方塊，依月份往上堆 |
| | 超過 400 筆 | `skyline`：每月高低（海報風格直接用月份數字的高度） |
| 各佔多少 | 2 到 5 組 | `column`：一根直柱切成幾段 |
| | 6 組以上 | `rank`：排行，超過 8 組併成其他 |
| 每月變化 | 1 組 | `units` 或 `skyline` |
| | 2 組 | `mirror`：左右對照 |
| | 2 到 5 組，中途換人領先 | `overlap`：疊在一起，標出換手的月份 |
| | 3 到 5 組，沒有換手 | `ridges`：一組一條，同一把尺 |
| | 6 組以上 | `matrix`：組乘月份的表格 |
| 作息 | 有時間和星期，300 筆以上 | `weekhour`：一週乘 24 小時 |
| | 有時間 | `hourbars`：24 條 |
| | 只有日期 | `weekday`：星期一到日 |
| 封面 | 60 天以上有紀錄 | `calendar`：全年每一天 |

發光地形不分顏色、孔版三組以上會和疊印色混淆，這兩種遇到換手時改用 `ridges`。

`mix`（色塊混搭）有三種自己的圖，會優先用：三組以內的佔比是 `cards`（一組一張卡片），兩三組的每月變化是 `bars12`（並排長條），有時間但星期資料不夠時是 `clock`（一天的鐘面）。封面、結尾和 `big` 用圓球，不畫圖表。其他情況照上面的表。

**選完要自己看一次**：這張圖有沒有回答標題說的事？沒有就在場景加 `"form": "ridges"` 指定，或改標題。資料真的特別（例如地點、路線、關係）而上面都不合適時，先跟使用者說想怎麼畫，再在 `studio.html` 的 `V` 加一種形式。不要為了好看畫沒有資料根據的圖形。

## 建議順序

`cover`、`big`、`split`、`months`、`hours` 或 `bars`、`arc`（日記）、`roles`、`moments`、`skill` 三到五個、`compare`、`persona`、`team`（有才放）、`end`。

## 畫面規則

- 上下各 15% 會被手機介面蓋住，引擎已經避開。
- 標題兩行內，每行約 10 個字。原話一句 40 字以內，太長就取一段。
- 一個場景一個重點，字出現後至少留 1.2 秒。
- 只有一組、筆數少時，`big` 和 `months` 會畫出很像的圖，留一個就好，另一個換成 `days`。
- 每次改字都重新截圖。截圖沒看過，不要說做好了。

## 聲音

配樂由程式當場合成，沒有版權問題，音量約 −14 LUFS。`"bpm": 96` 可以放慢。預設沒有旁白。使用者想要旁白或指定音樂時，先說明需要什麼服務、會不會花錢，等他同意。

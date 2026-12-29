# 影片

`recap.json`：

```json
{"title":"小安的 2026 回顧","year":2026,"style":"mix","file":"小安_2026回顧","series":"stats.json","scenes":[ … ]}
```

`file` 是 mp4 檔名。`series` 填 `stats.json` 的檔名（和 `recap.json` 放同一個資料夾），數字會自動帶入。最多三組看得最清楚，太多就用 `--merge` 合併。

## 場景

每個場景可以加 `"scheme": 0到4`（換底色，相鄰的不要一樣）和 `"seconds"`（改長度）。`\n` 是換行。

| type | 欄位 | 用途 |
|---|---|---|
| `cover` | title, sub | 開場。第一格就看得到標題 |
| `big` | pre, post, value（不寫就是全部加總）, note | 一個大數字跳上去 |
| `split` | title, note | 各組總數 |
| `months` | title, focus（框出第幾月）, note | 每月長條 |
| `hours` | title, note | 24 小時圓形圖，要有時間的資料 |
| `bars` | title, items:[{label, value, text, color}], note | 星期、主題、排行，最多 7 條 |
| `arc` | title, items:[{when, level, text}], high, low, note | 心情或狀態的起伏。level 1 到 5，text 只寫三到五個轉折點，note 寫明「依日記內容判讀」 |
| `roles` | title, items:[{name, when, line, text}] | 各組的角色，順序和 series 一樣 |
| `moments` | title, items:[{when, text}] | 一個接一個的大事，3 到 5 個 |
| `skill` | n, name, line, quotes:[{when, text}] | 一個主題，兩句原話。引號會自動加。聊天紀錄在 when 寫日期和代稱 |
| `compare` | title, a:{head, main, text}, b:{…}, note | 年初和年底 |
| `persona` | pre, title, line, facts:[{value, text}] | 稱號和三個數字 |
| `team` | title, hub, nodes:[…], note | 中間一個、周圍最多十個，適合團隊或關係圖 |
| `end` | title, sub | 結尾一句話 |

## 建議順序

`cover`、`big`、`split`、`months`、`hours` 或 `bars`、`arc`（日記）、`roles`、`moments`、`skill` 三到五個、`compare`、`persona`、`team`（有才放）、`end`。

## 畫面規則

- 上下各 15% 會被手機介面蓋住，引擎已經避開。
- 標題兩行內，每行約 10 個字。原話一句 40 字以內，太長就取一段。
- 一個場景一個重點，字出現後至少留 1.2 秒。
- 只有日期的資料不要用 `hours`。
- 每次改字都重新截圖。截圖沒看過，不要說做好了。

## 聲音

配樂由程式當場合成，沒有版權問題，音量約 −14 LUFS。`"bpm": 96` 可以放慢。預設沒有旁白。使用者想要旁白或指定音樂時，先說明需要什麼服務、會不會花錢，等他同意。

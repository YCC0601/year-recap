# 簡報

16:9，1920×1080。預設做成一個 HTML 檔再轉 PDF。使用者指定其他格式（PowerPoint、Claude 的簡報、Canva）就照他的。

## 順序

1. 封面
2. 全年總數、平均一天幾筆、每組多少
3. 每月數量，各組並排
4. 作息：有星期和時間就看一週，只有時間就列 24 小時，只有日期就看星期幾
5. 每組各是什麼角色
6. 每組一到三頁：主題、原話、什麼時候開始改變
7. 選定的 3 到 5 個重點，每個兩句原話和日期
8. 12 個月，每個月一件事。帶人或管專案的，每個月分「執行」和「管理」各一件
9. 年初和年底，同一類事情的差別
10. 人格稱號，三個數字當根據
11. 明年的方向，只有一件事

## 寫法

```html
<style>
@page{size:1920px 1080px;margin:0} body{margin:0}
section{width:1920px;height:1080px;box-sizing:border-box;padding:128px;position:relative;overflow:hidden;page-break-after:always;-webkit-print-color-adjust:exact;print-color-adjust:exact}
</style>
<section>…</section>
```

- 標題 64px 以上，內文 28px 以上，註解 24px。
- 圖表形式照 [video.md](video.md) 的「圖表會自己跟著資料換」選，不要每頁都用同一種圖。筆法和顏色照選定的風格。
- 長條高度從 `stats.json` 算，不要目測。
- 資料缺口和估計值寫在那一頁的頁尾。
- 中文自己斷句，一行不要只剩一兩個字。

轉 PDF，再把每一頁看過：

```bash
python3 "<skill>/scripts/render.py" --pdf 簡報.html --out 工作資料夾
```

#!/usr/bin/env python3
"""Generate Taiwan Chinese catalogs from upstream Chinese, preserving keys."""
from pathlib import Path
import subprocess
import re

root = Path(__file__).resolve().parents[1] / "crates/ui-egui/src/i18n"
terms = {"多段線":"聚合線","視口":"視埠","圖塊參照":"圖塊參考","塊":"塊","捕捉":"鎖點","對象":"物件","文件":"檔案","默認":"預設","保存":"儲存","打印":"列印","撤銷":"復原","軟件":"軟體","添加":"新增","陣列":"陣列"}
overrides = {
    "Drawing unit": "繪圖單位",
    "Engineering scale": "工程圖比例",
    "Custom scale": "自訂比例",
    "Drawing units unspecified; verify units": "圖檔未指定單位，請確認繪圖單位",
    "Plot": "列印",
    "Layout": "配置",
    "Model": "模型",
    "Printer/plotter": "印表機／繪圖機",
    "Paper size": "紙張大小",
    "Orientation": "紙張方向",
    "Portrait": "直向",
    "Landscape": "橫向",
    "Plot area": "列印範圍",
    "Extents": "圖面範圍",
    "Display": "目前顯示範圍",
    "Limits": "圖面界限",
    "Window": "視窗範圍",
    "Fit to paper": "符合紙張大小",
    "Plot offset": "列印偏移",
    "Center the plot": "置中列印",
    "X offset (mm)": "X 偏移 (mm)",
    "Y offset (mm)": "Y 偏移 (mm)",
    "Scale": "比例",
    "Plot object lineweights": "依物件線寬列印",
    "Plot transparency": "列印透明度",
    "Plot style table": "列印樣式表",
    "None": "無",
    "Apply to Layout": "套用至配置",
    "Preview": "預覽",
    "OK": "確定",
    "Cancel": "取消",
    "Edit...": "編輯…",
    "First corner": "第一個角點",
    "Opposite corner": "對角點",
    "Window <": "選取視窗 <",
    "PDF on the paper chosen below": "依下方紙張設定輸出 PDF",
    "Center the plotted model bounds on the printable area": "將模型列印範圍置於可列印區域中央",
    "Model-space offset placement is not supported by SVG": "SVG 不支援模型空間列印偏移",
    "Distance from the printable area's lower-left corner; values range from −100000 to 100000 mm": "距可列印區域左下角的距離，範圍為 −100000 至 100000 mm",
    "Offsets must be within ±100000 mm": "偏移量必須在 ±100000 mm 內",
    "Paper units per drawing unit, or a ratio such as 1:50": "每圖面單位對應的紙張單位，或輸入比例，例如 1:50",
    "Plot objects with their transparency (PLOTTRANSPARENCYOVERRIDE can override it)": "依物件透明度列印（可由 PLOTTRANSPARENCYOVERRIDE 覆寫）",
    "Pick the window's corners in the drawing": "在圖面選取視窗角點",
    "Remember this plot style table for Model": "記住模型的列印樣式表",
    "Save these settings in the layout's page setup": "將設定儲存至配置的頁面設定",
    "The sheet as these settings plot it": "預覽目前設定的列印結果",
    "ByLayer": "依圖層",
    "BYLAYER": "依圖層",
    "ByBlock": "依圖塊",
    "BYBLOCK": "依圖塊",
    "ByColor": "依顏色",
    "Default": "預設",
    "Browser print dialog": "瀏覽器列印視窗"
}
for src, dst in [("zh.tsv","zh_tw.tsv"),("zh_shared.tsv","zh_tw_shared.tsv")]:
    lines = (root/src).read_text(encoding="utf-8").splitlines()
    rows = [line.split("\t") for line in lines if line and not line.startswith("#")]
    assert all(len(row)==3 for row in rows)
    values = "\n".join(row[2] for row in rows)
    converted = subprocess.run(["opencc","-c","s2twp.json"],input=values,text=True,capture_output=True,check=True).stdout.split("\n")
    assert len(converted)==len(rows)
    for row, value in zip(rows,converted):
        for old,new in terms.items():
            value=value.replace(old,new)
        assert sorted(re.findall(r"\{[^{}]+\}",row[2]))==sorted(re.findall(r"\{[^{}]+\}",value))
        assert row[2].count("|")==value.count("|")
        row[2]=overrides.get(row[1], value) if not row[0] else value
    if src == "zh.tsv":
        present = {row[1] for row in rows if not row[0]}
        rows.extend(["", key, value] for key, value in overrides.items() if key not in present)
    (root/dst).write_text("# Taiwan Chinese catalog derived from "+src+"; MIT OR Apache-2.0.\n"+"\n".join("\t".join(row) for row in rows)+"\n",encoding="utf-8")

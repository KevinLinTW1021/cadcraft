#!/usr/bin/env python3
"""Generate Taiwan Chinese catalogs from upstream Chinese, preserving keys."""
from pathlib import Path
import subprocess
import re

root = Path(__file__).resolve().parents[1] / "crates/ui-egui/src/i18n"
terms = {"多段線":"聚合線","視口":"視埠","圖塊參照":"圖塊參考","塊":"塊","捕捉":"鎖點","對象":"物件","文件":"檔案","默認":"預設","保存":"儲存","打印":"列印","撤銷":"復原","軟件":"軟體","添加":"新增","陣列":"陣列"}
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
        row[2]=value
    (root/dst).write_text("# Taiwan Chinese catalog derived from "+src+"; MIT OR Apache-2.0.\n"+"\n".join("\t".join(row) for row in rows)+"\n",encoding="utf-8")

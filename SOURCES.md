# 資料來源與授權

## 法規條文

全國法規資料庫開放資料，政府資料開放授權條款第1版。
端點：https://law.moj.gov.tw/api/ch/law/json 與 https://law.moj.gov.tw/api/ch/order/json
全量：11,814 部法規、237,107 條。抓取程式 pipeline/build_db.py。

## 憲法法庭判決

憲法法庭網站 cons.judicial.gov.tw，憲判字 60 筆主文結構化。
清單頁：https://cons.judicial.gov.tw/judcurrentNew1.aspx?fid=38
存檔：pipeline/data/cons_all.json

## 大法官解釋（釋字）

全國法規資料庫司法解釋清單（大法官解釋舊制），政府資料開放授權條款第1版。
清單頁：https://law.moj.gov.tw/Law/LawSearchJudge.aspx?ty=B1
存檔：pipeline/data/shizi_list.json（釋字第1至813號解釋文與解釋日期；理由書不在清單頁，未抓）
抓取程式：pipeline/fetch_shizi.py（限速、頁面快取可續跑）

## 最高法院大法庭

司法院法學資料檢索 legal.judicial.gov.tw，大法庭統一見解裁判 65 筆（民事26、刑事39）。
存檔：pipeline/data/grand_chamber_list.json

## 本專案授權

程式與文件：MIT（暫定）。
法條原文依政府資料開放授權條款第1版使用，須註明來源。
判決主文為公文書，引用請註明案號與來源機關。

## 免責

供教學、研究與立法檢視，非正式法律意見。
規則由程式抽取，未經人工審查者標示為草稿。

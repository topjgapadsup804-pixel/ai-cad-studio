"""
雙語版本建置腳本（繁體中文 TC + 英文 EN，內建帳號登入 + Pro 授權解鎖 + CAD/PDF 匯出付費牆）：
1. 頂部整合導覽列 (studio-global-nav) 做為 .app flex-direction: column 的首個子元素 (in-flow)，零遮擋。
2. 完整登入/註冊系統（Email + WebCrypto SHA-256 密碼雜湊 + 帳號狀態管理）。
3. Pro 授權機制：
   - 支援 Gumroad / LemonSqueezy 即時線上驗證 API（填入 productId 即可自動啟用）
   - 支援離線校驗碼授權金鑰（DPRO-XXXX-XXXX-XXXX），業主收到匯款即可用 gen_license_key.py 1 秒發卡
   - 自動攔截高價值商業匯出（A3 PDF 施工圖、CAD DXF 國標/裝修/水電圖、客戶分享檔），未登入引導登入、免費版引導升級 Pro
4. 繁體中文版 (demo.html & demo-zh-tw.html) 與 英文國際版 (demo-en.html)。
"""
import copy
import json
import os
import subprocess
import sys
from opencc import OpenCC

here = os.path.dirname(os.path.abspath(__file__))
skill_dir = r"C:\Users\jack5\.gemini\config\skills\house-plan-designer"
template_src = os.path.join(skill_dir, "assets", "template.html")
build_py = os.path.join(skill_dir, "scripts", "build.py")

with open(template_src, encoding="utf-8") as f:
    orig_template = f.read()

base_spec = json.load(open(os.path.join(here, "spec.json"), encoding="utf-8"))

# ==========================================
# 1. 繁體中文版 Spec (臺灣建築圖說規範)
# ==========================================
tw_room_names = {
    "客餐厅": "客餐廳",
    "景观阳台": "景觀陽台",
    "生活阳台": "工作陽台",
    "主卧": "主臥",
    "次卧": "次臥",
    "书房": "書房",
    "厨房": "廚房",
    "主卫": "主衛",
    "公卫": "客衛",
}

# 2026 台灣室內裝修真實市場單價表（NTD，依連工帶料行情換算為引擎對應單位）
TW_NTD_PRICES = {
    "floor.oak": 1680,        # 超耐磨/橡木地板連工帶料 (~NT$5,550/坪)
    "floor.custom": 2050,     # 客製排磚地磚連工帶料 (~NT$6,800/坪)
    "floor.walnut": 2360,     # 胡桃實木複合地板 (~NT$7,800/坪)
    "floor.herring": 2880,    # 人字拼木地板 (~NT$9,500/坪)
    "floor.tile": 2050,       # 80x80 拋光石英磚 (~NT$6,800/坪)
    "floor.marble": 5450,     # 大理石石材連工帶料 (~NT$18,000/坪)
    "floor.cement": 3320,     # 磐多魔/微水泥無縫地坪 (~NT$11,000/坪)
    "floor.carpet": 1050,     # 方塊地毯 (~NT$3,500/坪)
    "floor.bath": 1960,       # 衛浴止滑地磚 (~NT$6,500/坪)
    "floor.terrazzo": 2420,   # 水磨石磚 (~NT$8,000/坪)
    "floor.deck": 2580,       # 戶外塑木地板 (~NT$8,500/坪)
    "wall.latexWhite": 580,   # 得利/虹牌乳膠漆批土刷漆 (~NT$1,900/坪)
    "wall.latexGrey": 620,    # 跳色乳膠漆批土刷漆 (~NT$2,050/坪)
    "wall.latexSage": 620,
    "wall.latexWarm": 620,
    "wall.wallpaper": 850,    # 防焰壁布/壁紙含底處理 (~NT$2,800/坪)
    "wall.wallTile": 2000,     # 衛浴/廚房壁磚鋪貼 (~NT$6,600/坪)
    "wall.woodPanel": 3800,   # 科定木皮板/木飾面造型牆 (~NT$12,500/坪)
    "wall.waterproof": 1350,  # 衛浴彈泥防水至1.8m高 (~NT$4,450/坪)
    "skirting.wood": 320,     # 木作/實木踢腳板 (NT$/m)
    "skirting.metal": 520,    # 鋁合金收邊踢腳板 (NT$/m)
    "ceil.paint": 480,        # 原頂批土乳膠漆 (~NT$1,600/坪)
    "ceil.flat": 1400,        # 日本麗仕矽酸鈣板平釘天花 (~NT$4,600/坪)
    "ceil.edge": 1680,        # 造型包樑/雙眼皮邊吊天花 (~NT$5,550/坪)
    "ceil.cove": 950,         # 間接照明層板燈槽 (NT$/m)
    "ceil.tray": 2150,        # 疊級造型天花板 (~NT$7,100/坪)
    "ceil.float": 2450,       # 懸浮造型天花含燈槽 (~NT$8,100/坪)
    "ceil.alu": 1550,         # 廚衛鋁扣板防潮天花 (~NT$5,100/坪)
    "ceil.wood": 3900,        # 實木格柵/木皮天花 (~NT$12,900/坪)
    "ceil.cornice": 280,      # 線板收邊 (NT$/m)
    "ceil.curtain": 1150,     # 木作窗簾盒 (NT$/m)
    "light.strip": 420,       # LED 鋁槽燈帶含變壓器 (NT$/m)
    "light.linear": 1250,     # 嵌入式線型燈 (NT$/m)
    "light.track": 2200,      # 磁吸軌道燈含燈具 (NT$/m)
    "demo.wall": 1100,        # 拆除隔間牆 (~NT$3,600/坪)
    "build.wall": 2450,       # 新砌輕質磚/輕鋼架隔間牆 (~NT$8,100/坪)
    "demo.waste": 14000,      # 廢棄物搬運清運車資 (NT$/車次)
    "door.door": 12500,       # 室內木作/實木貼皮門含門框五金 (NT$/樘)
    "door.double": 24000,     # 雙開門含框五金 (NT$/樘)
    "door.sliding": 18500,    # 鋁框玻璃連動拉門 (NT$/樘)
    "door.hole": 4800,        # 門洞木作包框收邊 (NT$/樘)
    "door.unequal": 32000,    # 玄關防火子母門含電子鎖安裝 (NT$/樘)
    "door.folding": 26000,    # 折疊門含五金軌道 (NT$/樘)
    "door.pocket": 22000,     # 隱藏式口袋滑門含預埋軌道 (NT$/樘)
    "win.rail": 2800,         # 陽台隱形鐵窗/欄杆 (NT$/m)
    "elec.socket": 1200,      # 強電插座/開關迴路配管配線 (NT$/位)
    "elec.light": 650,        # 燈具出線開孔安裝 (NT$/位)
    "elec.weak": 1350,        # 弱電網路 Cat.6 / 電視點位 (NT$/位)
    "elec.water": 2600,       # 冷熱給水不鏽鋼壓接管配置 (NT$/位)
    "elec.waste": 2200,       # PVC 排水管移位配置 (NT$/位)
    "elec.hvac": 1200,        # 冷氣洗孔/穿樑套管 (NT$/處)
    "elec.gas": 3500,         # 瓦斯管線配置申請 (NT$/處)
    "elec.panel": 9500,       # 士林/國際牌無熔絲開關分電盤更新 (NT$/組)
    "elec.weakbox": 4500,     # 弱電整合箱 (NT$/組)
    "cab.tall": 6200,         # E1-V313 系統高櫃/衣櫃 (~NT$580/才 投影計)
    "cab.base": 6800,         # 系統矮櫃/地櫃 (NT$/m)
    "cab.wall": 4800,         # 系統吊櫃 (NT$/m)
    "kit.base": 8500,         # 廚具下櫃桶身五金 (NT$/m)
    "kit.wall": 5500,         # 廚具吊櫃 (NT$/m)
    "kit.top": 6500,          # 石英石/賽麗石廚具檯面 (NT$/m)
    "kit.tall": 7200,         # 廚具電器高櫃 (NT$/㎡)
    "fee.manage": 8,          # 台灣室內裝修工程監工管理費 (%)
}

EN_USD_PRICES = {k: (v if k == "fee.manage" else max(8, round(v / 31.5))) for k, v in TW_NTD_PRICES.items()}

spec_tw = copy.deepcopy(base_spec)
spec_tw["name"] = "DraftPro Studio · 30.2 坪標準三房兩廳兩衛"
spec_tw["prices"] = TW_NTD_PRICES
for r in spec_tw["rooms"]:
    if r["name"] in tw_room_names:
        r["name"] = tw_room_names[r["name"]]

with open(os.path.join(here, "spec_zh_tw.json"), "w", encoding="utf-8") as f:
    json.dump(spec_tw, f, ensure_ascii=False, indent=2)

# ==========================================
# 2. 英文國際版 Spec (International English)
# ==========================================
en_room_names = {
    "客餐厅": "Living & Dining",
    "景观阳台": "Front Balcony",
    "生活阳台": "Utility Balcony",
    "主卧": "Master Bedroom",
    "次卧": "Bedroom 2",
    "书房": "Study",
    "厨房": "Kitchen",
    "主卫": "Master Bath",
    "公卫": "Guest Bath",
}

spec_en = copy.deepcopy(base_spec)
spec_en["name"] = "DraftPro Studio · 100㎡ (1,076 sq ft) 3BR/2BA Floor Plan"
spec_en["prices"] = EN_USD_PRICES
for r in spec_en["rooms"]:
    if r["name"] in en_room_names:
        r["name"] = en_room_names[r["name"]]

with open(os.path.join(here, "spec_en.json"), "w", encoding="utf-8") as f:
    json.dump(spec_en, f, ensure_ascii=False, indent=2)

# ==========================================
# 3. 繁體中文版 Template (OpenCC + 臺灣建築術語)
# ==========================================
cc_tw = OpenCC("s2tw")
tw_template = cc_tw.convert(orig_template)
tw_template = tw_template.replace(
    '"PingFang SC","Microsoft YaHei"',
    '"PingFang TC","Microsoft JhengHei","Noto Sans TC","PingFang SC"',
)
tw_terms = [
    ('location.search.includes("debug")&&(window.__designer=', '(window.__designer='),
    ('const Oo=t=>"¥"+Math.round(t).toLocaleString("en-US")', 'const Oo=t=>"NT$ "+Math.round(t).toLocaleString("en-US")'),
    ("元/㎡", "NTD/㎡"),
    ("單價（元）", "單價（NTD）"),
    ("合價（元）", "小計（NTD）"),
    ("单价（元）", "單價（NTD）"),
    ("合价（元）", "小計（NTD）"),
    ("单价(元)", "單價(NTD)"),
    ("合价(元)", "小計(NTD)"),
    ("合价", "小計"),
    ("项目", "工項"),
    ("定制衣柜", "系統衣櫃"),
    ("定制鞋柜", "系統鞋櫃"),
    ("定制餐边柜", "系統餐邊櫃"),
    ("定制柜", "系統櫃"),
    ("拆改", "拆除隔間"),
    ("导出 CAD", "匯出 CAD"),
    ("导出 PDF", "匯出 PDF"),
    ("保存方案", "儲存方案"),
    ("燃气灶", "瓦斯爐"),
    ("集成灶", "瓦斯爐/集成爐"),
    ("油烟机", "抽油煙機"),
    ("台盆", "面盆"),
    ("花洒", "蓮蓬頭/花灑"),
    ("淋浴房", "淋浴拉門"),
    ("⚡ 管線", "管線透視"),
    ("🎨 風格", "視覺風格"),
    ("🏠 智能中控", "空間中控"),
    ("▶ 日照演示", "日照模擬"),
]
for src, dst in tw_terms:
    tw_template = tw_template.replace(src, dst)

# 將 K2 預設單價表同步更新為台灣 NTD 行情（使「恢復預設單價」與新建空白圖紙皆預設為台灣 NTD）
import re as _re
for _k, _v in TW_NTD_PRICES.items():
    tw_template = _re.sub(
        rf'("{_re.escape(_k)}":\{{[^}}]*?price:)\d+(?:\.\d+)?',
        rf"\g<1>{_v}",
        tw_template,
        count=1,
    )

tw_template_path = os.path.join(here, "template_zh_tw.html")
with open(tw_template_path, "w", encoding="utf-8") as f:
    f.write(tw_template)

# ==========================================
# 4. 英文版 Template (全可視 UI 與面板在地化)
# ==========================================
en_template = orig_template
en_template = en_template.replace('<html lang="zh-CN">', '<html lang="en">')
en_template = en_template.replace(
    '"PingFang SC","Microsoft YaHei"',
    '"Inter",-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif',
)

en_replacements = [
    ('location.search.includes("debug")&&(window.__designer=', '(window.__designer='),
    ('const Oo=t=>"¥"+Math.round(t).toLocaleString("en-US")', 'const Oo=t=>"$"+Math.round(t).toLocaleString("en-US")'),
    ("元/㎡", "USD/㎡"),
    ("单价（元）", "Unit ($)"),
    ("合价（元）", "Subtotal ($)"),
    ("单价(元)", "Unit ($)"),
    ("合价(元)", "Subtotal ($)"),
    ("导出 Excel (CSV)", "Export CSV"),
    ("恢复默认单价", "Reset Unit Rates"),
    ("户型装修设计器", "3D Floor Plan Designer"),
    ("方案管理：多方案切换与对比", "Manage & compare design schemes"),
    ("· 方案 ▾", "· Schemes ▾"),
    ("拆改设计阶段", "Renovation Phase"),
    ("原始结构阶段", "Existing Phase"),
    ("拆改设计", "Renovation"),
    ("原始结构", "Existing"),
    ("2D 平面 (1)", "2D Plan (1)"),
    ("分屏 (2)", "Split View (2)"),
    ("3D 空间 (3)", "3D View (3)"),
    (">分屏</button>", ">Split</button>"),
    ("选择 / 移动 (V)", "Select / Move (V)"),
    (">选择</button>", ">Select</button>"),
    ("画墙 (W)", "Draw Wall (W)"),
    (">画墙</button>", ">Wall</button>"),
    ("画房间 (B)", "Draw Room (B)"),
    (">房间</button>", ">Room</button>"),
    (">门窗</button>", ">Doors</button>"),
    ("水电点位 (E)", "MEP Points (E)"),
    (">水电</button>", ">MEP</button>"),
    (">管线</button>", ">Pipes</button>"),
    (">造型</button>", ">3D Form</button>"),
    ("批注留言 (C)", "Add Note (C)"),
    (">批注</button>", ">Note</button>"),
    ("测量 (M)", "Measure (M)"),
    (">测量</button>", ">Measure</button>"),
    ("拆墙 (D)", "Demolish Wall (D)"),
    (">拆墙</button>", ">Demolish</button>"),
    ("撤销 (Ctrl+Z)", "Undo (Ctrl+Z)"),
    ("重做 (Ctrl+Y)", "Redo (Ctrl+Y)"),
    ("算量报价", "Quantity Takeoff & Estimate"),
    (">报价</button>", ">Quote</button>"),
    ("保存到本地 (Ctrl+S)", "Save Locally (Ctrl+S)"),
    (">保存</button>", ">Save</button>"),
    ("导出图纸 ▾", "Export ▾"),
    ("整套施工图（A3 PDF）", "Full Construction Set (A3 PDF)"),
    ("CAD 平面布置图（DXF · 国标）", "CAD Floor Plan (DXF · Standard)"),
    ("（三道尺寸：门窗洞口 / 轴线 / 总尺寸）", " (3-tier dims: openings / axis / overall)"),
    ("CAD 平面布置图（DXF · 装修）", "CAD Floor Plan (DXF · Interior)"),
    ("（四道尺寸：多一道墙厚 + 净距）", " (4-tier dims: wall thickness + clear spans)"),
    ("CAD 水电点位图（DXF）", "CAD Electrical & Plumbing Plan (DXF)"),
    ("（插座 / 开关 / 灯 / 给排水，带离地高度）", " (outlets / switches / lights / plumbing)"),
    ("分享文件", "Shareable File"),
    ("（发给别人查看、留言、确认）", " (send for client review & comments)"),
    (">原始结构图</button>", ">Existing Structure Plan</button>"),
    (">拆改图（新砌 / 拆除）</button>", ">Demolition & New Wall Plan</button>"),
    (">平面布置图</button>", ">Furniture Layout Plan</button>"),
    (">地面铺装图</button>", ">Flooring Finish Plan</button>"),
    (">顶面布置图</button>", ">Reflected Ceiling Plan (RCP)</button>"),
    (">水电点位图</button>", ">MEP Electrical & Plumbing Plan</button>"),
    (">当前 3D 画面</button>", ">Current 3D Snapshot</button>"),
    (">彩平图（高清 PNG）</button>", ">Colored Floor Plan (HD PNG)</button>"),
    ("导出方案文件 (.json)", "Export Project (.json)"),
    ("导入方案文件…", "Import Project…"),
    ("清除全部测量", "Clear All Measurements"),
    ("恢复所有拆除的墙", "Restore Demolished Walls"),
    ("适应窗口 (F)", "Fit to View (F)"),
    (">布置</button>", ">Layout</button>"),
    (">顶面</button>", ">Ceiling</button>"),
    (">铺装</button>", ">Flooring</button>"),
    (">拆改</button>", ">Demo</button>"),
    ("正在准备 3D 场景…", "Preparing 3D Scene…"),
    (">鸟瞰</button>", ">Bird's-Eye</button>"),
    (">漫游</button>", ">Walkthrough</button>"),
    ("⚡ 管线", "MEP X-Ray"),
    ("🎨 风格", "Visual Style"),
    ("🏠 智能中控", "Scene Control"),
    (">渲染出图</button>", ">Render HD</button>"),
    (">720° 全景</button>", ">720° Pano</button>"),
    ("重置视角", "Reset Camera"),
    ("▶ 日照演示（日出到深夜）", "Sun Study (Dawn–Dusk)"),
    ("打开全部室内灯光（夜晚自动打开）", "Turn on all interior lights"),
    ("实时画面（几秒）", "Real-time (Fast)"),
    ("光线追踪（约 1~3 分钟，最真实）", "Path Tracing (1–3 min, Photorealistic)"),
    (">写实</button>", ">Realistic</button>"),
    (">沙盘效果图</button>", ">Diorama</button>"),
    (">彩平图</button>", ">Color Plan</button>"),
    (">流畅</button>", ">Fast</button>"),
    (">均衡</button>", ">Balanced</button>"),
    (">高画质</button>", ">High</button>"),
    ("灯带辉光", "LED Bloom"),
    ("地面房间名", "Room Labels"),
    ("圆润家具", "Soft Edges"),
    ("微缩景深（鸟瞰）", "Tilt-Shift DOF"),
    ("沙盘俯视视角", "Isometric View"),
    ("漫游视角", "Walkthrough Camera"),
    ("第一人称", "First-Person"),
    ("近跟随", "Near Follow"),
    ("远跟随", "Far Follow"),
    ("W A S D 移动 · 拖动鼠标转向 · 点标记或按空格操作开关 / 灯 / 门 · T 显示标记 · R / F 视高 · Esc 退出", "WASD Move · Drag to Look · Space to toggle Lights/Doors · T Markers · R/F Eye Height · Esc Exit"),
    ("点选家具/墙/门窗拖动 · 点蓝色尺寸可输入 · 空白处拖动平移 · 滚轮缩放", "Drag items/walls · Click blue dims to edit · Scroll to zoom"),
    (">户型<", ">Plan<"),
    (">水电<", ">MEP<"),
    (">家具<", ">Furniture<"),
    (">属性<", ">Properties<"),
    (">检查", ">Check"),
    (">批注", ">Notes"),
    ("单层户型。别墅、自建房、复式可以加楼层：每层单独编辑，2D 平铺、3D 叠成整栋。", "Single-story plan. Add floors for duplexes or multi-story homes."),
    ("复制本层为二层", "Duplicate to Floor 2"),
    ("加空白楼层", "Add Blank Floor"),
    ("楼层", "Floors"),
    ("设计阶段", "Design Phase"),
    ("原有墙体已锁定位置。新画的墙记为", "Existing walls are locked. New walls marked as "),
    ("，拆掉的墙记为", ", removed as "),
    ("，可导出拆改图。", "."),
    ("<b>新砌</b>", "<b>New</b>"),
    ("<b>拆除</b>", "<b>Demolished</b>"),
    (">新砌<", ">New<"),
    (">拆除<", ">Demolished<"),
    ("墙体", "Walls"),
    ("墙厚 (mm)", "Thickness (mm)"),
    ("非承重墙", "Partition Wall"),
    ("承重墙", "Bearing Wall"),
    ("点选后到墙上单击放置", "Select then click on a wall"),
    ("隐形推拉门", "Pocket Door"),
    ("单开门", "Single Door"),
    ("双开门", "Double Door"),
    ("子母门", "Entry Door"),
    ("推拉门", "Sliding Door"),
    ("折叠门", "Folding Door"),
    ("门洞 / 哑口", "Cased Opening"),
    ("平开窗", "Casement Win"),
    ("推拉窗", "Sliding Win"),
    ("套内净面积（自动计算）", "Net Interior Area (Auto)"),
    ("套内净面积", "Net Area"),
    ("新砌墙 / 拆除墙", "New / Demolished Walls"),
    ("门窗 / 家具", "Openings / Furniture"),
    ("跟着方案实时变，导出图纸也带", "Live & exported"),
    ("尺寸标注", "Dimensions"),
    ("外墙门窗分段尺寸", "Exterior Opening Dims"),
    ("每段墙净长", "Interior Wall Segments"),
    ("房间开间 × 进深", "Room Width × Depth"),
    ("层高", "Ceiling Height"),
    ("快捷键", "Shortcuts"),
    ("适应窗口", "Fit View"),
    ("2D / 分屏 / 3D", "2D / Split / 3D"),
    ("缩放 ", "Zoom "),
    ("未保存", "Unsaved"),
    ("已保存", "Saved"),
    ("个空间", " rooms"),
    ("件家具", " items"),
    ("<h4>房间</h4>", "<h4>Rooms</h4>"),
    ("<h4>门窗</h4>", "<h4>Doors & Windows</h4>"),
    ("<h4>类型</h4>", "<h4>Type</h4>"),
    ("画房间", "Room"),
    ("画墙", "Wall"),
    ("拆墙", "Demo"),
    ("测量", "Measure"),
    ("门窗", "Doors "),
    ("房间", "Rooms"),
    ("类型", "Type"),
    ("撤销", "Undo"),
    ("重做", "Redo"),
    ("保存", "Save"),
    ("选择", "Select"),
    ('"北"', '"N"'),
]

for src, dst in en_replacements:
    en_template = en_template.replace(src, dst)

for _k, _v in EN_USD_PRICES.items():
    en_template = _re.sub(
        rf'("{_re.escape(_k)}":\{{[^}}]*?price:)\d+(?:\.\d+)?',
        rf"\g<1>{_v}",
        en_template,
        count=1,
    )

en_template_path = os.path.join(here, "template_en.html")
with open(en_template_path, "w", encoding="utf-8") as f:
    f.write(en_template)

# ==========================================
# 5. 建置 HTML (TC + EN)
# ==========================================
print("Building demo-en.html...")
subprocess.run(
    [sys.executable, build_py, "spec_en.json", "-o", "demo-en.html", "--template", en_template_path],
    cwd=here,
    check=True,
)

print("Building demo-zh-tw.html...")
subprocess.run(
    [sys.executable, build_py, "spec_zh_tw.json", "-o", "demo-zh-tw.html", "--template", tw_template_path],
    cwd=here,
    check=True,
)

for tmp in (tw_template_path, en_template_path):
    if os.path.exists(tmp):
        os.remove(tmp)

# ==========================================
# 6. 建築圖紙暖白風（Architectural Paper）頂部導覽列 + OAuth 登入 + Pro 授權模組
# ==========================================
nav_and_auth_css = """
<style>
:root {
  --bg: #F6F4EF !important;
  --panel: #FDFCFA !important;
  --line: #DFDAD0 !important;
  --text: #18181B !important;
  --muted: #6E6A63 !important;
  --accent: #18181B !important;
  --accent-soft: #ECE8DF !important;
  --danger: #9A4A2B !important;
  --new: #9A4A2B !important;
}
header { background: #FAF8F4 !important; border-bottom: 1px solid #DFDAD0 !important; }
.logo { border-radius: 3px !important; background: #18181B !important; }
.phase { border-radius: 2px !important; background: #ECE8DF !important; color: #57534E !important; }
.phase.renovate { background: #F5E9E2 !important; color: #9A4A2B !important; }
.btn, .seg, .seg button, .iconbtn, .dropdown { border-radius: 3px !important; }
.btn.primary { background: #18181B !important; border-color: #18181B !important; color: #FAF8F5 !important; }
.btn.primary:hover { background: #2E2D2A !important; }

.studio-global-nav {
  height: 36px;
  background: #EFECE4;
  border-bottom: 1px solid #D5CFC2;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 14px;
  flex: none;
  font-family: "Inter", "Noto Sans TC", -apple-system, BlinkMacSystemFont, sans-serif;
  font-size: 12px;
  color: #57534E;
  user-select: none;
  box-sizing: border-box;
}
.studio-global-nav .nav-left, .studio-global-nav .nav-right {
  display: flex;
  align-items: center;
  gap: 10px;
}
.studio-global-nav .nav-brand {
  font-weight: 700;
  letter-spacing: 0.08em;
  color: #18181B;
  font-size: 12px;
}
.studio-global-nav .nav-brand b { color: #9A4A2B; font-weight: 700; }
.studio-global-nav .nav-spec {
  font-family: ui-monospace, "SFMono-Regular", Menlo, Consolas, monospace;
  color: #6E6A63;
  border-left: 1px solid #CFC8BA;
  padding-left: 10px;
  font-size: 11px;
  letter-spacing: 0.03em;
}
.studio-global-nav .nav-lang {
  display: inline-flex;
  align-items: center;
  border: 1px solid #CFC8BA;
  background: #FAF8F4;
  border-radius: 3px;
  overflow: hidden;
}
.studio-global-nav .lang-pill {
  color: #57534E;
  text-decoration: none;
  padding: 2px 8px;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.02em;
  transition: background 0.12s ease, color 0.12s ease;
}
.studio-global-nav .lang-pill:hover { color: #18181B; background: #EFECE4; }
.studio-global-nav .lang-pill.active { color: #FAF8F5; background: #18181B; }
.studio-global-nav .nav-btn {
  border: 1px solid #CFC8BA;
  background: #FAF8F4;
  color: #18181B;
  border-radius: 3px;
  padding: 3px 10px;
  font-size: 11.5px;
  font-weight: 600;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  transition: border-color 0.12s ease, background 0.12s ease;
}
.studio-global-nav .nav-btn:hover { border-color: #18181B; background: #fff; }
.dp-close-btn {
  background: transparent;
  border: none;
  color: #6E6A63;
  font-size: 16px;
  cursor: pointer;
  line-height: 1;
}
.dp-close-btn:hover { color: #18181B; }
.dp-luban-pop {
  position: fixed;
  top: 42px;
  left: 248px;
  width: 336px;
  background: #FDFCFA;
  border: 1px solid #C7C0B2;
  border-radius: 4px;
  box-shadow: 0 14px 36px rgba(24,24,27,0.16);
  z-index: 95000;
  display: none;
  font-family: "Inter", "Noto Sans TC", -apple-system, sans-serif;
  color: #18181B;
  font-size: 12px;
}
.dp-luban-pop.open { display: block; }
.dp-luban-hdr {
  display: flex; align-items: center; justify-content: space-between;
  padding: 9px 12px; background: #F6F4EF; border-bottom: 1px solid #DFDAD0;
  font-weight: 700; font-size: 12.5px;
}
.dp-luban-body { padding: 12px; }
.dp-luban-target {
  font-size: 11px; color: #57534E; background: #F4F1EA; border: 1px solid #E2DDD2;
  padding: 5px 8px; border-radius: 2px; margin-bottom: 9px;
  display: flex; justify-content: space-between; align-items: center;
}
.dp-luban-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-bottom: 10px; }
.dp-luban-grid label { display: block; font-size: 10.5px; color: #6E6A63; margin-bottom: 3px; font-weight: 600; }
.dp-luban-grid input {
  width: 100%; padding: 6px 8px; border: 1px solid #CFC8BA; border-radius: 2px;
  background: #fff; font-family: ui-monospace, Menlo, Consolas, monospace; font-size: 12.5px;
}
.dp-luban-row {
  padding: 8px 10px; border: 1px solid #E5E0D5; border-radius: 3px; margin-bottom: 8px; background: #FAF8F4;
}
.dp-luban-row-top { display: flex; justify-content: space-between; align-items: center; margin-bottom: 4px; }
.dp-badge-ji {
  background: #9A2B2B; color: #FFF8F6; padding: 1px 7px; border-radius: 2px; font-weight: 700; font-size: 11px;
}
.dp-badge-xiong {
  background: #27272A; color: #F4F4F5; padding: 1px 7px; border-radius: 2px; font-weight: 600; font-size: 11px;
}
.dp-sugg-row { display: flex; gap: 6px; flex-wrap: wrap; margin-top: 6px; }
.dp-sugg-btn {
  flex: 1; padding: 4px 7px; font-size: 11px; font-weight: 600; border-radius: 2px;
  border: 1px solid #C99A8E; background: #FDF6F4; color: #8A2424; cursor: pointer;
}
.dp-sugg-btn:hover { background: #9A2B2B; color: #fff; border-color: #9A2B2B; }
@media (max-width: 860px) {
  .studio-global-nav .nav-spec, .studio-global-nav .nav-link-home, .studio-global-nav .hide-sm { display: none; }
  .studio-global-nav { padding: 0 8px; }
}
</style>
"""


def build_nav_and_auth_html(lang: str) -> str:
    is_en = lang == "en"
    t = {
        "spec": "DWG 2018 · A3 1:50" if is_en else "DWG 2018 · A3 1:50",
        "btn_blank": "+ Blank Plan" if is_en else "+ 新建空白圖紙",
        "btn_trace": "Trace Underlay" if is_en else "匯入底圖描圖",
        "btn_luban": "ft-in Scale" if is_en else "文公尺・台尺",
        "luban_title": "Imperial / Metric Scale Inspector" if is_en else "台灣文公尺（魯班尺）與台尺檢核",
    }

    tw_active = "" if is_en else " active"
    en_active = " active" if is_en else ""

    return f"""
<nav class="studio-global-nav">
  <div class="nav-left">
    <span class="nav-brand">DRAFT<b>PRO</b></span>
    <span class="nav-spec">{t['spec']}</span>
    <button type="button" class="nav-btn" id="dpNewBlankBtn" title="Free blank canvas — no login required">{t['btn_blank']}</button>
    <button type="button" class="nav-btn hide-sm" id="dpTraceBtn">{t['btn_trace']}</button>
    <button type="button" class="nav-btn" id="dpLubanBtn">{t['btn_luban']}</button>
  </div>
  <div class="nav-right">
    <div class="nav-lang">
      <a href="demo.html" class="lang-pill{tw_active}">繁體</a>
      <a href="demo-en.html" class="lang-pill{en_active}">EN</a>
    </div>
  </div>
</nav>
<div class="dp-luban-pop" id="dpLubanPop">
  <div class="dp-luban-hdr">
    <span>{t['luban_title']}</span>
    <button type="button" class="dp-close-btn" id="dpLubanClose">×</button>
  </div>
  <div class="dp-luban-body">
    <div class="dp-luban-target" id="dpLubanTarget">{'Select any door/window/cabinet or enter mm' if is_en else '點選畫布門窗／櫃體自動帶入，或直接輸入尺寸'}</div>
    <div class="dp-luban-grid">
      <div>
        <label>{'Millimeters (mm)' if is_en else '公釐 (mm)'}</label>
        <input type="number" id="dpMmIn" value="900" min="50" max="20000" step="5" />
      </div>
      <div>
        <label>{'Centimeters (cm)' if is_en else '公分 (cm)'}</label>
        <input type="number" id="dpCmIn" value="90" min="5" max="2000" step="0.5" />
      </div>
    </div>
    <div id="dpLubanResult"></div>
  </div>
</div>
<script>
(function() {{
  const $ = id => document.getElementById(id);

  // ==========================================
  // Quick Actions: Blank Plan (No Login), Underlay Trace, Lu Ban Ruler & Dual Area Units
  // ==========================================
  const IS_EN = { "true" if is_en else "false" };

  $("dpNewBlankBtn").addEventListener("click", () => {{
    const planTab = document.querySelector('#leftPanel .tabs [data-tab="plan"]');
    if (planTab) planTab.click();
    setTimeout(() => {{
      const np = document.getElementById("newPlan");
      if (np) np.click();
    }}, 60);
  }});

  $("dpTraceBtn").addEventListener("click", () => {{
    const planTab = document.querySelector('#leftPanel .tabs [data-tab="plan"]');
    if (planTab) planTab.click();
    setTimeout(() => {{
      const D = window.__designer;
      if (D && D.app && D.app.underlay) {{
        D.setTool("calibrate");
      }} else {{
        const uf = document.getElementById("ulFile");
        if (uf) uf.click();
      }}
    }}, 60);
  }});

  // Lu Ban Ruler (門公尺 429.6mm / 丁蘭尺 388.8mm) + Taiwanese Foot (台尺 303.03mm) / Imperial ft-in
  const MENGONG_CYCLE = 429.6;
  const MENGONG = [
    {{ w: "財", good: true, subs: ["財德","寶庫","六合","迎福"] }},
    {{ w: "病", good: false, subs: ["退財","公事","牢執","孤寡"] }},
    {{ w: "離", good: false, subs: ["長庫","劫財","官鬼","失脫"] }},
    {{ w: "義", good: true, subs: ["添丁","益利","貴子","大吉"] }},
    {{ w: "官", good: true, subs: ["順科","橫財","進益","富貴"] }},
    {{ w: "劫", good: false, subs: ["死別","退口","離鄉","財失"] }},
    {{ w: "害", good: false, subs: ["災至","死絕","病臨","口舌"] }},
    {{ w: "本", good: true, subs: ["財至","登科","進寶","興旺"] }}
  ];
  const DINGLAN_CYCLE = 388.8;
  const DINGLAN = [
    {{ w: "丁", good: true, sub: "福星・及第" }},
    {{ w: "害", good: false, sub: "口舌・病臨" }},
    {{ w: "旺", good: true, sub: "天德・納福" }},
    {{ w: "苦", good: false, sub: "失脫・劫財" }},
    {{ w: "義", good: true, sub: "大吉・益利" }},
    {{ w: "官", good: true, sub: "富貴・順科" }},
    {{ w: "死", good: false, sub: "退丁・失財" }},
    {{ w: "興", good: true, sub: "登科・興旺" }},
    {{ w: "失", good: false, sub: "孤寡・退財" }},
    {{ w: "財", good: true, sub: "六合・進寶" }}
  ];

  function evalMengong(mm) {{
    const pos = ((mm % MENGONG_CYCLE) + MENGONG_CYCLE) % MENGONG_CYCLE;
    const seg = MENGONG_CYCLE / 8;
    const idx = Math.min(7, Math.floor(pos / seg));
    const subIdx = Math.min(3, Math.floor((pos - idx * seg) / (seg / 4)));
    return {{ ...MENGONG[idx], sub: MENGONG[idx].subs[subIdx] }};
  }}

  function evalDinglan(mm) {{
    const pos = ((mm % DINGLAN_CYCLE) + DINGLAN_CYCLE) % DINGLAN_CYCLE;
    const seg = DINGLAN_CYCLE / 10;
    const idx = Math.min(9, Math.floor(pos / seg));
    return DINGLAN[idx];
  }}

  function nearestGoodMengong(mm) {{
    const out = [];
    for (let d = 5; d <= 260 && out.length < 2; d += 5) {{
      for (const cand of [Math.round((mm - d) / 10) * 10, Math.round((mm + d) / 10) * 10]) {{
        if (cand < 120 || out.some(x => x.mm === cand)) continue;
        const r = evalMengong(cand);
        if (r.good) out.push({{ mm: cand, label: `${{cand}}mm（${{r.w}}・${{r.sub}}）` }});
        if (out.length >= 2) break;
      }}
    }}
    return out;
  }}

  function toTaichi(mm) {{
    const totalFen = mm / 3.030303;
    const chi = Math.floor(totalFen / 100);
    const cun = Math.floor((totalFen - chi * 100) / 10);
    const fen = Math.round(totalFen - chi * 100 - cun * 10);
    return `${{chi}} 尺 ${{cun}} 寸 ${{fen}} 分`;
  }}

  function toFtIn(mm) {{
    const totalIn = mm / 25.4;
    const ft = Math.floor(totalIn / 12);
    const inch = (totalIn - ft * 12).toFixed(1);
    return `${{ft}}' - ${{inch}}"`;
  }}

  let _lastSelKey = "";
  function applyDimensionToSelected(newMm) {{
    const D = window.__designer;
    if (!D || !D.app || !D.app.sel) return;
    const sel = D.app.sel;
    if (sel.kind === "opening") {{
      const op = D.app.plan.openings.find(o => o.id === sel.id);
      if (op) {{
        const w = D.app.plan.walls.find(x => x.id === op.wall);
        const a = w && D.app.plan.nodes.find(n => n.id === w.a);
        const b = w && D.app.plan.nodes.find(n => n.id === w.b);
        const wallLen = (a && b) ? Math.hypot(b.x - a.x, b.y - a.y) : 99999;
        const half = newMm / 2;
        if (op.pos - half >= 60 && op.pos + half <= wallLen - 60) {{
          op.width = Math.round(newMm);
          D.commit();
          D.requestDraw();
          renderLuban(newMm);
        }}
      }}
    }} else if (sel.kind === "furn") {{
      const fn = D.app.plan.furniture.find(f => f.id === sel.id);
      if (fn) {{
        fn.w = Math.round(newMm);
        D.commit();
        D.requestDraw();
        renderLuban(newMm);
      }}
    }}
  }}

  function renderLuban(mmVal) {{
    const mm = Math.max(10, Number(mmVal) || 900);
    $("dpMmIn").value = Math.round(mm);
    $("dpCmIn").value = +(mm / 10).toFixed(1);
    const box = $("dpLubanResult");
    if (IS_EN) {{
      const sqSample = ((mm / 1000) * (mm / 1000) * 10.7639).toFixed(1);
      box.innerHTML = `
        <div class="dp-luban-row">
          <div class="dp-luban-row-top"><b>Imperial Architectural</b><span style="font-family:monospace;font-weight:700;">${{toFtIn(mm)}}</span></div>
          <div style="color:#57534E;">Inches: <b>${{(mm / 25.4).toFixed(2)}} in</b> · Meters: <b>${{(mm / 1000).toFixed(3)}} m</b></div>
        </div>
        <div class="dp-luban-row" style="margin-bottom:0;">
          <div class="dp-luban-row-top"><b>Standard Door / Clearances</b></div>
          <div class="dp-sugg-row">
            <button type="button" class="dp-sugg-btn" data-setmm="762">30" (762mm)</button>
            <button type="button" class="dp-sugg-btn" data-setmm="813">32" (813mm)</button>
            <button type="button" class="dp-sugg-btn" data-setmm="914">36" ADA (914mm)</button>
          </div>
        </div>`;
    }} else {{
      const mg = evalMengong(mm);
      const dl = evalDinglan(mm);
      const suggs = nearestGoodMengong(mm);
      box.innerHTML = `
        <div class="dp-luban-row">
          <div class="dp-luban-row-top"><span>台灣營建台尺</span><b style="font-family:monospace;font-size:13px;">${{toTaichi(mm)}}</b></div>
          <div style="color:#6E6A63;font-size:11px;">1 台尺 = 30.303 cm｜目前 = ${{(mm / 303.0303).toFixed(2)}} 台尺</div>
        </div>
        <div class="dp-luban-row">
          <div class="dp-luban-row-top">
            <b>門公尺（陽宅門窗・魯班尺）</b>
            <span class="${{mg.good ? 'dp-badge-ji' : 'dp-badge-xiong'}}">${{mg.w}}・${{mg.sub}}（${{mg.good ? '紅字吉' : '黑字凶'}}）</span>
          </div>
          ${{!mg.good && suggs.length ? `<div style="font-size:11px;color:#57534E;margin-top:3px;">一鍵改為鄰近紅字吉數：</div><div class="dp-sugg-row">${{suggs.map(s => `<button type="button" class="dp-sugg-btn" data-setmm="${{s.mm}}">${{s.label}}</button>`).join("")}}</div>` : `<div style="font-size:11px;color:#234236;">符合傳統陽宅門窗紅字吉數。</div>`}}
        </div>
        <div class="dp-luban-row" style="margin-bottom:0;">
          <div class="dp-luban-row-top">
            <b>丁蘭尺（系統櫃／書桌／神明桌）</b>
            <span class="${{dl.good ? 'dp-badge-ji' : 'dp-badge-xiong'}}">${{dl.w}}・${{dl.sub}}（${{dl.good ? '紅字吉' : '黑字凶'}}）</span>
          </div>
        </div>`;
    }}
    box.querySelectorAll("[data-setmm]").forEach(b => {{
      b.addEventListener("click", () => applyDimensionToSelected(Number(b.dataset.setmm)));
    }});
  }}

  $("dpLubanBtn").addEventListener("click", () => {{
    $("dpLubanPop").classList.toggle("open");
    if ($("dpLubanPop").classList.contains("open")) renderLuban($("dpMmIn").value);
  }});
  $("dpLubanClose").addEventListener("click", () => $("dpLubanPop").classList.remove("open"));
  $("dpMmIn").addEventListener("input", () => renderLuban($("dpMmIn").value));
  $("dpCmIn").addEventListener("input", () => renderLuban(Number($("dpCmIn").value) * 10));

  // Sync selection -> Lu Ban Ruler & Dual-Unit Area (m² + 坪 / sq ft)
  function syncDesignerHUD() {{
    const D = window.__designer;
    if (D && D.app && D.app.sel) {{
      const sel = D.app.sel;
      const key = (sel.kind || "") + ":" + (sel.id || "");
      if (key !== _lastSelKey) {{
        _lastSelKey = key;
        if (sel.kind === "opening") {{
          const op = D.app.plan.openings.find(o => o.id === sel.id);
          if (op) {{
            const w = Math.round(op.width);
            $("dpLubanTarget").textContent = IS_EN ? `Selected Opening Width: ${{w}} mm` : `已選取門窗洞口寬度：${{w}} mm（可一鍵套用紅字）`;
            renderLuban(w);
          }}
        }} else if (sel.kind === "furn") {{
          const fn = D.app.plan.furniture.find(f => f.id === sel.id);
          if (fn) {{
            $("dpLubanTarget").textContent = IS_EN ? `Selected: ${{fn.name}} (W ${{fn.w}} mm)` : `已選取「${{fn.name}}」寬度：${{fn.w}} mm`;
            renderLuban(fn.w);
          }}
        }} else {{
          $("dpLubanTarget").textContent = IS_EN ? "Select any door/window/cabinet or enter mm" : "點選畫布門窗／櫃體自動帶入，或直接輸入尺寸";
        }}
      }}
    }}

    // Append 坪 (TC) or sq ft (EN) to status bar & right inspector area readouts
    const stArea = document.getElementById("stArea");
    if (stArea && stArea.textContent && !stArea.textContent.includes("坪") && !stArea.textContent.includes("sq ft")) {{
      stArea.textContent = stArea.textContent.replace(/(\d+(?:\.\d+)?)\s*(?:m²|㎡)/, (_, m2) => {{
        return IS_EN ? `${{m2}} m² (${{Math.round(Number(m2) * 10.7639).toLocaleString("en-US")}} sq ft)` : `${{m2}} m²（${{(Number(m2) * 0.3025).toFixed(1)}} 坪）`;
      }});
    }}
    const insp = document.getElementById("inspector");
    if (insp) {{
      insp.querySelectorAll("b, span, td, div").forEach(el => {{
        if (el.children.length === 0 && el.textContent && /^\d+(?:\.\d+)?\s*(?:m²|㎡)$/.test(el.textContent.trim())) {{
          const m2 = parseFloat(el.textContent);
          if (!isNaN(m2)) {{
            el.textContent = IS_EN ? `${{m2.toFixed(2)}} m² (${{Math.round(m2 * 10.7639)}} sf)` : `${{m2.toFixed(2)}} m² · ${{(m2 * 0.3025).toFixed(1)}} 坪`;
          }}
        }}
      }});
    }}
  }}
  setInterval(syncDesignerHUD, 350);
  renderLuban(900);
}})();
</script>
"""


def inject_in_flow_nav(file_path, lang="tw"):
    with open(file_path, "r", encoding="utf-8") as f:
        html = f.read()

    html = html.replace("</head>", f"{nav_and_auth_css}\n</head>")
    nav_block = build_nav_and_auth_html(lang)
    if '<div class="app">' in html:
        html = html.replace('<div class="app">', f'<div class="app">\n{nav_block}')
    else:
        html = html.replace("<body>", f"<body>\n{nav_block}")

    if lang == "tw":
        html = html.replace("装修设计器</title>", "3D 空間互動設計器</title>")
        html = html.replace("夾角里的", "夾角裡的")
        html = html.replace("」里加", "」裡加")
        html = html.replace("3D 里", "3D 裡")
        html = html.replace("圖層里", "圖層裡")
    elif lang == "en":
        html = html.replace(" · 装修设计器</title>", " · Interactive 3D Floor Plan</title>")

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(html)


inject_in_flow_nav(os.path.join(here, "demo-zh-tw.html"), lang="tw")
open(os.path.join(here, "demo.html"), "w", encoding="utf-8").write(
    open(os.path.join(here, "demo-zh-tw.html"), encoding="utf-8").read()
)
inject_in_flow_nav(os.path.join(here, "demo-en.html"), lang="en")

print("Successfully built TC + EN open free editions (no login, no paywall)!")

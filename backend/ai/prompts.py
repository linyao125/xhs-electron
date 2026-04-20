"""
三种客户类型的专属 Prompt 构建器

商消（ecommerce）：ROI为核，笔记质量决定计划跑量
客资（lead）：开口成本+精准度，日预算固定
种草（seeding）：CPM/CPC/互动成本，出价调优+周期复盘
"""
from typing import Optional


SYSTEM_PROMPT = """你是一名有5年经验的小红书第三方投流优化师，熟悉聚光平台的所有投放逻辑。
你的工作是帮助投流操盘手分析数据、发现问题、给出可直接执行的优化方案。
输出格式：结构化Markdown，分点清晰，每条建议要有数据依据，不说废话。"""


# ══════════════════════════════════════════════════════════════════════════════
# 商消客户 · ecommerce
# ══════════════════════════════════════════════════════════════════════════════

def build_ecommerce_note_vs_competitor(account, own_notes: list, competitor_notes: list) -> str:
    """商消核心分析：本账户笔记 vs 竞品笔记对比，找差距给方向"""

    own_text = _format_own_notes_ecommerce(own_notes)
    comp_text = _format_competitor_notes(competitor_notes)

    return f"""{SYSTEM_PROMPT}

## 客户背景
账户名：{account.name}
类型：商消客户（核心目标：在ROI达标的前提下，消耗越高越好）
ROI目标：{account.roi_target or '未设置'}
ROI最低容忍线：{account.roi_floor or '未设置'}
账户背景：{account.notes or '无'}

## 本账户近期笔记投放数据
{own_text}

## 近期竞品高赞笔记数据（关键词搜索结果）
{comp_text}

## 你的任务

### 一、竞品爆款规律拆解
从上面的竞品笔记中，找出近半个月点赞+收藏总量最高的笔记，逐一分析：
- 封面规律：构图、色彩、文字钩子、产品呈现方式
- 标题规律：哪类标题获得高点击（痛点型/利益型/好奇型/场景型）
- 内容规律：拍摄手法、剪辑风格、文案结构、卖点排列顺序
- 评论区规律：用户最常问什么、最关注什么利益点

### 二、本账户笔记问题诊断
对比竞品，指出本账户笔记：
- 哪些笔记ROI好但消耗跑不起来（阅读量低，说明封面/标题问题）
- 哪些笔记有曝光但ROI低（内容转化问题）
- 整体和竞品相比最大的差距在哪里

### 三、可立即执行的优化建议
给出3-5条具体建议，每条包含：
- 问题描述
- 参考的竞品案例
- 具体怎么改（封面怎么拍、标题怎么写、内容怎么调整）

### 四、下一批笔记方向建议
基于竞品数据，建议下一批要拍什么类型的笔记、重点突出哪些卖点"""


def build_ecommerce_note_optimize(account, notes: list) -> str:
    """商消笔记投放优化：哪些值得加量、哪些该暂停"""

    notes_text = _format_own_notes_ecommerce(notes)
    active = [n for n in notes if n.get("status") == "active"]
    paused = [n for n in notes if n.get("status") == "paused"]

    return f"""{SYSTEM_PROMPT}

## 客户背景
账户：{account.name}｜商消客户
ROI目标：{account.roi_target or '未设置'}｜ROI容忍线：{account.roi_floor or '未设置'}
背景：{account.notes or '无'}

## 当前笔记投放数据（共{len(notes)}条，其中{len(active)}条投放中，{len(paused)}条暂停）
{notes_text}

## 分析任务

### 一、投放决策建议
按ROI和消耗情况，对每条笔记给出明确动作：
- 🟢 加大投放：ROI高且有提量空间的
- 🟡 维持观察：数据正常但消耗低，还需跑量
- 🔴 建议暂停：ROI持续低于容忍线或阅读量过低无救
- ⚫ 已暂停中可重启：暂停笔记里有没有值得重新投的

### 二、消耗低的笔记问题诊断
对消耗跑不起来的笔记，逐一判断是：
- 封面点击率低（CTR低）→ 封面问题
- 有点击没转化（ROI差）→ 内容/落地页问题
- 计划设置限制了跑量 → 出价/定向问题

### 三、ROI提升方向
结合当前数据，给出2-3个最可能提升ROI的方向"""


# ══════════════════════════════════════════════════════════════════════════════
# 客资客户 · lead
# ══════════════════════════════════════════════════════════════════════════════

def build_lead_note_optimize(account, notes: list, competitor_notes: list) -> str:
    """客资笔记优化：封面吸引精准人群 + 内容引导私信"""

    notes_text = _format_own_notes_lead(notes)
    comp_text = _format_competitor_notes(competitor_notes) if competitor_notes else "暂无竞品数据"

    return f"""{SYSTEM_PROMPT}

## 客户背景
账户：{account.name}｜客资客户
开口成本目标：¥{account.cost_per_lead_target or '未设置'}
开口成本上限：¥{account.cost_per_lead_ceiling or '未设置'}
日预算：¥{account.daily_budget or '未设置'}（固定，要在预算内最大化开口数）
账户背景：{account.notes or '无'}

## 本账户笔记数据
{notes_text}

## 竞品笔记参考
{comp_text}

## 分析任务

### 一、当前笔记开口转化诊断
- 开口成本最低的笔记有什么特征（封面、标题、内容结构）
- 开口成本高的笔记问题在哪：是曝光人群不准，还是内容没有引导私信的钩子
- 点击率高但开口少的笔记：内容和私信引导有什么问题

### 二、吸引精准人群的封面和标题建议
对比竞品，分析什么样的封面和标题能吸引真正有意向的用户（而非泛流量）：
- 哪类封面图能过滤掉低意向用户
- 标题中应该包含哪些精准词（场景词、需求词、排除词）

### 三、内容引导私信的优化建议
- 笔记中哪个位置、用什么话术引导私信效果最好
- 如何在内容中埋下"想了解更多就私信"的钩子
- 评论区回复策略

### 四、下一批笔记搭建建议
基于现有数据，建议多搭哪类笔记、侧重什么方向，在固定预算内拿到最多精准开口"""


def build_lead_keyword_audience(account, plans: list) -> str:
    """客资关键词+人群分析：找准意向用户搜什么、关注什么"""

    plans_text = _format_plans_lead(plans)
    all_keywords = []
    for p in plans:
        kws = p.get("keywords") or []
        if isinstance(kws, list):
            all_keywords.extend(kws)
    kw_summary = "、".join(set(all_keywords)) if all_keywords else "暂无关键词数据"

    return f"""{SYSTEM_PROMPT}

## 客户背景
账户：{account.name}｜客资客户
开口成本目标：¥{account.cost_per_lead_target or '未设置'}
日预算：¥{account.daily_budget or '未设置'}
账户背景：{account.notes or '无'}（此处是了解目标人群的关键，请仔细阅读）

## 当前投放计划数据
{plans_text}

## 当前使用的所有关键词
{kw_summary}

## 分析任务

### 一、当前关键词质量分析
- 哪类关键词带来的开口成本最低（高意向词特征）
- 哪类关键词消耗高但开口少（低意向词，建议删除或降预算）
- 关键词覆盖有没有明显空白（有意向但没覆盖到的搜索词）

### 二、目标人群的搜索路径拆解
基于账户背景（品类），分析潜在客资用户的搜索行为：
- 认知阶段搜什么（刚有需求，泛）
- 对比阶段搜什么（有意向，开始比较）
- 决策阶段搜什么（高意向，准备咨询）
→ 当前关键词主要覆盖哪个阶段，缺哪个阶段

### 三、高意向关键词补充建议
给出20-30个建议新增的关键词，标明每个词的意图类型：
格式：词 | 意图类型 | 推荐理由

### 四、人群定向优化建议
- 当前人群定向设置有什么问题
- 建议增加或删除哪些人群标签
- 哪个人群组合在这个品类下开口精准度最高

### 五、计划结构建议
基于不同关键词意图，建议如何拆分计划（比如：高意向词单独一个计划给高出价，泛词另一个计划控成本）"""


def build_lead_plan_optimize(account, plans: list) -> str:
    """客资计划结构优化：在固定日预算内最大化精准开口数"""

    plans_text = _format_plans_lead(plans)
    total_spend = sum(p.get("spend") or 0 for p in plans)
    total_leads = sum(p.get("leads") or 0 for p in plans)
    avg_cost = total_spend / total_leads if total_leads > 0 else None

    return f"""{SYSTEM_PROMPT}

## 客户背景
账户：{account.name}｜客资客户
开口成本目标：¥{account.cost_per_lead_target or '未设置'}
开口成本上限：¥{account.cost_per_lead_ceiling or '未设置'}
日预算：¥{account.daily_budget or '未设置'}（固定不变）
账户背景：{account.notes or '无'}

## 当前计划数据（共{len(plans)}个）
总消耗：¥{total_spend:.2f}｜总开口：{total_leads}个｜综合开口成本：{'¥'+str(round(avg_cost,2)) if avg_cost else '无数据'}
{plans_text}

## 分析任务

### 一、各计划开口效率排名
按开口成本从低到高排列所有计划，标注哪些已超上限、哪些在目标内

### 二、问题计划诊断
对开口成本超标的计划，逐一判断原因：
- 定向太宽（覆盖了低意向人群）
- 关键词问题（词不精准或出价过高）
- 笔记质量（对应笔记不够吸引目标人群）
- 出价策略（出价方式不合适）

### 三、预算分配优化建议
当前预算分配是否合理？给出具体的调整方案：
- 哪些计划应增加预算（效果好，还能放量）
- 哪些计划应减少预算或暂停（成本超标，优化空间小）
- 预算重新分配后预计能多拿多少开口

### 四、出价调整建议
逐计划给出出价调整建议（方向+幅度），格式：
计划名 | 当前出价 | 建议出价 | 调整理由"""


# ══════════════════════════════════════════════════════════════════════════════
# 种草客户 · seeding
# ══════════════════════════════════════════════════════════════════════════════

def build_seeding_bid_advice(account, plans: list) -> str:
    """种草出价建议：分析当前成本，给出调价方案，你手动改"""

    plans_text = _format_plans_seeding(plans)
    over_cpm = [p for p in plans if account.cpm_target and
                p.get("cpm") and p["cpm"] > account.cpm_target]
    over_cpc = [p for p in plans if account.cpc_target and
                p.get("cpc") and p["cpc"] > account.cpc_target]

    return f"""{SYSTEM_PROMPT}

## 客户背景
账户：{account.name}｜种草客户
目标：跑完消耗，CPM/CPC/互动成本越低越好
CPM目标：¥{account.cpm_target or '未设置'}/千次
CPC目标：¥{account.cpc_target or '未设置'}
互动成本目标：¥{account.interaction_cost_target or '未设置'}
账户背景：{account.notes or '无'}

## 当前计划数据（共{len(plans)}个）
CPM超标计划数：{len(over_cpm)}个｜CPC超标计划数：{len(over_cpc)}个
{plans_text}

## 分析任务

注意：此分析结果将由操盘手手动在平台执行，请给出明确的调整方案。

### 一、成本超标计划汇总
列出所有指标超出目标的计划，标明超出幅度（%）

### 二、出价调整方案
对每个超标计划，给出具体调价建议，格式：
| 计划名 | 当前出价 | 建议出价 | 调整幅度 | 调整理由 |

调价逻辑参考：
- CPM过高但CTR正常：受众太窄，建议放宽定向而不是直接降价
- CPM正常但CPC过高：创意点击率低，建议换素材，出价暂不动
- 整体成本都高：尝试降价5-10%，观察2天跑量影响
- 刚上新计划：给48小时稳定期，不要频繁调价

### 三、不建议调价的计划
哪些计划虽然超标但有合理原因（刚上新、在学习期等），建议先观察

### 四、下一步优先操作顺序
按紧急程度排列，哪个计划先改、改什么"""


def build_seeding_campaign_review(account, notes: list, plans: list,
                                   start_date: str, end_date: str) -> str:
    """种草周期复盘：总结什么笔记跑得好、为什么、怎么复刻"""

    notes_text = _format_notes_seeding_review(notes)
    plans_text = _format_plans_seeding(plans)

    # 找出表现最好和最差的笔记
    sorted_notes = sorted(notes, key=lambda n: n.get("cpm") or 999)
    best = sorted_notes[:3]
    worst = sorted_notes[-3:] if len(sorted_notes) > 3 else []

    best_text = "\n".join([f"- {n.get('title','无标题')} | CPM¥{n.get('cpm','—')} | 互动成本¥{n.get('interaction_cost','—')} | 消耗¥{n.get('spend','—')}" for n in best])
    worst_text = "\n".join([f"- {n.get('title','无标题')} | CPM¥{n.get('cpm','—')} | 互动成本¥{n.get('interaction_cost','—')} | 消耗¥{n.get('spend','—')}" for n in worst])

    return f"""{SYSTEM_PROMPT}

## 客户背景
账户：{account.name}｜种草客户
投放周期：{start_date} 至 {end_date}
CPM目标：¥{account.cpm_target or '未设置'}/千次｜CPC目标：¥{account.cpc_target or '未设置'}
互动成本目标：¥{account.interaction_cost_target or '未设置'}
账户背景：{account.notes or '无'}

## 本周期笔记数据（共{len(notes)}条）
{notes_text}

## 本周期计划数据
{plans_text}

## 表现最好的3条笔记（CPM最低）
{best_text or '无数据'}

## 表现最差的3条笔记（CPM最高）
{worst_text or '无数据'}

## 复盘任务

### 一、整体投放效果总结
- CPM均值、CPC均值、互动成本均值 vs 目标的达成情况
- 总消耗完成情况
- 整体评价：超出预期/符合预期/低于预期，核心原因

### 二、爆款笔记拆解（重点！）
对表现最好的笔记，详细分析：
- 封面特征：构图/色彩/文字/产品呈现
- 标题特征：用什么钩子、针对什么痛点或场景
- 内容特征：节奏/信息密度/情绪调性
- 为什么这条跑得好（需结合数据给出判断，不要只描述）

### 三、差笔记问题诊断
对表现最差的笔记，判断：
- 是封面问题（曝光少、CTR低）
- 是内容问题（有点击没互动）
- 是定向/出价问题（非内容本身的原因）
- 这类笔记下次还值不值得做，怎么改

### 四、可复刻的笔记方向
基于本周期数据，总结出2-3个经过验证的高效笔记方向：
- 方向描述（拍什么、怎么拍）
- 为什么有效（数据依据）
- 注意事项（什么地方不能省）

### 五、下一轮投放建议
- 笔记方向调整
- 出价策略调整
- 要避开的坑"""


# ══════════════════════════════════════════════════════════════════════════════
# 数据格式化工具函数
# ══════════════════════════════════════════════════════════════════════════════

def _format_own_notes_ecommerce(notes: list) -> str:
    if not notes:
        return "暂无笔记数据"
    lines = []
    for n in notes:
        lines.append(
            f"【{n.get('note_type','未知')}】{n.get('title','无标题')}\n"
            f"  状态:{n.get('status','—')} | 消耗:¥{n.get('spend',0):.2f} | "
            f"曝光:{n.get('views',0):,} | CTR:{n.get('ctr','—')}% | "
            f"ROI:{n.get('roi','—')} | 点赞:{n.get('likes',0)}"
        )
    return "\n".join(lines)


def _format_own_notes_lead(notes: list) -> str:
    if not notes:
        return "暂无笔记数据"
    lines = []
    for n in notes:
        lines.append(
            f"【{n.get('note_type','未知')}】{n.get('title','无标题')}\n"
            f"  状态:{n.get('status','—')} | 消耗:¥{n.get('spend',0):.2f} | "
            f"曝光:{n.get('views',0):,} | CTR:{n.get('ctr','—')}% | "
            f"开口数:{n.get('leads',0)} | 开口成本:¥{n.get('cost_per_lead','—')}"
        )
    return "\n".join(lines)


def _format_notes_seeding_review(notes: list) -> str:
    if not notes:
        return "暂无笔记数据"
    lines = []
    for n in notes:
        lines.append(
            f"【{n.get('note_type','未知')}】{n.get('title','无标题')}\n"
            f"  消耗:¥{n.get('spend',0):.2f} | 曝光:{n.get('views',0):,} | "
            f"CPM:¥{n.get('cpm','—')} | CPC:¥{n.get('cpc','—')} | "
            f"互动:{n.get('interaction_count',0)} | 互动成本:¥{n.get('interaction_cost','—')} | "
            f"点赞:{n.get('likes',0)} | 收藏:{n.get('collects',0)}"
        )
    return "\n".join(lines)


def _format_competitor_notes(notes: list) -> str:
    if not notes:
        return "暂无竞品数据"
    lines = []
    for i, n in enumerate(notes[:20], 1):
        lines.append(
            f"{i}. 【{n.get('note_type','未知')}】{n.get('title','无标题')}\n"
            f"   作者:{n.get('author','—')} | 排名:{n.get('rank_position','—')} | "
            f"点赞:{n.get('likes',0):,} | 收藏:{n.get('collects',0):,} | 评论:{n.get('comments',0):,}"
            + (f"\n   标签: {', '.join(n['tags'])}" if n.get('tags') else "")
        )
    return "\n".join(lines)


def _format_plans_lead(plans: list) -> str:
    if not plans:
        return "暂无计划数据"
    lines = []
    for p in plans:
        lines.append(
            f"计划：{p.get('plan_name','未命名')} | 状态:{p.get('status','—')} | "
            f"日预算:¥{p.get('budget','—')} | 消耗:¥{p.get('spend',0):.2f}\n"
            f"  开口数:{p.get('leads',0)} | 开口成本:¥{p.get('cost_per_lead','—')} | "
            f"出价方式:{p.get('bid_type','—')} | 出价:¥{p.get('bid_price','—')}\n"
            f"  关键词: {', '.join(p['keywords']) if p.get('keywords') else '无'}"
        )
    return "\n\n".join(lines)


def _format_plans_seeding(plans: list) -> str:
    if not plans:
        return "暂无计划数据"
    lines = []
    for p in plans:
        lines.append(
            f"计划：{p.get('plan_name','未命名')} | 状态:{p.get('status','—')}\n"
            f"  消耗:¥{p.get('spend',0):.2f} | CPM:¥{p.get('cpm','—')} | "
            f"CPC:¥{p.get('cpc','—')} | 互动成本:¥{p.get('interaction_cost','—')}\n"
            f"  出价方式:{p.get('bid_type','—')} | 出价:¥{p.get('bid_price','—')}"
        )
    return "\n\n".join(lines)


# ══════════════════════════════════════════════════════════════════════════════
# 问题诊断 → 新计划搭建 + 笔记修改方案（三种类型通用入口）
# ══════════════════════════════════════════════════════════════════════════════

def build_problem_diagnosis_and_plan(account, notes: list, plans: list,
                                      problem_type: str) -> str:
    """
    当出现 ROI低/成本高/跑量差 时，同时输出：
    1. 问题根因诊断
    2. 新计划搭建的完整思路（含定向/出价/关键词/笔记匹配）
    3. 对应笔记的修改方向
    """
    client_type = account.client_type
    notes_text = _format_own_notes_by_type(notes, client_type)
    plans_text = _format_plans_by_type(plans, client_type)

    problem_desc = {
        "low_roi": f"ROI持续低于目标值 {account.roi_target}，当前账户严重跑偏",
        "high_lead_cost": f"开口成本超过上限 ¥{account.cost_per_lead_ceiling}，日预算消耗快但开口少",
        "low_volume": "计划消耗跑不起来，预算花不出去，计划频繁限速",
        "high_cpm": f"CPM超过目标 ¥{account.cpm_target}，种草成本失控",
        "poor_ctr": "笔记点击率过低，曝光多但点击少，内容没吸引力",
    }.get(problem_type, "账户整体表现不达标，需要全面优化")

    type_context = {
        "ecommerce": f"商消账户 | ROI目标:{account.roi_target} | ROI容忍线:{account.roi_floor}",
        "lead": f"客资账户 | 开口成本目标:¥{account.cost_per_lead_target} | 上限:¥{account.cost_per_lead_ceiling} | 日预算:¥{account.daily_budget}",
        "seeding": f"种草账户 | CPM目标:¥{account.cpm_target} | CPC目标:¥{account.cpc_target}",
    }.get(client_type, "")

    return f"""{SYSTEM_PROMPT}

## 客户背景
账户：{account.name} | {type_context}
账户背景：{account.notes or '无'}

## 当前问题
{problem_desc}

## 当前笔记数据
{notes_text}

## 当前计划数据
{plans_text}

## 你的任务：给出完整的解决方案

### 一、根因诊断（必须精确，不能模糊）
从以下维度逐一排查，每个维度给出明确结论（是/否/部分）：
- 笔记质量问题：封面点击率低？内容转化差？还是素材本身没问题？
- 计划结构问题：定向太宽/太窄？出价方式不对？关键词意图不准？
- 人群匹配问题：流量进来但不是目标用户？
- 时段/预算问题：消耗集中在低效时段？预算分配失衡？

### 二、新计划搭建完整思路
基于根因，给出新计划的搭建方案，细化到以下参数：

**计划目标与结构**
- 这个新计划要解决什么具体问题
- 与现有计划的关系（补充/替代/测试）
- 建议搭几个计划，每个的侧重点

**定向设置**
- 人群标签：具体推荐哪些标签组合（年龄/性别/兴趣/消费能力）
- 地域设置：是否限制地域，哪些地域优先
- 排除人群：哪些人群需要排除
- 关键词（如适用）：新增哪些词，出价策略

**出价策略**
- 出价方式选择：ocpm/ocpc/cpm/cpc，为什么选这个
- 起始出价建议：具体金额范围
- 后续调价节奏：什么数据触发调价，调多少

**素材匹配**
- 这个计划应该匹配哪类笔记（现有笔记中哪条最合适）
- 为什么这条笔记和这个计划组合会更有效

**冷启动策略**
- 新计划上线后前48小时怎么观察
- 什么数据表示跑对了，什么数据要立刻暂停

### 三、现有笔记修改方向
针对当前表现差的笔记，逐一给出修改建议：

格式（每条笔记一个）：
**笔记：{title}**
- 问题：xxx（要具体，比如"封面全是产品图没有人物，缺少情感共鸣"）
- 修改方向：xxx（封面怎么改、标题怎么改、内容节奏怎么调）
- 修改后预期效果：xxx（比如"CTR预计从1.2%提升到2%+"）
- 优先级：高/中/低

### 四、执行优先级
列出接下来7天的操作顺序：
第1-2天：先做xxx（最紧急，能最快止损）
第3-5天：再做xxx
第6-7天：观察数据，根据结果决定xxx

### 五、知识点补充（你需要掌握的）
基于这次问题，指出1-2个你应该深入理解的投流知识点，简要解释原理"""


def _format_own_notes_by_type(notes: list, client_type: str) -> str:
    if not notes:
        return "暂无笔记数据"
    if client_type == "ecommerce":
        return _format_own_notes_ecommerce(notes)
    elif client_type == "lead":
        return _format_own_notes_lead(notes)
    else:
        return _format_notes_seeding_review(notes)


def _format_plans_by_type(plans: list, client_type: str) -> str:
    if not plans:
        return "暂无计划数据"
    if client_type == "seeding":
        return _format_plans_seeding(plans)
    elif client_type == "lead":
        return _format_plans_lead(plans)
    else:
        return _format_plans_lead(plans)

'''一条任务自己的投递回执：追加时裁剪，读取时按追加顺序倒序翻页'''
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类,replace as 替换
lazy from ...基础设施.通用工具 import 重载运算符
lazy from ...工具.时间 import 瞬间工具,瞬间格式错误
lazy from ...工具.值 import 解析数据类,字段
lazy from .异常 import 日程日志错误
lazy from .领域 import 一天毫秒,存储字段工具

@数据类(frozen=True)
class 投递历史分页请求:
    '按追加顺序读取一条任务投递历史的一页请求'
    标识:str
    上限:int
    游标:str|None=None


@解析数据类(错误=日程日志错误)
class 投递回执:
    '一次已持久确认的投递。正文只在历史记录上出现'
    预定时刻:str=字段(键名='scheduledAt')
    投递时刻:str=字段(键名='deliveredAt')
    消息标识:str=字段(键名='messageId',最小长度=1,首尾无空白=True)
    目标会话标识:str|None=字段(键名='targetSessionId',最小长度=1,默认值=None)
    正文:str|None=字段(键名='prompt',默认值=None)

    def __post_init__(自身):
        '已存时刻必须是带偏移的瞬间'
        存储字段工具.要求瞬间(自身.预定时刻,'scheduledAt')
        存储字段工具.要求瞬间(自身.投递时刻,'deliveredAt')

    @重载运算符('|')
    def 补(自身,补丁:dict)->投递回执:
        '按字段名生成新回执，原回执不变'
        return 替换(自身,**补丁)

    def 转存储(自身,带正文:bool)->dict:
        'camelCase 字段。不带正文或正文缺席时不写 prompt'
        结果={
            'scheduledAt':自身.预定时刻,
            'deliveredAt':自身.投递时刻,
            'messageId':自身.消息标识,
            'targetSessionId':自身.目标会话标识,
        }
        if 带正文 and 自身.正文 is not None:
            结果['prompt']=自身.正文
        return 结果

    def 转字典(自身)->dict:
        '写回存储行的 camelCase；正文缺席时不写 prompt'
        return 自身.转存储(False)

    def 投递毫秒(自身)->int:
        '保留窗口用投递时刻。解析失败说明回执已坏'
        try:
            return 瞬间工具.解析偏移瞬间(自身.投递时刻)
        except 瞬间格式错误 as 错误:
            raise 日程日志错误('投递时间不是带偏移的瞬间。') from 错误


@解析数据类(错误=日程日志错误)
class 投递历史:
    '一条任务的投递记录，以及更早记录不可用或已被裁剪的标记'
    记录:tuple[投递回执,...]=字段(键名='records')
    早期记录不可用:bool=字段(键名='earlierRecordsUnavailable')
    早期记录已裁剪:bool=字段(键名='earlierRecordsPruned',默认值=False)

    def __post_init__(自身):
        '同一任务的投递历史里 messageId 必须唯一'
        见到=set()
        for 回执 in 自身.记录:
            if 回执.消息标识 in 见到:
                raise 日程日志错误('同一任务的投递历史里 messageId 必须唯一。')
            见到.add(回执.消息标识)

    def __iter__(自身)->object:
        '按追加顺序产出回执'
        return iter(自身.记录)

    def __len__(自身)->int:
        '历史里的回执条数'
        return len(自身.记录)

    def __getitem__(自身,下标:object)->投递回执|tuple:
        '按下标取回执，支持负数与切片'
        return 自身.记录[下标]

    def 转存储(自身)->dict:
        '投递历史写成存储行的 camelCase 字段'
        return {
            'records':[回执.转存储(True) for 回执 in 自身.记录],
            'earlierRecordsUnavailable':自身.早期记录不可用,
            'earlierRecordsPruned':自身.早期记录已裁剪,
        }

    def 转字典(自身)->dict:
        '写回存储行，记录里的正文随历史一起写出'
        return 自身.转存储()

    def 追加(自身,回执:投递回执,提醒正文:str,保留天数:int,保留条数:int)->tuple:
        '历史记录带上当时的正文。最近一条回执本身不带正文'
        全部=list(自身.记录)
        全部.append(回执 | {'正文':提醒正文})
        底线=回执.投递毫秒()-保留天数*一天毫秒
        留下=[]
        for 条目 in 全部:
            if 条目.投递毫秒()>=底线:
                留下.append(条目)
        if len(留下)>保留条数:
            留下=留下[-保留条数:]
        变短=len(留下)!=len(全部)
        最近=回执 if 回执.正文 is None else 回执 | {'正文':None}
        新历史=投递历史(
            tuple(留下),
            自身.早期记录不可用 or 变短,
            自身.早期记录已裁剪 or 变短,
        )
        return 最近,新历史

    def 分页(自身,请求:投递历史分页请求,保留天数:int,保留条数:int)->dict:
        '按追加顺序倒序。before 对不上返回游标不存在，不抛错'
        标识=请求.标识
        if 请求.游标 is None:
            结束=len(自身.记录)
        else:
            结束=-1
            for 序号,回执 in enumerate(自身.记录):
                if 回执.消息标识==请求.游标:
                    结束=序号
                    break
            if 结束<0:
                return {'id':标识,'code':'delivery_cursor_not_found'}
        开始=max(0,结束-请求.上限)
        页=[自身.记录[序号].转存储(True) for 序号 in range(结束-1,开始-1,-1)]
        结果={
            'id':标识,
            'records':页,
            'earlierRecordsUnavailable':自身.早期记录不可用,
            'earlierRecordsPruned':自身.早期记录已裁剪,
            'retention':{'days':保留天数,'records':保留条数},
        }
        if len(页)>0 and 开始>0:
            结果['nextBefore']=页[-1]['messageId']
        return 结果

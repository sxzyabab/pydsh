'''主机日程的 v2 任务行、规范化校验和对象转换。能读 v1：旧的顶层 sessionId、缺目标、inactive'''
from __future__ import annotations
lazy from dataclasses import replace as 替换
lazy from hashlib import sha256 as 算sha256
lazy from ...基础设施.通用工具 import 重载运算符
lazy from ...工具.值 import 解析数据类,字段,字段要求工具
lazy from ...存储.存储域 import 域声明,域表,校验函数模式
lazy from ...工具.时间 import 瞬间工具,时间文本工具
lazy from .异常 import 日程日志错误
lazy from .领域 import 提醒记录,存储字段工具
lazy from .投递历史 import 投递回执,投递历史

_任务键={
    'record','sessionId','target','involvedSessionIds','status',
    'createdAt','updatedAt','lastDelivery','deliveryHistory','pendingDelivery',
}
_任务记录键=(
    'record','target','involvedSessionIds','status','deliveryHistory',
    'createdAt','updatedAt','lastDelivery','pendingDelivery',
)
_状态值=('active','paused','ended','inactive')


@解析数据类(错误=日程日志错误)
class 会话创建规格:
    '新会话创建参数。缺席字段不写进存储行'
    工作目录:str|None=字段(键名='cwd',最小长度=1,默认值=None)
    预设:str|None=字段(键名='agentPreset',最小长度=1,默认值=None)


@解析数据类(错误=日程日志错误)
class 已有会话目标:
    '投递到一个已有会话'
    会话标识:str=字段(键名='sessionId',最小长度=1)
    种类:str=字段(键名='kind',固定为='session')


@解析数据类(错误=日程日志错误)
class 复用新会话目标:
    '首次投递时新建一个会话，此后复用该会话'
    会话标识:str|None=字段(键名='sessionId',最小长度=1,默认值=None)
    创建规格:会话创建规格|None=字段(键名='create',默认值=None)
    种类:str=字段(键名='kind',固定为='new_once')

    @重载运算符('|')
    def 补(自身,补丁:dict)->复用新会话目标:
        '按字段名生成新目标，原目标不变'
        return 替换(自身,**补丁)


@解析数据类(错误=日程日志错误)
class 逐次新会话目标:
    '每次投递都新建一个会话'
    创建规格:会话创建规格=字段(键名='create')
    种类:str=字段(键名='kind',固定为='new')


@解析数据类(错误=日程日志错误)
class 待定投递:
    '逐次新会话目标已经开始创建时预留的会话身份'
    目标会话标识:str=字段(键名='targetSessionId',最小长度=1)


@解析数据类(错误=日程日志错误)
class 日程任务:
    '一条主机任务：提醒记录、投递目标、状态和投递记账'
    记录:提醒记录=字段(键名='record')
    目标:已有会话目标|复用新会话目标|逐次新会话目标=字段(键名='target')
    涉及会话标识:tuple[str,...]=字段(键名='involvedSessionIds',元素最小长度=1)
    状态:str=字段(键名='status')
    投递历史:投递历史=字段(键名='deliveryHistory')
    创建时刻:str|None=字段(键名='createdAt',默认值=None)
    更新时刻:str|None=字段(键名='updatedAt',默认值=None)
    最近投递:投递回执|None=字段(键名='lastDelivery',默认值=None)
    待定投递:待定投递|None=字段(键名='pendingDelivery',默认值=None)

    def __post_init__(自身):
        '最近投递不带正文；正文只在投递历史记录里出现'
        if 自身.最近投递 is not None and 自身.最近投递.正文 is not None:
            raise 日程日志错误('投递回执的字段不完整或含有未知字段。')

    @重载运算符('|')
    def 补(自身,补丁:dict)->日程任务:
        '按字段名生成新任务，原任务不变'
        return 替换(自身,**补丁)

    @classmethod
    def 从原始(类,已存:object)->日程任务:
        '把规范化后的存储行换回任务对象；忽略已知字段以外的键'
        if not isinstance(已存,dict):
            raise 日程日志错误('日程任务必须是对象，且含有 record，不能有未知字段。')
        有效={}
        for 键名 in _任务记录键:
            if 键名 in 已存:
                有效[键名]=已存[键名]
        return 类.解析(有效)

    def 最近时刻(自身)->str:
        '排序用：非活动任务按最近投递、更新、创建或预定时刻取最近一条'
        if 自身.最近投递 is not None:
            return 自身.最近投递.投递时刻
        if 自身.更新时刻 is not None:
            return 自身.更新时刻
        if 自身.创建时刻 is not None:
            return 自身.创建时刻
        return 自身.记录.预定时刻

    def 活动排序键(自身)->tuple:
        '排序用：活动任务按预定时刻再按 id'
        return (自身.记录.预定时刻,自身.记录.标识)

    def 标识排序键(自身)->str:
        '排序用：任务 id 升序'
        return 自身.记录.标识


class 任务存储工具:
    '任务行的校验与规范化。读 v1 或 v2 行，交回当前形状的 dict'
    @staticmethod
    def 默认会话标识(标识:str)->str:
        '没有旧绑定时用任务 id 的 sha256。读不分配会话，只算出同一个字符串'
        十六进制=算sha256(标识.encode('utf-8')).hexdigest()
        return 'session-schedule-'+十六进制

    @staticmethod
    def 校验目标(值:object)->已有会话目标|复用新会话目标|逐次新会话目标:
        '只解析已写在行里的目标，不在这里补 new_once 的会话标识'
        return 字段要求工具.解析联合(已有会话目标|复用新会话目标|逐次新会话目标,值,日程日志错误,'目标')

    @staticmethod
    def 补上目标(回执:投递回执,目标:已有会话目标|复用新会话目标|逐次新会话目标)->投递回执:
        '缺目标会话时，用任务目标上的会话补上。new 目标补不上'
        if 回执.目标会话标识 is not None:
            会话=回执.目标会话标识
        elif isinstance(目标,逐次新会话目标):
            raise 日程日志错误('发往新会话的投递必须写明目标会话。')
        else:
            会话=目标.会话标识
        return 回执 | {'目标会话标识':会话}

    @staticmethod
    def 校验已存任务(原始:object)->dict:
        '读 v1 或 v2 行，返回当前形状的 dict。失败是日志损坏'
        if (not isinstance(原始,dict) or not set(原始)<=_任务键
                or 'record' not in 原始):
            raise 日程日志错误('日程任务必须是对象，且含有 record，不能有未知字段。')
        记录=提醒记录.解析(原始['record']).转字典()
        有目标='target' in 原始
        if 有目标:
            目标=任务存储工具.校验目标(原始['target'])
            保存时有会话=(not isinstance(目标,逐次新会话目标)
                and 目标.会话标识 is not None)
            绑定成功=False
            绑定标识=None
        elif 'sessionId' in 原始:
            绑定标识=存储字段工具.要求会话标识(
                原始['sessionId'],'缺少目标时，已存的会话绑定必须是非空字符串。',
            )
            绑定成功=True
            目标=None
            保存时有会话=False
        else:
            绑定成功=False
            绑定标识=None
            目标=None
            保存时有会话=False
        if 目标 is None:
            if 绑定成功:
                目标=已有会话目标(绑定标识)
            else:
                目标=复用新会话目标(
                    任务存储工具.默认会话标识(记录['id']),会话创建规格(),
                )
            能补回执=绑定成功
        else:
            能补回执=保存时有会话
            if isinstance(目标,复用新会话目标) and 目标.会话标识 is None:
                目标=目标 | {'会话标识':任务存储工具.默认会话标识(记录['id'])}
        if 'lastDelivery' in 原始:
            最近=投递回执.解析(原始['lastDelivery'])
            if 最近.正文 is not None:
                raise 日程日志错误('投递回执的字段不完整或含有未知字段。')
        else:
            最近=None
        if 'deliveryHistory' in 原始:
            历史=投递历史.解析(原始['deliveryHistory'])
        else:
            历史=None
        待查=[]
        if 最近 is not None:
            待查.append(最近)
        if 历史 is not None:
            待查.extend(历史)
        for 回执 in 待查:
            if 回执.目标会话标识 is None and not 能补回执:
                raise 日程日志错误('没有现成目标的投递必须写明目标会话。')
        if 最近 is not None:
            最近=任务存储工具.补上目标(最近,目标)
        if 历史 is None:
            历史记录=() if 最近 is None else (最近,)
            历史=投递历史(历史记录,True,False)
        else:
            历史=投递历史(
                tuple(任务存储工具.补上目标(条目,目标) for 条目 in 历史),
                历史.早期记录不可用,
                历史.早期记录已裁剪,
            )
        if 'status' in 原始:
            状态=原始['status']
            if 状态 not in _状态值:
                raise 日程日志错误('status 必须是 active、paused、ended 或 inactive。')
            if 状态=='inactive':
                状态='ended'
        else:
            状态='active'
        if 'involvedSessionIds' in 原始:
            原始涉及=原始['involvedSessionIds']
            if not isinstance(原始涉及,list):
                raise 日程日志错误('involvedSessionIds 必须是数组。')
            涉及=[]
            for 条目 in 原始涉及:
                涉及.append(存储字段工具.要求会话标识(
                    条目,'involvedSessionIds 里的会话标识必须是非空字符串。',
                ))
        elif isinstance(目标,逐次新会话目标):
            涉及=[]
        else:
            涉及=[目标.会话标识]
        创建=(存储字段工具.要求瞬间(原始['createdAt'],'createdAt')
            if 'createdAt' in 原始 else None)
        更新=(存储字段工具.要求瞬间(原始['updatedAt'],'updatedAt')
            if 'updatedAt' in 原始 else None)
        待定=None
        if 'pendingDelivery' in 原始:
            原始待定=原始['pendingDelivery']
            if not isinstance(原始待定,dict) or set(原始待定)!={'targetSessionId'}:
                raise 日程日志错误('pendingDelivery 必须恰好包含 targetSessionId。')
            待定=待定投递(存储字段工具.要求会话标识(
                原始待定['targetSessionId'],
                'pendingDelivery 的 targetSessionId 必须是非空字符串。',
            ))
        末项=历史[-1] if len(历史)>0 else None
        if 末项 is None:
            if 最近 is not None:
                raise 日程日志错误('最近投递必须与历史中的最后一条回执一致。')
        elif (末项 | {'正文':None})!=最近:
            raise 日程日志错误('最近投递必须与历史中的最后一条回执一致。')
        结果={
            'record':记录,
            'target':目标.转字典(),
            'involvedSessionIds':涉及,
            'status':状态,
            'deliveryHistory':历史.转字典(),
        }
        if 创建 is not None:
            结果['createdAt']=创建
        if 更新 is not None:
            结果['updatedAt']=更新
        if 最近 is not None:
            结果['lastDelivery']=最近.转字典()
        if 待定 is not None:
            结果['pendingDelivery']={'targetSessionId':待定.目标会话标识}
        return 结果

    @staticmethod
    def 修订时刻文本(旧时刻:str|None,毫秒:int)->str:
        '新修订时刻严格晚于旧修订时刻，跨时钟回拨也成立'
        if 旧时刻 is None:
            旧毫秒=毫秒
        else:
            旧毫秒=瞬间工具.解析四位年瞬间(旧时刻)+1
        if 毫秒>旧毫秒:
            return 时间文本工具.毫秒转Z结尾文本(毫秒)
        return 时间文本工具.毫秒转Z结尾文本(旧毫秒)

    @staticmethod
    def 排序任务(任务列表:list)->list:
        '活动任务在前，按预定时刻升序；其余按最近时刻降序，同刻按 id 升序'
        活动=[]
        其余=[]
        for 任务 in 任务列表:
            if 任务.状态=='active':
                活动.append(任务)
            else:
                其余.append(任务)
        活动.sort(key=日程任务.活动排序键)
        其余.sort(key=日程任务.标识排序键)
        其余.sort(key=日程任务.最近时刻,reverse=True)
        return 活动+其余


日程域声明=域声明(
    名称='schedule',
    版本=2,
    表声明项=(('tasks',域表(校验函数模式(任务存储工具.校验已存任务))),),
    布局='single',
    兼容版本=(1,),
)

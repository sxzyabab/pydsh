'启动恢复的耐久状态，以及判断最近一个回合是否被打断的宿主独占投影。标记还在表示回合已打开或被拆除取消；稳定标志先写成假，过了稳定时长才写回真'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...存储.存储域 import 域声明,域表,全局槽,校验函数模式
if 仅类型检查:
    from ...内核.会话 import 会话事件
lazy from ...会话.会话投影 import 投影定义

__all__=[
    '继续文本','未落盘码','自动恢复校验工具','自动恢复域',
    '轮次投影工具','轮次投影定义',
]

#模型可见的继续请求，发到每一个被恢复的会话。这段英文是模型读到的原文，不改写
继续文本=(
    'The Harness was restarted while you were working in this session. '
    'The user wants you to continue the previous work. Review the conversation, '
    'check the outcome of any interrupted tool calls before repeating them, and continue from where you stopped. '
    'Subagents that were running were interrupted too and will not reply on their own; '
    'continue them or delegate again if you still need their results.'
)

#持久化没有确认继续消息时，已恢复条目带这个码，供界面本地化
未落盘码='SESSION_AUTO_RESUME_UNFLUSHED'

#标记只允许这两个键。awaitingDecision 只能为真，缺席表示会话不等人决定
标记键表=('title','awaitingDecision')

#一份运行报告里的条目只允许这五个键
报告条目键表=('sessionId','title','status','error','errorCode')

可报告状态=('resumed','failed')

class 自动恢复校验工具:
    '已存运行标记、运行报告与稳定标志的读回校验'
    @staticmethod
    def 校验文本或空(记录:dict,键:str):
        '键缺席就不管，给出时必须是字符串'
        if 键 not in 记录:
            return
        if not isinstance(记录[键],str):
            raise ValueError(f'已存记录的 {键} 必须是字符串')

    @staticmethod
    def 校验运行标记(值:object)->dict:
        '读回一条 running 记录。多余键与非法取值都算记录坏了，交给域层处理'
        if not isinstance(值,dict):
            raise ValueError('已存的运行标记必须是对象')
        for 键 in 值:
            if 键 not in 标记键表:
                raise ValueError(f'已存的运行标记出现了未声明的键 {键}')
        自动恢复校验工具.校验文本或空(值,'title')
        if 'awaitingDecision' in 值 and 值['awaitingDecision'] is not True:
            raise ValueError('已存运行标记的 awaitingDecision 只能为真')
        return dict(值)

    @staticmethod
    def 校验报告条目(值:object)->dict:
        '读回一条 runs 记录里的条目'
        if not isinstance(值,dict):
            raise ValueError('已存报告条目必须是对象')
        for 键 in 值:
            if 键 not in 报告条目键表:
                raise ValueError(f'已存的报告条目出现了未声明的键 {键}')
        if not isinstance(值.get('sessionId'),str):
            raise ValueError('已存报告条目缺少字符串 sessionId')
        if 值.get('status') not in 可报告状态:
            raise ValueError('已存报告条目的 status 不是已知取值')
        自动恢复校验工具.校验文本或空(值,'title')
        自动恢复校验工具.校验文本或空(值,'error')
        自动恢复校验工具.校验文本或空(值,'errorCode')
        return dict(值)

    @staticmethod
    def 校验运行报告(值:object)->dict:
        '读回一条 runs 记录：开始时刻加一串已结束的条目'
        if not isinstance(值,dict):
            raise ValueError('已存运行报告必须是对象')
        if set(值.keys())!={'startedAt','items'}:
            raise ValueError('已存运行报告的键必须只有 startedAt 与 items')
        if isinstance(值['startedAt'],bool) or not isinstance(值['startedAt'],int):
            raise ValueError('已存运行报告的开始时刻必须是整数纪元毫秒')
        if not isinstance(值['items'],list):
            raise ValueError('已存运行报告的 items 必须是列表')
        return {'startedAt':值['startedAt'],'items':[自动恢复校验工具.校验报告条目(项) for 项 in 值['items']]}

    @staticmethod
    def 校验稳定标志(值:object)->dict:
        '读回全局槽。缺 settled 或它不是布尔都算记录坏了'
        if not isinstance(值,dict) or set(值.keys())!={'settled'}:
            raise ValueError('已存的稳定标志必须只有 settled 一个键')
        if not isinstance(值['settled'],bool):
            raise ValueError('已存的稳定标志必须是布尔')
        return {'settled':值['settled']}

#域名与版本对上上游，已存数据必须能按同一份校验读回
自动恢复域=域声明(
    名称='session_auto_resume',
    版本=1,
    表声明项=(
        ('running',域表(校验函数模式(自动恢复校验工具.校验运行标记))),
        ('runs',域表(校验函数模式(自动恢复校验工具.校验运行报告))),
    ),
    全局=全局槽(校验函数模式(自动恢复校验工具.校验稳定标志),{'settled':True}),
)

#最近一个回合的四种落点。interrupted 覆盖读取方补写的 interrupted 结尾，
#以及被智能体拆除取消的那一次；ended 覆盖其余原因
轮次状态表=('none','open','interrupted','ended')

class 轮次投影工具:
    '最近一个回合落点投影的校验、初态与折叠'
    @staticmethod
    def 校验轮次状态(状态:object)->dict:
        '轮次投影只接受这四档与可空标题'
        if not isinstance(状态,dict):
            raise ValueError('轮次投影状态必须是对象')
        if 状态.get('latestTurn') not in 轮次状态表:
            raise ValueError('轮次投影的 latestTurn 不是已知档位')
        标题=状态.get('title')
        if 标题 is not None and not isinstance(标题,str):
            raise ValueError('轮次投影的标题必须是字符串或空')
        return 状态

    @staticmethod
    def 生成轮次初态(会话头:object,继承事件数:int)->dict:
        '投影初态：还没见过任何回合，也没有标题'
        return {'latestTurn':'none','title':None}

    @staticmethod
    def 应用轮次事件(状态:dict,事件:会话事件)->dict:
        '折叠标题与最近一个回合的落点。无关事件返回同一个对象，注册表据此判免变更'
        类型=事件.类型
        if 类型=='session/title':
            标题=事件.数据['title']
            if 状态['title']==标题:
                return 状态
            return {'latestTurn':状态['latestTurn'],'title':标题}
        if 类型=='turn/start':
            落点='open'
        elif 类型=='turn/end':
            原因=事件.数据['reason']
            if 原因.get('kind')=='interrupted':
                落点='interrupted'
            elif 原因.get('kind')=='aborted' and 原因.get('reason',{}).get('kind')=='disposed':
                落点='interrupted'
            else:
                落点='ended'
        else:
            return 状态
        if 落点==状态['latestTurn']:
            return 状态
        return {'latestTurn':落点,'title':状态['title']}

#仅宿主的投影：标题在标记写入时一并取用，因此不必折整份日志
轮次投影定义=投影定义(
    'sessionAutoResumeTurn',1,轮次投影工具.校验轮次状态,轮次投影工具.生成轮次初态,轮次投影工具.应用轮次事件,
)

'详情卡的总入口。控制类、检视类、目标与日程都在这里汇总'
from __future__ import annotations
lazy import re
lazy from ....工具 import 时间
lazy from .工具块 import 工具块读取
lazy from .详情形状 import (
    详情卡,详情字段,详情项,详情状态,详情文本工具,
)
lazy from .详情控制 import 控制详情
lazy from .详情检视 import 检视详情

__all__=['详情卡片解析']

星期字='一二三四五六日'
零秒=re.compile(r':00\.000$')
零毫秒=re.compile(r'\.000$')
等待继续='等待继续'
空清单='任务清单为空'
无目标='没有目标'
已删除='已删除'
单次='单次'
已完成标签='已完成'
进行中标签='进行中'
待处理标签='待处理'
完成态='completed'
进行态='in_progress'
待处理态='pending'
目标轮次标签='执行轮次'
状态字段标签='状态'
受阻原因标签='受阻原因'
计划时间标签='计划时间'
重复标签='重复'
等待触发状态='等待触发'
到期状态='已到期，等待会话恢复'
已暂停阶段='已暂停'
受阻阶段='受阻'
完成阶段='已完成'
进行中阶段='进行中'


class 详情卡片解析:
    '把已支持的成功结果读成详情卡。未知或畸形返回 None，行保留通用输出'

    ################################ 待办 ################################

    @staticmethod
    def 是待办状态(状态:object)->bool:
        '三个合法清单状态'
        return 状态 in (完成态,进行态,待处理态)

    @staticmethod
    def 待办状态文(状态:str)->str:
        '清单状态的中文'
        if 状态==完成态:
            return 已完成标签
        if 状态==进行态:
            return 进行中标签
        return 待处理标签

    @classmethod
    def 待办详情(类,参数:dict)->详情卡|None:
        '从 todo_write 参数派生紧凑待办列表。字段非法则 None'
        if type(参数.get('todos')) is not list:
            return None
        条目列=[]
        已见=set()
        for 待办 in 参数['todos']:
            if not 工具块读取.是记录(待办) or not 详情文本工具.非空文本(待办.get('content')):
                return None
            状态=待办.get('status')
            if not 类.是待办状态(状态):
                return None
            标题=待办['content'].strip()
            if 标题 in 已见:
                return None
            已见.add(标题)
            条目列.append(详情项(
                标题=标题,
                状态=详情状态(状态值=状态,标签=类.待办状态文(状态)),
            ))
        return 详情卡(条目列=tuple(条目列),空态=空清单)

    ################################ 目标 ################################

    @staticmethod
    def 是阶段字(阶段:object)->bool:
        '四个合法目标阶段'
        return 阶段 in ('active','paused','blocked','complete')

    @classmethod
    def 阶段文(类,阶段:str,激活:str)->str:
        '阶段与激活合成状态文。进行中但已解除等待时说等待继续'
        if 阶段=='active':
            return 等待继续 if 激活=='disarmed' else 进行中阶段
        if 阶段=='paused':
            return 已暂停阶段
        if 阶段=='blocked':
            return 受阻阶段
        return 完成阶段

    @classmethod
    def 目标详情(类,值:object)->详情卡|None:
        'create、get、update_goal 的结果'
        if not 工具块读取.是记录(值):
            return None
        if 值.get('goal') is None:
            return 详情卡(条目列=(),空态=无目标)
        目标=值['goal']
        if not 工具块读取.是记录(目标) or not 详情文本工具.非空文本(目标.get('id')):
            return None
        if not 详情文本工具.非空文本(目标.get('objective')):
            return None
        轮次=目标.get('roundsStarted')
        上限=目标.get('maxGoalRounds')
        if not 类.是非负整数(目标.get('revision')) or not 类.是非负整数(轮次):
            return None
        if not 类.是非负整数(上限):
            return None
        阶段=目标.get('phase')
        if not 类.是阶段字(阶段):
            return None
        激活=值.get('activation')
        if 激活!='armed' and 激活!='disarmed':
            return None
        #阶段和激活合成状态文，受阻原因要有代号和说明才附上
        字段列=[
            详情字段(标签=状态字段标签,值文本=类.阶段文(阶段,激活)),
            详情字段(标签=目标轮次标签,值文本=str(轮次)+' / '+str(上限)),
        ]
        if 'blockedReason' in 目标:
            原因=目标['blockedReason']
            if not 工具块读取.是记录(原因) or not 详情文本工具.非空文本(原因.get('code')):
                return None
            if not 详情文本工具.非空文本(原因.get('message')):
                return None
            字段列.append(详情字段(标签=受阻原因标签,值文本=原因['message']))
        return 详情卡(条目列=(详情项(标题=目标['objective'],字段列=tuple(字段列)),))

    ################################ 日程 ################################

    @staticmethod
    def 是非负整数(值:object)->bool:
        '非负整数'
        return type(值) is int and 值>=0

    @staticmethod
    def 格式化日期(时刻文本:object,回退:str|None=None)->str:
        '把 ISO 文本格式化成当地日期时间。认不出则原文或回退'
        毫秒=时间.瞬间工具.解析瞬间(时刻文本)
        if 毫秒 is None:
            return 时刻文本 if 回退 is None else 回退
        try:
            return 时间.时间文本工具.年月日时分秒文本(毫秒)
        except (OverflowError,OSError,ValueError):
            return 时刻文本 if 回退 is None else 回退

    @staticmethod
    def 计算间隔文字(秒:int)->str:
        '把秒数收成日、时、分、秒'
        if 秒%86400==0:
            return str(秒//86400)+' 天'
        if 秒%3600==0:
            return str(秒//3600)+' 小时'
        if 秒%60==0:
            return str(秒//60)+' 分钟'
        return str(秒)+' 秒'

    @staticmethod
    def 计算短时间(时间文本:str)->str:
        '去掉零秒与零毫秒'
        return 零毫秒.sub('',零秒.sub('',时间文本))

    @classmethod
    def 计算星期文本(类,日列表:object)->str|None:
        '1 到 7。空或越界则 None'
        if type(日列表) is not list or len(日列表)==0:
            return None
        标签=[]
        for 日 in 日列表:
            if type(日) is not int or 日<1 or 日>7:
                return None
            标签.append('周'+星期字[日-1])
        return '、'.join(标签)

    @classmethod
    def 计算频率文字(类,值:dict,种类:object)->str|None:
        '重复规则摊成一句。畸形则 None'
        if 种类=='at':
            return 单次
        if 种类=='after':
            秒=值.get('afterSeconds')
            if not 类.是非负整数(秒) or 秒==0:
                return None
            return 单次
        if 种类=='every':
            秒=值.get('everySeconds')
            if not 类.是非负整数(秒) or 秒==0:
                return None
            return '每 '+类.计算间隔文字(秒)
        if 种类=='daily':
            if (not 详情文本工具.非空文本(值.get('time'))
                    or not 详情文本工具.非空文本(值.get('timeZone'))):
                return None
            return '每天 '+类.计算短时间(值['time'])+'（'+值['timeZone']+'）'
        if 种类=='weekly':
            日文=类.计算星期文本(值.get('weekdays'))
            if (not 详情文本工具.非空文本(值.get('time'))
                    or not 详情文本工具.非空文本(值.get('timeZone'))):
                return None
            if 日文 is None:
                return None
            return '每周 '+日文+' '+类.计算短时间(值['time'])+'（'+值['timeZone']+'）'
        if 种类=='cron':
            if (not 详情文本工具.非空文本(值.get('expression'))
                    or not 详情文本工具.非空文本(值.get('timeZone'))):
                return None
            return 'Cron '+值['expression']+'（'+值['timeZone']+'）'
        return None

    @classmethod
    def 日程条目(类,值:object)->详情项|None:
        '一条日程。时刻必须是报文里的 ISO 毫秒 Z'
        if (not 工具块读取.是记录(值) or not 详情文本工具.非空文本(值.get('id'))
                or not 详情文本工具.非空文本(值.get('prompt'))):
            return None
        时刻=值.get('scheduledAt')
        if type(时刻) is not str:
            return None
        投递=值.get('deliveryMode')
        if 投递!='host' and 投递!='session-local':
            return None
        状态=值.get('state')
        if 状态=='scheduled':
            状态文=等待触发状态
        elif 状态=='overdue':
            状态文=到期状态
        else:
            return None
        if 时间.瞬间工具.解析瞬间(时刻) is None:
            return None
        频率=类.计算频率文字(值,值.get('kind'))
        if 频率 is None:
            return None
        标题=值['title'] if 详情文本工具.非空文本(值.get('title')) else 值['prompt']
        return 详情项(
            标题=标题,
            字段列=(
                详情字段(标签=计划时间标签,值文本=类.格式化日期(时刻,时刻)),
                详情字段(标签=重复标签,值文本=频率),
                详情字段(标签=状态字段标签,值文本=状态文),
            ),
        )

    ################################ 入口 ################################

    @classmethod
    def 解析(类,块:dict)->详情卡|None:
        '已支持的成功结果。未知或畸形返回 None，行保留通用输出'
        if 'kind' not in 块 or 块.get('isError'):
            return None
        调用=工具块读取.解析调用(块)
        if 调用 is None:
            return None
        文本=工具块读取.计算单结果文本(块)
        if 文本 is None:
            return None
        值=工具块读取.解析JSON(文本)
        #控制和检视先认领，认下的卡直接交回
        详情=控制详情.解析(调用.名称,调用.参数,文本,值)
        if 详情 is None:
            详情=检视详情.解析(调用.名称,调用.参数,文本,值)
        if 详情 is not None:
            return 详情
        if 值 is None:
            return None
        #目标与日程不走上面两路，按记录形状各自组卡
        名称=调用.名称
        if 名称=='create_goal' or 名称=='get_goal' or 名称=='update_goal':
            return 类.目标详情(值)
        if 名称=='schedule_create' or 名称=='schedule_update':
            条目=类.日程条目(值)
            return None if 条目 is None else 详情卡(条目列=(条目,))
        if 名称=='schedule_list':
            if type(值) is not list:
                return None
            条目列=[]
            for 项 in 值:
                条目=类.日程条目(项)
                if 条目 is None:
                    return None
                条目列.append(条目)
            return 详情卡(
                条目列=tuple(条目列),
                摘要=str(len(条目列))+' 个定时任务',
                空态='没有定时任务',
            )
        if 名称=='schedule_delete':
            if (not 工具块读取.是记录(值) or not 详情文本工具.非空文本(值.get('id'))
                    or not 值.get('deleted')):
                return None
            return 详情卡(条目列=(详情项(
                标题=值['id'],
                字段列=(详情字段(标签=状态字段标签,值文本=已删除),),
            ),))
        return None

'会话命令的派发：在即时通讯会话宿主、人类命令注册表、智能体注册表与耐久命令回执之上的一层。每条命令先把首条应答与受影响的会话落盘，再发出去，所以重投只会重放原来的应答，不会按改过的会话状态重算'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查,Literal
lazy import threading
lazy from pydantic import BaseModel,ConfigDict,Field
if 仅类型检查:
    from ...依赖.cordis import 上下文
lazy from ...基础设施.通用工具 import 当前毫秒
lazy from ...存储.存储域 import 域声明,域表
lazy from .异常 import 即时通讯会话命令错误
lazy from .文案 import 内置命令顺序,文案表,文案工具

__all__=['命令域声明','会话命令','归属名','内置命令集']

归属名='session-commands'

class 命令回执记录(BaseModel):
    '一条斜杠命令的耐久回执'
    model_config=ConfigDict(extra='allow',populate_by_name=True,frozen=True)
    状态:Literal['pending','done']|None=Field(None,alias='status',description='处理状态')
    应答:str=Field(alias='reply',description='首条应答文本')
    会话列表:tuple[str,...]|None=Field(None,alias='sessions',description='受影响的会话')
    创建时刻:float=Field(alias='createdAt',description='创建时刻的纪元毫秒')


命令域声明=域声明(
    名称='im_session_commands',
    版本=1,
    表声明项=(('commands',域表(命令回执记录)),),
)

内置命令集=set(内置命令顺序)


class 会话命令:
    '斜杠命令与配置过的 dsh 透传，挂在 im/message 最前面'

    def __init__(自身,上下文:上下文,配置:会话命令配置):
        '记下上下文与已校验配置'
        自身.上下文=上下文
        自身.配置=配置
        自身.文案=文案表[配置.语言]
        自身.透传集=set(配置.透传命令)
        自身.可重置集=set(配置.可重置项)
        自身.锁=threading.RLock()
        自身.域=None
        自身.链={}

    def 启动(自身):
        '打开持久回执存储并清掉过期回执'
        域=自身.上下文.storageDomain.open(命令域声明)
        自身.域=域
        自身.清理过期(域,当前毫秒())

    def 关闭(自身):
        '等正在跑的命令落定，再关存储'
        with 自身.锁:
            链=list(自身.链.values())
        for 完成 in 链:
            完成.wait()
        with 自身.锁:
            域=自身.域
            自身.域=None
        if 域 is not None:
            域.close()

    def 处理(自身,参数:dict,下一:可调用)->object:
        '回答一条已准入的消息，或者放行给后面的监听器'
        消息=参数['message']
        命令=消息.get('command')
        #群里收到没有点名的消息时，接收侧照样会解析出命令；只有点了名才动手
        if 命令 is None or not 消息['addressed']:
            return 下一()
        名字=命令['name']
        内置=名字 in 内置命令集
        if not 内置 and 名字 not in 自身.透传集:
            return 下一()
        结果=自身.串行(消息['key'],自身.处理体之(参数,名字,内置,命令['rawInput'],下一))
        if 结果 is None:
            return 下一()
        return 结果

    def 处理体之(自身,参数:dict,名字:str,内置:bool,原文输入:str,下一:可调用)->可调用:
        '一条消息上的处理闭包'
        def 执行处理():
            '串行跑一次执行'
            return 自身.执行(参数,名字,内置,原文输入,下一)
        return 执行处理

    def 执行(自身,参数:dict,名字:str,内置:bool,原文输入:str,下一:可调用)->object:
        '一条命令的执行体：先查回执，再算应答，最后落盘并发出'
        #已有回执就重放；pending 先结成 interrupted
        消息=参数['message']
        域=自身.要求域()
        表=域.commands
        已记=表[消息['key']] if 消息['key'] in 表 else None
        if 已记 is not None:
            if 已记.get('status')=='pending':
                结算记录={'status':'done','reply':自身.文案['interrupted'],
                    'sessions':[] if 已记.get('sessions') is None else 已记['sessions'],
                    'createdAt':已记['createdAt']}
                表[消息['key']]=结算记录
                自身.回复(参数,结算记录['reply'])
                return 自身.结局(结算记录.get('sessions'))
            自身.回复(参数,已记['reply'])
            return 自身.结局(已记.get('sessions'))
        #首次：算出应答；这条命令不认就删掉 pending 并放行
        待定={'status':'pending','reply':'','createdAt':当前毫秒()}
        已决定=自身.决定(参数,名字,内置,原文输入,待定,表)
        if 已决定 is None:
            if 消息['key'] in 表 and 表[消息['key']].get('status')=='pending':
                表.pop(消息['key'])
            return 下一()
        #认下的应答落盘后发出
        回执={
            'status':'done',
            'reply':已决定['reply'],
            'sessions':[] if 已决定.get('sessions') is None else 已决定['sessions'],
            'createdAt':当前毫秒(),
        }
        表[消息['key']]=回执
        自身.清理过期(域,当前毫秒())
        自身.回复(参数,回执['reply'])
        return 自身.结局(回执['sessions'])

    def 决定(自身,参数:dict,名字:str,内置:bool,原文输入:str,待定:dict,表:object)->dict|None:
        '算出一条命令的首次应答与受影响的会话；透传命令不认时交回 None'
        消息=参数['message']
        特权=not 内置 or (名字!='status' and 名字!='help')
        if 特权 and not 自身.有权限(消息):
            return {'reply':自身.文案['denied']}
        聊天=消息['chat']['key']
        记录表=自身.上下文.im.sessions.按聊天(聊天)
        if 名字=='stop':
            return 自身.停止(消息,记录表,待定,表)
        if 名字=='clear' or 名字=='new':
            return 自身.重置(消息,记录表,聊天,名字,待定,表)
        if 名字=='status':
            return 自身.状态应答(消息,记录表,聊天)
        if 名字=='help':
            return 自身.帮助(消息,记录表,聊天)
        return 自身.透传(消息,记录表,聊天,名字,原文输入,待定,表)

    def 停止(自身,消息:dict,记录表:list,待定:dict,表:object)->dict:
        '/stop：清空该聊天绑定会话的排队输入。本仓没有取消通道，正在跑的那一轮不受影响'
        目标=自身.命中(记录表,消息)
        命令回执工具.记下待定(表,消息['key'],待定,[记录['sessionId'] for 记录 in 目标])
        受影响=[]
        清掉=0
        for 记录 in 目标:
            清掉=清掉+自身.上下文.im.sessions.停止(记录['key'])
            受影响.append(记录['sessionId'])
        if 清掉==0:
            return {'reply':自身.文案['nothingToStop']}
        return {'reply':文案工具.填数量(自身.文案['stopped'],清掉),'sessions':受影响}

    def 重置(自身,消息:dict,记录表:list,聊天:str,名字:str,待定:dict,表:object)->dict:
        '/clear、/new：重置这个聊天的家会话，按消息键幂等'
        目标=[]
        for 记录 in 记录表:
            if 记录['owner'] in 自身.可重置集 and 会话绑定工具.是家绑定(记录,聊天):
                目标.append(记录)
        命令回执工具.记下待定(表,消息['key'],待定,[记录['sessionId'] for 记录 in 目标])
        替换=[]
        操作标识=归属名+':'+消息['key']
        for 记录 in 目标:
            会话标识=自身.上下文.im.sessions.重置(记录['key'],归属名+':/'+名字,{
                'operationId':操作标识,
                'expectedGeneration':记录['generation'],
            })
            if 会话标识 is not None:
                替换.append(会话标识)
        if len(替换)==0:
            return {'reply':自身.文案['nothingToReset']}
        return {'reply':文案工具.填数量(自身.文案['reset'],len(替换)),'sessions':替换}

    def 状态应答(自身,消息:dict,记录表:list,聊天:str)->dict:
        '/status：身份、模型、运行状态、排队输入与最近活动的时间'
        家=自身.找家(记录表,消息,聊天)
        if 家 is None:
            return {'reply':自身.文案['noSession']}
        智能体=自身.上下文.agents.获取(家['sessionId'])
        标签=自身.文案['status']
        排队=0
        if 智能体 is not None:
            排队=len(智能体.inbox.下一轮队列)+len(智能体.inbox.下一步队列)
        if 智能体 is not None and 智能体.状态=='running':
            运行=标签['running']
        else:
            运行=标签['idle']
        距今毫秒=当前毫秒()-家['lastActiveAt']
        秒=max(0,int(距今毫秒//1000))
        if 秒<60:
            活动文=文案工具.填数量(自身.文案['age']['seconds'],秒)
        else:
            分=秒//60
            if 分<60:
                活动文=文案工具.填数量(自身.文案['age']['minutes'],分)
            else:
                活动文=文案工具.填数量(自身.文案['age']['hours'],分//60)
        行列表=[
            状态行工具.一行(标签['session'],家['sessionId'],自身.文案['colon']),
            状态行工具.一行(标签['model'],家['composition']['model'],自身.文案['colon']),
            状态行工具.一行(标签['state'],运行,自身.文案['colon']),
            状态行工具.一行(标签['queued'],str(排队),自身.文案['colon']),
            状态行工具.一行(标签['activity'],活动文,自身.文案['colon']),
        ]
        return {'reply':'\n'.join(行列表),'sessions':[家['sessionId']]}

    def 帮助(自身,消息:dict,记录表:list,聊天:str)->dict:
        '/help：内置命令，加上已登记的可透传命令'
        行列表=[自身.文案['helpTitle']]
        for 名字 in 内置命令顺序:
            行列表.append('/'+名字+' — '+自身.文案['describe'][名字])
        家=自身.找家(记录表,消息,聊天)
        if 家 is None:
            #没有会话就查不了注册表，只能把配置里的名字列出来
            for 名字 in 自身.透传集:
                if 名字 not in 内置命令集:
                    行列表.append('/'+名字)
            return {'reply':'\n'.join(行列表)}
        智能体=自身.上下文.im.sessions.智能体(家['sessionId'])
        for 描述 in 自身.上下文.commands.列出(智能体):
            if 描述.名称 in 自身.透传集:
                行列表.append('/'+描述.名称+' — '+描述.说明)
        return {'reply':'\n'.join(行列表),'sessions':[家['sessionId']]}

    def 透传(自身,消息:dict,记录表:list,聊天:str,名字:str,原文输入:str,待定:dict,表:object)->dict|None:
        '一个透传名字：把已登记的人类命令跑在聊天里的家会话上'
        家=自身.找家(记录表,消息,聊天)
        if 家 is None:
            return {'reply':自身.文案['noSession']}
        #智能体() 会打开（或恢复）命令注册表要执行的那个活智能体
        智能体=自身.上下文.im.sessions.智能体(家['sessionId'])
        命令描述表=自身.上下文.commands.列出(智能体)
        已登记=False
        for 描述 in 命令描述表:
            if 描述.名称==名字:
                已登记=True
                break
        if not 已登记:
            return None
        命令回执工具.记下待定(表,消息['key'],待定,[家['sessionId']])
        执行结果=自身.上下文.commands.执行(智能体,'/'+名字+原文输入,[],None)
        if 执行结果 is None:
            return None
        文本=执行结果.结果.文本
        if 文本 is None:
            文本=自身.文案['done']
        return {'reply':文本,'sessions':[家['sessionId']]}

    def 回复(自身,参数:dict,内容:str):
        '发一条命令应答，按触发消息的键去重'
        参数['reply'](内容,{'operationId':归属名+':reply:'+参数['message']['key']})

    def 结局(自身,会话表:list|None)->dict:
        '一条本插件消费掉的消息的结局'
        if 会话表 is None or len(会话表)==0:
            return {'kind':'handled','by':归属名}
        return {'kind':'handled','by':归属名,'sessions':list(会话表)}

    def 清理过期(自身,域:object,此刻:int|float):
        '删掉比保留期更旧的命令回执'
        截止=此刻-自身.配置.保留毫秒
        表=域.commands
        过期=[]
        for 键,回执 in 表.entries():
            if 回执['createdAt']<截止:
                过期.append(键)
        for 键 in 过期:
            表.pop(键)

    def 串行(自身,键:str,任务:可调用)->object:
        '同一条消息键上的命令流按调用顺序跑'
        with 自身.锁:
            上一条=自身.链.get(键)
        完成=threading.Event()
        with 自身.锁:
            自身.链[键]=完成
        try:
            if 上一条 is not None:
                上一条.wait()
            return 任务()
        finally:
            with 自身.锁:
                if 自身.链.get(键) is 完成:
                    del 自身.链[键]
            完成.set()

    def 命中(自身,记录表:list,消息:dict)->list:
        '绑定到该聊天的会话；消息在某个线程里时，优先那个线程绑定的会话'
        线程=消息.get('thread')
        if 线程 is None:
            return list(记录表)
        线程标识=线程.get('id')
        内部=[]
        for 记录 in 记录表:
            for 绑定 in 记录['bindings']:
                if 绑定.get('thread')==线程标识:
                    内部.append(记录)
                    break
        if len(内部)>0:
            return 内部
        return list(记录表)

    def 找家(自身,记录表:list,消息:dict,聊天:str)->dict|None:
        '消息目标范围内，这个聊天的家会话'
        for 记录 in 自身.命中(记录表,消息):
            if 会话绑定工具.是家绑定(记录,聊天):
                return 记录
        return None

    def 有权限(自身,消息:dict)->bool:
        '发送者能不能跑一条特权命令'
        if 自身.配置.许可范围=='all':
            return True
        发送者=消息['sender']['id']
        if 发送者 in 自身.配置.管理员:
            return True
        return 消息['chat']['bot']+'|'+发送者 in 自身.配置.管理员

    def 要求域(自身)->object:
        '未打开时拒绝'
        if 自身.域 is None:
            raise 即时通讯会话命令错误('会话命令回执存储没有打开')
        return 自身.域


class 命令回执工具:
    '命令回执表上的 pending 写入'
    @staticmethod
    def 记下待定(表:object,键:str,待定:dict,会话表:list):
        '把 pending 回执写进去，带上受影响的会话'
        记录=dict(待定)
        if len(会话表)>0:
            记录['sessions']=list(会话表)
        表[键]=记录


class 会话绑定工具:
    '托管会话记录上的家绑定判定'
    @staticmethod
    def 是家绑定(记录:dict,聊天:str)->bool:
        '这条记录是不是把这个聊天当成主场'
        for 绑定 in 记录['bindings']:
            if 绑定['chat']==聊天 and 绑定.get('home') is True:
                return True
        return False


class 状态行工具:
    '/status 应答行'
    @staticmethod
    def 一行(标签:str,值:str,冒号:str)->str:
        '一条 /status 的行'
        return 标签+冒号+值

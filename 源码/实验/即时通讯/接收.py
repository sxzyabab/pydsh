'接收与派发循环：平台收到一帧就按（机器人，平台事件 id）去重，按准入规则准入，耐久存下再回执；自己的出站消息也存；派发循环对每条已准入消息跑一次 im/message 瀑布，同一聊天内串行，再记下结局'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import threading
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from .协议 import 即时通讯配置,准入规则
    from .存储 import 消息存储
    from .来源 import 来源登记表
lazy from concurrent.futures import Future
lazy from ...基础设施.通用工具 import 当前毫秒,重载运算符
lazy from ...工具.线程调度 import 线程调度器,线程调度错误
lazy from .异常 import 即时通讯错误,即时通讯不可用,即时通讯容量
lazy from .协议 import 键工具,字节工具,平台读取工具
lazy from .接口 import 草稿工具,内容判定工具,文本工具

__all__=['接收队列','交付信封字节数','自有信封字节数','准入工具','字节裁剪工具']

交付信封字节数=512
自有信封字节数=1024


class 接收队列:
    '耐久接收与派发：去重后存下再回执，再跑 im/message'

    def __init__(自身,上下文:上下文,配置:即时通讯配置,存储:消息存储,来源:来源登记表,事件之:可调用,未处理:可调用|None):
        '事件之与未处理是宿主回调：前者造瀑布参数，后者是最内层监听器（派发会话）'
        自身.上下文=上下文
        自身.配置=配置
        自身.存储=存储
        自身.来源=来源
        自身.事件之=事件之
        自身.未处理=未处理
        自身.锁=threading.RLock()
        自身.写锁=threading.Lock()
        自身.读取表={}
        自身.通告={}
        自身.排空表={}
        自身.更多=set()
        自身.已拆=False
        自身.挂起=False

    @重载运算符('()')
    def 接收(自身,会话:dict):
        '平台收到一帧；返回时记录已耐久'
        if 自身.已拆:
            raise 即时通讯不可用('即时通讯接收正在拆，这一帧没有存下')
        if 会话.get('type')!='message' or 会话.get('message') is None:
            return
        消息=会话['message']
        机器人=会话['bot']
        #有的平台会把机器人自己的消息回显回来；那些走 出站 记
        if 消息['sender']['id']==机器人['selfId']:
            return
        事件标识=消息['id']
        if 会话.get('event') is not None and 会话['event'].get('id') is not None:
            事件标识=会话['event']['id']
        键=机器人['id']+'|'+事件标识
        指纹=字节工具.摘要十六进制(消息)
        已知=自身.存储.事件(键)
        if 已知 is not None:
            #消息 id 就是重投会重复的身份。平台会带着漂了的载荷（改过的正文、提及表、时间戳）把同一条再交一次；
            #拒掉那一帧它就永远不回执，平台会一直重投。所以只报一次漂移，按重复收下
            if 已知['digest']!=指纹:
                自身.上下文.日志.警告(f'即时通讯事件 {键} 带着不同的载荷重投；第一次投递为准')
            自身.抽水()
            return
        收到时刻=当前毫秒()
        def 检查本帧():
            '这一帧的准入与平台读取'
            return 自身.检查(机器人,消息)
        草稿=自身.按序读取(键工具.聊天键(机器人['id'],消息['chat']['id']),检查本帧)
        with 自身.写锁:
            自身.收下(键,指纹,收到时刻,草稿)
        自身.抽水()

    def 按序读取(自身,聊天:str,检查:可调用)->object:
        '一帧需要的平台读取排在同一个聊天已排队的读取之后；不同聊天互不等待'
        with 自身.锁:
            上一条=自身.读取表.get(聊天)
        完成=threading.Event()
        自身.锁.acquire()
        try:
            自身.读取表[聊天]=完成
        finally:
            自身.锁.release()
        try:
            if 上一条 is not None:
                上一条.wait()
            return 检查()
        finally:
            with 自身.锁:
                if 自身.读取表.get(聊天) is 完成:
                    del 自身.读取表[聊天]
            完成.set()

    def 检查(自身,机器人:dict,消息:dict)->dict|None:
        '一帧的准入与平台读取：要存的草稿，或 None 表示只记事件'
        来源=None
        for 候选 in 自身.来源.列出():
            if (准入工具.准入聊天(候选,机器人['id'],消息['chat'])
                    and 准入工具.允许发送者(候选.用户,消息['sender']['id'])):
                来源=候选
                break
        if 来源 is None:
            return None
        草稿=自身.可读草稿(机器人,消息,来源)
        if 来源.存储=='addressed' and not 草稿['addressed']:
            return None
        return 草稿

    def 收下(自身,键:str,指纹:str,收到时刻:int|float,草稿:dict|None):
        '记下事件并存入消息。事件记录与消息只在这一条写锁上写'
        if 自身.存储.事件(键) is not None:
            return
        if 草稿 is None:
            #没准入：记住事件让重投变成廉价的空操作，但既不存也不发
            自身.存储.记住事件(键,{'digest':指纹,'receivedAt':收到时刻})
            return
        字节数=字节工具.输入字节数(草稿)
        #这条消息的投递意图会把它再带一份，加上意图自己的字段；超预算的投递之后会被拒，那时候已经没法告诉聊天了
        if 字节数+交付信封字节数>自身.配置.最大输入字节:
            #按漂移重投那样回执并去重：拒绝会让这一帧永远不回执，平台会一直重投一条永远收不下的消息
            自身.上下文.日志.警告(
                f'即时通讯消息 {草稿["key"]} 有 {字节数} 字节，超过 maxInputBytes（{自身.配置.最大输入字节}）留给投递的余量；已回执但不派发')
            自身.存储.记住事件(键,{'digest':指纹,'receivedAt':收到时刻})
            return
        自身.存储.触碰聊天(草稿['chat'])
        已存=自身.存储.存入(草稿,'pending')
        自身.存储.记住事件(键,{'digest':指纹,'message':已存['key'],'receivedAt':收到时刻})

    def 可读草稿(自身,机器人:dict,消息:dict,来源:准入规则)->dict:
        '事件没带的两样东西补齐：卡片正文或合并转发的条目、被引用消息的正文'
        草稿=草稿工具.草稿之(机器人,消息,来源,'platform')
        卡片=False
        for 子节点 in (消息['content'].get('children') or []):
            if 子节点.get('type')=='raw' and (子节点.get('attrs') or {}).get('type')=='interactive':
                卡片=True
                break
        需重读=卡片 or 内容判定工具.含未读转发(消息['content'])
        if 需重读:
            重读=自身.重读(机器人,消息)
            if 重读 is not None:
                下一=dict(草稿)
                下一['content']=重读['content']
                下一['text']=文本工具.取文本(重读['content'])
                if 字节工具.输入字节数(下一)<=自身.配置.最大输入字节:
                    草稿=下一
        return 自身.带引用正文(机器人,草稿)
    def 重读(自身,机器人:dict,消息:dict)->dict|None:
        '为事件没带的那个部分再读一次：卡片按发出时的 JSON，或合并转发的内容'
        读取=getattr(机器人,'getMessage',None)
        if 读取 is None:
            return None
        try:
            重读结果=平台读取工具.限时平台读取(读取,(消息['chat'],消息['id']),自身.配置.平台超时毫秒,
                f'即时通讯消息 {消息["id"]} 重读')
            return 重读结果
        except 即时通讯错误 as 错误:
            #引用仍是可投递的消息：平台交不回来的部分就留着当占位
            自身.上下文.日志.警告(f'即时通讯消息 {消息["id"]} 无法重读：{错误}')
            return None

    def 带引用正文(自身,机器人:dict,草稿:dict)->dict:
        '一条回复的存储草稿，把它引用的那条消息的正文补上。事件只带引用 id，而 id 不是读者能打开的东西'
        引用=草稿.get('quote')
        if 引用 is None or 引用.get('text') is not None:
            return 草稿
        正文=自身.引用正文(机器人,草稿['chat'],引用['key'])
        if 正文 is None:
            return 草稿
        下一=dict(草稿)
        新的=dict(引用)
        新的['text']=正文
        下一['quote']=新的
        return 下一

    def 引用正文(自身,机器人:dict,聊天:dict,键:str)->str|None:
        '被引用消息的正文：本部署在同聊天收过就用存储的，否则问平台'
        存储中=自身.存储.获取(键)
        if 存储中 is not None and 存储中['chat']['key']==聊天['key']:
            return 存储中['text']
        读取=getattr(机器人,'getMessage',None)
        if 读取 is None:
            return None
        try:
            消息=平台读取工具.限时平台读取(读取,(聊天['ref'],键工具.拆分键(键)['id']),自身.配置.平台超时毫秒,
                f'即时通讯被引用消息 {键} 读取')
            return 文本工具.取文本(消息['content'])
        except 即时通讯错误 as 错误:
            #回复仍是一条可投递的消息：平台交不回来的引用就留着一个 id
            自身.上下文.日志.警告(f'即时通讯被引用消息 {键} 无法读取：{错误}')
            return None

    def 出站(自身,机器人:dict,结果:dict)->dict|None:
        '把机器人自己发出的一条消息（via: self）存进它落到的已准入聊天'
        部件=结果['handle']['parts']
        if len(部件)==0:
            return None
        #一次发送算一条逻辑消息：多段消息共用内容树，parts[0] 是后来被引用的那个 id
        第一段=部件[0]
        键=键工具.消息键(机器人['id'],第一段['id'])
        交接=Future()
        with 自身.锁:
            自身.通告[键]=交接
        try:
            已存=自身.存入自有(机器人,结果,第一段)
            交接.set_result(已存)
            return 已存
        except BaseException as 错误:
            交接.set_exception(错误)
            raise
        finally:
            with 自身.锁:
                自身.通告.pop(键,None)

    def 已通告(自身,键:str)->object:
        '一次出站消息存完之后的已存消息；没有这次出站就是 None'
        with 自身.锁:
            交接=自身.通告.get(键)
        if 交接 is None:
            return None
        return 交接.result()

    def 存入自有(自身,机器人:dict,结果:dict,第一段:dict)->dict|None:
        '把出站消息存下来。聊天没被准入就是 None'
        #聊天没被准入，这条出站消息不存
        目标=结果['handle']['target']
        来源=None
        for 候选 in 自身.来源.列出():
            if 准入工具.准入聊天(候选,机器人['id'],目标['chat']):
                来源=候选
                break
        if 来源 is None:
            return None
        聊天={
            'key':键工具.聊天键(机器人['id'],目标['chat']['id']),
            'bot':机器人['id'],
            'ref':目标['chat'],
            'source':来源.标识,
        }
        #引用、线程和发送者：被引用消息上有的就继承
        引用=自身.引用节点(结果['handle']['content'])
        被引用=None
        if 引用 is not None:
            候选引用=自身.存储.获取(键工具.消息键(机器人['id'],引用['id']))
            if 候选引用 is not None and 候选引用['chat']['key']==聊天['key']:
                被引用=候选引用
        线程=None
        if 第一段.get('thread') is not None:
            线程={'id':第一段['thread']['id']}
            if 第一段['thread'].get('root') is not None:
                线程['root']=第一段['thread']['root']
        elif 被引用 is not None and 被引用.get('thread') is not None:
            线程=dict(被引用['thread'])
        发送者={'id':机器人['selfId'],'isBot':True,'self':True}
        if 机器人.get('user') is not None and 机器人['user'].get('name') is not None:
            发送者['name']=机器人['user']['name']
        #草稿按入站预算封顶后存成 none，不进入派发
        草稿={
            'key':键工具.消息键(机器人['id'],第一段['id']),
            'chat':聊天,
            'sender':发送者,
            'content':结果['handle']['content'],
            'text':文本工具.取文本(结果['handle']['content']),
            'mentions':{'self':False,'all':False,'users':[]},
            'addressed':False,
            'time':第一段['time'] if 第一段.get('time') else 当前毫秒(),
            'via':'self',
        }
        if 第一段.get('aliases') is not None and len(第一段['aliases'])>0:
            草稿['aliases']=list(第一段['aliases'])
        if 线程 is not None:
            草稿['thread']=线程
        if 被引用 is not None and 被引用.get('referrer') is not None:
            草稿['referrer']=被引用['referrer']
        有界=自身.自有消息有界(草稿)
        自身.存储.触碰聊天(有界['chat'])
        return 自身.存储.存入(有界,'none')

    def 引用节点(自身,内容:dict)->dict|None:
        '出站内容里的 <quote> 元素'
        for 子节点 in (内容.get('children') or []):
            if 子节点.get('type')=='quote':
                return 子节点.get('attrs') or {}
        return None

    def 自有消息有界(自身,草稿:dict)->dict:
        '按入站消息的预算给自有消息封顶。超预算时只存正文开头'
        预算=自身.配置.最大输入字节
        if 字节工具.输入字节数(草稿)<=预算:
            return 草稿
        #存下的草稿正文写了两遍（content 与 text），JSON 还会转义其中一部分（换行与引号两个字节，控制字符六个），
        #所以按产出记录再量一次，缩到装得下为止
        空间=max(1,(预算-自有信封字节数)//2)
        有界=字节裁剪工具.只留开头(草稿,空间)
        while 字节工具.输入字节数(有界)>预算 and 空间>1:
            空间=空间//2
            有界=字节裁剪工具.只留开头(草稿,空间)
        自身.上下文.日志.警告(f'即时通讯自有消息 {草稿["key"]} 超过 maxInputBytes（{预算}）；只存了正文')
        return 有界

    def 挂起(自身):
        '在放行之前不派发任何消息；每帧照常存下并回执'
        自身.挂起=True

    def 放行(自身):
        '结束挂起并派发挂起期间存下的一切'
        if not 自身.挂起:
            return
        自身.挂起=False
        自身.抽水()

    def 抽水(自身):
        '踢一下派发循环（新消息、启动补派、重试定时器）。聊天之间并行，从不抛出'
        if 自身.已拆 or 自身.挂起:
            return
        待办=自身.存储.待派发()
        if len(待办)==0:
            return
        分组={}
        for 状态 in 待办:
            聊天=状态['message']['chat']['key']
            if 聊天 in 分组:
                分组[聊天].append(状态)
            else:
                分组[聊天]=[状态]
        for 聊天,组 in 分组.items():
            with 自身.锁:
                if 聊天 in 自身.排空表:
                    自身.更多.add(聊天)
                    continue
            自身.开始排空(聊天,组)

    def 开始排空(自身,聊天:str,组:list):
        '排干一个聊天的待办；排干期间同一聊天又来了工作，就在同一线程里接着排'
        标记=threading.Event()
        with 自身.锁:
            自身.排空表[聊天]=标记

        def 工作():
            '按 seq 顺序逐条派发，第一条失败就停下；期间新到的同聊天工作接在后面'
            待派=组
            try:
                while len(待派)>0 and not 自身.已拆:
                    for 状态 in 待派:
                        if 自身.已拆:
                            return
                        if not 自身.派发一条(状态):
                            return
                    with 自身.锁:
                        还有=聊天 in 自身.更多
                        自身.更多.discard(聊天)
                    if not 还有:
                        return
                    待派=[状态 for 状态 in 自身.存储.待派发() if 状态['message']['chat']['key']==聊天]
            finally:
                with 自身.锁:
                    if 自身.排空表.get(聊天) is 标记:
                        del 自身.排空表[聊天]
                标记.set()
        try:
            线程调度器.启动线程('D4',工作,'即时通讯派发')
        except 线程调度错误 as 错误:
            #线程不够用就留到下一拍到点再试，记录本来就是 pending
            with 自身.锁:
                自身.排空表.pop(聊天,None)
                自身.更多.discard(聊天)
            标记.set()
            自身.上下文.日志.警告(f'即时通讯派发线程启动失败：{错误}')

    def 空闲(自身):
        '等到没有派发在跑（测试与拆除用）'
        while True:
            with 自身.锁:
                待等=list(自身.排空表.values())
            if len(待等)==0:
                return
            for 标记 in 待等:
                标记.wait()

    def 派发一条(自身,状态:dict)->bool:
        '对一条记录跑瀑布并记下结局；失败就让它留在 pending 等下一遍'
        #来源还没登记就停住这一条；规则没了就结成 ignored
        消息=状态['message']
        来源=自身.来源[消息['chat']['source']]
        try:
            if 来源 is None:
                #重启之后规则可能还没登记：这个聊天要等它，后面的消息排在这一条后面
                if 自身.来源.等待中(当前毫秒()):
                    return False
                #准入它的规则没了（配置改动或撤回），一直重试永远不会成功
                自身.存储.结算(消息['key'],{'kind':'ignored','reason':'source '+消息['chat']['source']+' removed'})
                return True
            #来源还在就跑 im/message，没有派发会话就记成忽略
            参数=自身.事件之(消息,来源)
            未处理=自身.未处理
            if 未处理 is None:
                def 最内层(*_位置参数:object)->dict:
                    '没有派发会话时，没人接手的消息就是被忽略'
                    return {'kind':'ignored'}
            else:
                def 最内层(*_位置参数:object)->object:
                    '最内层监听器：源派发会话'
                    return 未处理(参数)
            结局=自身.上下文.链式拦截('im/message',参数,最内层)
            自身.存储.结算(消息['key'],结局)
            return True
        #永久超预算的结掉，其余失败留在 pending
        except 即时通讯错误 as 错误:
            if isinstance(错误,即时通讯容量) and 错误.permanent:
                #这条消息永远派发不了：它超出了投递预算。结掉它才能让这个聊天继续，
                #否则一条超限消息会一直 pending，后面包括 /stop 与 /clear 在内的消息都排在它后面
                自身.上下文.日志.警告(f'即时通讯消息 {消息["key"]} 无法派发，已丢弃：{错误}')
                try:
                    自身.存储.结算(消息['key'],{'kind':'ignored','reason':str(错误)})
                except 即时通讯错误 as 失败:
                    自身.上下文.日志.错误(f'即时通讯消息 {消息["key"]} 无法结算：{失败}')
                    return False
                return True
            自身.上下文.日志.警告(f'即时通讯消息 {消息["key"]} 没有派发，仍在待办：{错误}')
            return False

    def 拆除(自身):
        '停止接收与抽水。已收下的帧先跑完，未派发的记录留到下次启动'
        自身.已拆=True
        自身.空闲()
        自身.写锁.acquire()
        自身.写锁.release()


################################ 准入 ################################

class 准入工具:
    '准入规则对机器人、聊天与发送者的判定'
    @staticmethod
    def 准入聊天(来源:准入规则,机器人:str,聊天引用:dict)->bool:
        '规则是否点名这个机器人（或任意机器人）与这个聊天（或任意聊天）'
        if 来源.机器人!='*' and 来源.机器人!=机器人:
            return False
        名单=来源.聊天
        聊天标识=聊天引用['id']
        if 名单 is None or len(名单)==0:
            return True
        return 聊天标识 in 名单

    @staticmethod
    def 允许发送者(名单:tuple|None,发送者标识:str)->bool:
        '缺席或为空的名单放行一切'
        if 名单 is None or len(名单)==0:
            return True
        return 发送者标识 in 名单


################################ 字节 ################################

class 字节裁剪工具:
    '超预算草稿只留正文开头'
    @staticmethod
    def 只留开头(草稿:dict,空间:int)->dict:
        '只保留装得进字节预算的那段正文开头'
        已用=0
        截到=0
        for 字符 in 草稿['text']:
            已用=已用+len(字符.encode('utf-8'))
            if 已用>空间:
                break
            截到=截到+1
        正文=草稿['text'][:截到]
        下一=dict(草稿)
        下一['content']={'type':'message','children':[{'type':'text','attrs':{'content':正文}}]}
        下一['text']=正文
        return 下一

'与平台无关的即时通讯宿主。核心存下已准入的消息、跑 im/message 瀑布、托管会话、带耐久回执地发布出站消息、跟踪会话的轮次活动并驱动输出渲染器；它自己从不渲染平台输出。派发器、会话命令与输出渲染器都是别的插件'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from ...依赖.cordis import 服务
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from .协议 import 准入规则
from ...依赖.schemastery import 字典字段
from ...工具.线程调度 import 线程调度器
from ...基础设施.通用工具 import 当前毫秒
from .异常 import 即时通讯错误,即时通讯不可用,即时通讯准入错误,即时通讯容量
from .协议 import 校验配置,拆分键,消息键,输入字节数,限时平台读取,派发段落名,派发段落顺序
from .来源 import 来源登记表
from .存储 import 消息存储
from .媒体 import 媒体存储
from .格式 import 格式化器
from .活动 import 活动追踪器
from .托管 import 智能体宿主
from .会话 import 会话宿主
from .发送 import 发送器
from .接收 import 接收队列
from .派发 import 派发登记
from .输出 import 输出登记表,输入面
from .工具 import 登记工具,工具宿主
from .接口 import 消息事件之,草稿之,含未读转发

__all__=['即时通讯服务','配置']

配置=字典字段()


class 即时通讯服务(服务):
    '单进程宿主：按顺序启动各子模块，按相反顺序拆除'
    依赖=['satori','agents','sessions','sessionPersistence','storageDomain','attachments']
    Config=配置

    def __init__(自身,上下文:上下文,配置值:object=None):
        '装配全部子模块；启动与拆除在 初始化 里'
        super().__init__(上下文,'im')
        自身.主场=上下文
        自身.配置=校验配置(配置值)
        自身.存储=消息存储(上下文,自身.配置)
        自身.媒体=媒体存储(上下文,自身.配置)
        自身.格式化=格式化器(上下文,自身.配置,自身.存储,自身.媒体)
        自身.智能体宿主=智能体宿主(上下文)
        自身.会话宿主=会话宿主(上下文,自身.配置,自身.智能体宿主,自身.格式化)
        自身.派发登记=派发登记(自身.会话宿主)
        自身.来源=来源登记表(自身.配置,自身.校验来源,自身.来源已变)
        自身.发送器=发送器(上下文,自身.配置,{
            'store':自身.存储,
            'sessions':自身.会话宿主,
            'source':自身.来源.获取,
            'announced':自身.通告之,
        })
        自身.接收=接收队列(上下文,自身.配置,自身.存储,自身.来源,自身.造事件,自身.派发登记.处理)
        自身.活动=活动追踪器(上下文,自身.会话宿主.托管,自身.会话宿主.触发器)
        自身.输出=输出登记表(上下文,输入面(自身.存储.聊天,自身.来源.获取,自身.存储),自身.发送器)
        自身.定时器=None
        自身.已拆=False

    def 初始化(自身):
        '按依赖顺序启动，交出一个按相反顺序拆除的拆除器'
        上下文=自身.主场
        自身.接收.挂起()
        自身.会话宿主.挂起()
        自身.存储.启动()
        自身.会话宿主.启动()
        自身.发送器.启动()
        自身.来源.启动(当前毫秒())
        自身.活动.启动()
        自身.输出.启动()
        自身.主场.监听('satori/receive',自身.收到帧)

        def 挂工具(作用域:上下文):
            '工具与提示词段落：有 tools 与 systemPrompt 时登记'
            登记工具(作用域,自身.宿主面(),自身.配置)
        上下文.依赖启动(['tools','systemPrompt'],挂工具)

        def 挂派发段落(作用域:上下文):
            '一个段落服务全部派发会话'
            作用域.systemPrompt.段落({
                'name':派发段落名,
                'order':派发段落顺序,
                'interpolate':False,
                'text':自身.派发登记.指引,
            })
        上下文.依赖启动(['systemPrompt'],挂派发段落)
        自身.接收.放行()
        自身.会话宿主.放行()
        自身.定时器=线程调度器.排间隔(自身.配置.重试间隔毫秒,自身.心跳)
        def 寿命():
            '先停定时器与派发，再逐层关闭存储'
            def 拆除():
                自身.拆除全部()
            return 拆除
        上下文.副作用(寿命,'im')

    def 收到帧(自身,会话:dict):
        '平台收到一帧：交给接收队列，它返回时记录已耐久，适配器那之后才回执平台'
        自身.接收(会话)

    def 心跳(自身):
        '定时拍：重新派发待办、重试投递、清扫过期记录'
        if 自身.已拆:
            return
        try:
            自身.接收.抽水()
            自身.会话宿主.重试()
            自身.存储.清扫(当前毫秒())
        except 即时通讯错误 as 错误:
            #一拍失败不能停掉后续的拍
            自身.主场.日志.警告(f'即时通讯定时拍失败：{错误}')

    def 拆除全部(自身):
        '按与启动相反的顺序拆掉全部子模块'
        if 自身.已拆:
            return
        自身.已拆=True
        自身.会话宿主.挂起()
        if 自身.定时器 is not None:
            自身.定时器()
            自身.定时器=None
        自身.接收.拆除()
        自身.输出.拆除()
        自身.智能体宿主.全部拆除()
        自身.会话宿主.关闭()
        自身.发送器.关闭()
        自身.存储.关闭()

    def 校验来源(自身,来源:准入规则):
        '规则提供之前先建一次它的派发者，派发配置不合法就在这里拒绝'
        自身.派发登记.构造(来源)

    def 来源已变(自身,来源:准入规则,在场:bool):
        '规则加上或撤回之后同步派发者，再让待办消息重新派发'
        自身.派发登记.更新(来源,在场)
        自身.接收.抽水()

    def 造事件(自身,消息:dict,来源:准入规则)->dict:
        '一条已准入消息的瀑布参数，三个助手都绑在它所在的聊天上'
        聊天=消息['chat']['key']

        def 回复(内容:dict,选项:dict|None=None)->dict:
            '引用这条消息作答（并在它的线程里，如果有）'
            合并={} if 选项 is None else dict(选项)
            合并['quote']=消息['key']
            if 消息.get('thread') is not None:
                合并['thread']=消息['thread']['id']
            return 自身.发送器.发送(聊天,内容,合并)

        def 发送(内容:dict,选项:dict|None=None)->dict:
            '发进同一个聊天，不引用'
            return 自身.发送器.发送(聊天,内容,{} if 选项 is None else 选项)

        def 投递(目标:object,选项:dict|None):
            '把这条消息投进一个会话'
            合并={'id':消息['key'],'content':[消息]}
            if 选项 is not None:
                for 键,值 in 选项.items():
                    合并[键]=值
            return 自身.会话宿主.投递(目标,合并)

        try:
            机器人=自身.机器人(聊天)
        except 即时通讯错误:
            raise 即时通讯不可用(f'聊天 {聊天} 没有已挂载的机器人') from None
        return 消息事件之(消息,来源,机器人,回复,发送,投递)

    def 通告之(自身,消息键值:str)->object:
        '一次出站消息存完之后的已存消息'
        return 自身.接收.已通告(消息键值)

    def 来源规则(自身,标识:str)->准入规则|None:
        '按标识取一条准入规则；没有就是 None'
        return 自身.来源[标识]

    def 发送(自身,聊天:str,内容:dict,选项:dict|None=None)->dict:
        '往一个已准入聊天发布内容；带 operationId 时记耐久回执'
        return 自身.发送器.发送(聊天,内容,选项)

    def 流(自身,聊天:str,选项:dict|None=None)->dict:
        '打开一条流式发布'
        return 自身.发送器.流(聊天,选项)

    def 格式化(自身,消息列表:list,选项:dict|None=None)->list:
        '把已存消息渲染成模型读的用户内容'
        return 自身.格式化(消息列表,选项)

    def 机器人(自身,聊天:str)->dict:
        '服务这个聊天的已挂载机器人'
        标识=拆分键(聊天)['bot']
        for 候选 in 自身.主场.bots:
            if 候选['id']==标识:
                return 候选
        raise 即时通讯不可用(f'聊天 {聊天} 没有已挂载的机器人 {标识}')

    def 聊天(自身,键:str)->dict|None:
        '一个已准入聊天的留存记录；从未准入过就是 None'
        return 自身.存储.聊天(键)

    def 读取消息(自身,聊天:str,标识:str)->dict:
        '一条消息：本部署收过就取存储里的，否则问平台并把读回的那条按入站存下'
        机器人=自身.机器人(聊天)
        已知=自身.存储.获取(消息键(机器人['id'],标识))
        if 已知 is not None:
            #消息键是按机器人分的、不是按聊天分的，一个机器人服务它被加进去的每个聊天：
            #存下的消息必须属于工具问的那个聊天，否则绑定在一个聊天上的会话能读到另一个聊天的消息
            if 已知['chat']['key']!=聊天:
                raise 即时通讯准入错误(f'消息 {标识} 属于聊天 {已知["chat"]["key"]}，不是 {聊天}')
            return 自身.展开(机器人,已知)
        记录=自身.聊天(聊天)
        if 记录 is None:
            raise 即时通讯准入错误(f'聊天 {聊天} 从未被准入，读不了消息 {标识}')
        读取=getattr(机器人,'getMessage',None)
        if 读取 is None:
            raise 即时通讯不可用(f'机器人 {机器人["id"]} 不能按 id 读单条消息')
        消息=限时平台读取(读取,(记录['ref'],标识),自身.配置.平台超时毫秒,
            f'即时通讯消息 {标识} 读取')
        #存储那支查过聊天，因为消息键是按机器人分的；平台读取也要查同一件事，
        #因为 getMessage 只把聊天当路由提示，一个机器人服务它被加进去的每个聊天
        if 消息['chat']['id']!=记录['ref']['id']:
            raise 即时通讯准入错误(f'消息 {标识} 属于聊天 {消息["chat"]["id"]}，不是 {记录["ref"]["id"]}')
        来源=None
        for 候选 in 自身.来源.列出():
            if 归属准入(候选,机器人['id'],消息):
                来源=候选
                break
        if 来源 is None:
            raise 即时通讯准入错误(f'聊天 {聊天} 的消息 {标识} 不被任何准入规则准入')
        草稿=草稿之(机器人,消息,来源,'platform')
        if 输入字节数(草稿)>自身.配置.最大输入字节:
            raise 即时通讯容量(f'消息 {标识} 超过配置的字节上限（{自身.配置.最大输入字节} 字节）')
        return 自身.存储.存入(草稿,'none')

    def 展开(自身,机器人:dict,消息:dict)->dict:
        '一条已存消息，把它事件带不来的那部分（合并转发的条目）补上；平台交不回来的就留着占位'
        if not 含未读转发(消息['content']):
            return 消息
        读取=getattr(机器人,'getMessage',None)
        if 读取 is None:
            return 消息
        try:
            重读=限时平台读取(读取,(消息['chat']['ref'],拆分键(消息['key'])['id']),
                自身.配置.平台超时毫秒,f'即时通讯消息 {消息["key"]} 展开')
        except 即时通讯错误 as 错误:
            #引用本身仍可读：平台交不回来的部分留着占位
            自身.主场.日志.警告(f'即时通讯消息 {消息["key"]} 无法展开：{错误}')
            return 消息
        if 含未读转发(重读['content']):
            return 消息
        下一=dict(消息)
        下一['content']=重读['content']
        下一['text']=_取文本(重读['content'])
        return 下一

    def 成员(自身,聊天:str,游标:object=None,每页:object=None)->object:
        '一个聊天列出的成员里的一页：提及寻址的 id 与显示名'
        机器人=自身.机器人(聊天)
        记录=自身.聊天(聊天)
        if 记录 is None:
            raise 即时通讯准入错误(f'聊天 {聊天} 从未被准入，列不了它的成员')
        列举=getattr(机器人,'members',None)
        if 列举 is None:
            raise 即时通讯不可用(f'机器人 {机器人["id"]} 不能列聊天成员')
        return 限时平台读取(列举,(记录['ref'],游标,每页),自身.配置.平台超时毫秒,
            f'即时通讯聊天 {聊天} 成员列出')

    def 状态(自身)->dict:
        '部署的快照：机器人、规则、会话、待办与最近消息'
        机器人=[]
        for 候选 in 自身.主场.bots:
            机器人.append({'id':候选['id'],'platform':候选['platform'],'sid':候选.get('sid'),'status':候选['status']})
        return {
            'bots':机器人,
            'sources':[项.转字典() for 项 in 自身.来源.列出()],
            'sessions':自身.会话宿主.列出(),
            'pendingDeliveries':自身.会话宿主.待投递数(),
            'pendingMessages':len(自身.存储.待派发()),
            'recent':自身.存储.最近(20),
        }

    def 宿主面(自身)->object:
        '工具需要的那一份宿主面'
        return 工具宿主(自身.发送,自身.读取消息,自身.成员,自身.机器人,
            自身.会话宿主,自身.存储,自身.输出,自身.媒体)


def 归属准入(来源:准入规则,机器人:str,消息:dict)->bool:
    '规则是否准入这条入站消息'
    if 来源.机器人!='*' and 来源.机器人!=机器人:
        return False
    名单=来源.聊天
    if 名单 is not None and len(名单)>0 and 消息['chat']['id'] not in 名单:
        return False
    用户=来源.用户
    if 用户 is None or len(用户)==0:
        return True
    return 消息['sender']['id'] in 用户


def _取文本(内容:dict)->str:
    '内容树的纯文本'
    片段=[]
    def 收集(节点:dict):
        种类=节点.get('type')
        属性=节点.get('attrs') or {}
        if 种类=='text':
            片段.append(属性.get('content',''))
        elif 种类=='at':
            名字=属性.get('name')
            片段.append('@'+(名字 if isinstance(名字,str) and len(名字)>0 else str(属性.get('id',''))))
        elif 种类 in ('img','file','audio','video'):
            片段.append('['+str(属性.get('alt') or 属性.get('name') or 种类)+']')
        for 子节点 in (节点.get('children') or []):
            收集(子节点)
    收集(内容)
    return ''.join(片段)


default=即时通讯服务

from threading import Event as 事件
from ...模型后端.llm import 创建用户消息
from ...模型后端.llm import 展开助手流
from .异常 import 冒烟错误

__all__=['驱动夹具轮次','累加用量','助手文本']#仅中文公开名

def 累加用量(合计,步进):
    '把一步用量累加进合计'
    下一={
        'inputTokens':(合计 or {}).get('inputTokens',0)+步进.get('inputTokens',0),
        'outputTokens':(合计 or {}).get('outputTokens',0)+步进.get('outputTokens',0),
    }
    for 键 in ('cacheReadTokens','cacheWriteTokens','reasoningTokens'):
        if (合计 or {}).get(键) is not None or 步进.get(键) is not None:
            下一[键]=(合计 or {}).get(键,0)+步进.get(键,0)
    return 下一

def 助手文本(事件):
    '从 assistant/message 事件拼接文本块'
    数据=事件.get('data') if isinstance(事件,dict) else getattr(事件,'data',None)
    消息=数据.get('message') if isinstance(数据,dict) else getattr(数据,'message',None)
    内容=消息.get('content') if isinstance(消息,dict) else getattr(消息,'content',None)
    if not isinstance(内容,list):
        return None
    块列表=[块 for 块 in 内容 if (块.get('type') if isinstance(块,dict) else getattr(块,'type',None))=='text']
    if len(块列表)==0:
        return None
    return ''.join((块.get('text') if isinstance(块,dict) else 块.text) for 块 in 块列表)

def 唯一根智能体(上下文):
    '要求恰好一个已配置根智能体'
    注册表=上下文.获取服务('agents')
    if 注册表 is None:
        raise 冒烟错误('夹具轮次需要恰好一个顶层 agent，实际为 0')
    根列表=注册表.诸根()
    if len(根列表)==0:
        已发布=事件()#首次发布门闩
        def 已创建(派发对象,_智能体):
            '首次发布时放行'
            解除()
            已发布.set()
        解除=上下文.监听('agent/created',已创建)
        已发布.wait()
        根列表=注册表.诸根()
    if len(根列表)!=1:
        raise 冒烟错误(f'夹具回合必须恰好有一个顶层智能体，实际是 {len(根列表)}')
    return 根列表[0]

def 驱动夹具轮次(上下文,选项):
    '从持久收件箱回执驱动一次任务直至整智能体空闲'
    智能体=唯一根智能体(上下文)
    智能体.whenIdle()
    消息=创建用户消息({
        'content':[{'type':'text','text':选项['task']}],
        'source':{'kind':'user'},
    })
    已接纳=False
    输出=['']#助手输出（可变盒）
    用量按步={}
    def 监听会话事件(派发对象,会话,事件):
        '转发观察者并收集输出与用量'
        #接纳前只认本会话里插进这条用户消息的收件箱拼接
        nonlocal 已接纳
        if 会话 is not 智能体.session:
            return
        类型=事件.get('type') if isinstance(事件,dict) else getattr(事件,'type',None)
        数据=事件.get('data') if isinstance(事件,dict) else getattr(事件,'data',None)
        if not 已接纳:
            if 类型!='agent/inbox/spliced':
                return
            插入=数据.get('inserted') if isinstance(数据,dict) else getattr(数据,'inserted',[])
            消息标识=消息.get('id') if isinstance(消息,dict) else getattr(消息,'id',None)
            if not any((项.get('id') if isinstance(项,dict) else getattr(项,'id',None))==消息标识 for 项 in 插入):
                return
            已接纳=True
        #接纳后把事件交给观察者
        观察=选项.get('onEvent')
        if 观察 is not None:
            观察(智能体.session.id,事件)
        #助手消息用最终文本和用量盖住这一步
        if 类型=='assistant/message':
            文本=助手文本(事件)
            if 文本 is not None:
                输出[0]=文本
            用量=数据.get('usage') if isinstance(数据,dict) else getattr(数据,'usage',None)
            if 用量 is not None:
                回合=数据.get('turn') if isinstance(数据,dict) else getattr(数据,'turn',None)
                步进=数据.get('step') if isinstance(数据,dict) else getattr(数据,'step',None)
                用量按步[f'{回合}/{步进}']=用量
        elif 类型=='assistant/attempt':
            流=数据.get('stream') if isinstance(数据,dict) else getattr(数据,'stream',None)
            用量块=None
            for 成员 in 展开助手流(流 or []):#展开后从前往后，后者覆盖
                块=成员.get('chunk') if isinstance(成员,dict) else None
                if isinstance(块,dict) and 块.get('type')=='usage':
                    用量块=块
            if 用量块 is not None:
                回合=数据.get('turn') if isinstance(数据,dict) else getattr(数据,'turn',None)
                步进=数据.get('step') if isinstance(数据,dict) else getattr(数据,'step',None)
                用量按步[f'{回合}/{步进}']=用量块['usage']
    解除监听=上下文.监听('session/event',监听会话事件)
    try:
        智能体.followup(消息)
        智能体.whenIdle()
    finally:
        解除监听()
    上下文.sessions.flush(智能体.session)
    用量=None
    for 步进用量 in 用量按步.values():
        用量=累加用量(用量,步进用量)
    结果={
        'type':'result',
        'sessionId':智能体.session.id,
        'output':输出[0],
    }
    if 用量 is not None:
        结果['usage']=用量
    return 结果

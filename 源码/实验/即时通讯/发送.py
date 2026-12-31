'出站发布（ctx.im.send 与 ctx.im.stream）：写授权核验、按 operationId 的耐久回执、自有消息归属'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查,Literal
lazy import threading
lazy from pydantic import BaseModel,ConfigDict,Field
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from .协议 import 即时通讯配置
    from .会话 import 会话宿主
lazy from concurrent.futures import Future
lazy from ...基础设施.通用工具 import 当前毫秒
lazy from ...存储.存储域 import 域声明,域表
lazy from .异常 import 即时通讯错误,即时通讯冲突,即时通讯准入错误,即时通讯容量,即时通讯不可用
lazy from .协议 import 键工具,字节工具,键链
lazy from .接收 import 准入工具

__all__=['发送器','回执域声明','引用工具','授予链工具','线程工具']

class 回执记录(BaseModel):
    '一条出站派发的耐久回执'
    model_config=ConfigDict(extra='allow',populate_by_name=True,frozen=True)
    聊天:str=Field(alias='chat',description='聊天键')
    会话:str|None=Field(None,alias='session',description='投递到的会话')
    摘要:str=Field(alias='digest',description='内容摘要')
    状态:Literal['pending','confirmed','failed','uncertain','partial']=Field(
        alias='status',description='派发状态')
    消息:str|None=Field(None,alias='message',description='平台返回的消息标识')
    错误:str|None=Field(None,alias='error',description='失败说明')
    创建时刻:float=Field(alias='createdAt',description='创建时刻的纪元毫秒')


回执域声明=域声明(
    名称='im_receipts',
    版本=1,
    表声明项=(('receipts',域表(回执记录)),),
)

未记录结局='这次操作先前那一次派发没有留下耐久回执；先看一眼聊天，确实没到再有意重发。'
被拒前缀='聊天平台拒绝了这次发布：'
丢弃前缀='发布在派发之前被丢弃，没有消息发出：'


class 发送器:
    '出站发送器：可写绑定、幂等回执、自有消息归属'

    def __init__(自身,上下文:上下文,配置:即时通讯配置,依赖:dict):
        '依赖提供存储、会话查询、来源查询与出站通告'
        自身.上下文=上下文
        自身.配置=配置
        自身.依赖=依赖
        自身.锁=threading.RLock()
        自身.域=None
        自身.回执表={}
        自身.归属表={}
        自身.链=键链()
        自身.在途=set()

    def 启动(自身):
        '打开 im_receipts 域并装载先前进程记录的回执'
        域=自身.上下文.storageDomain.open(回执域声明)
        自身.域=域
        for 标识,回执 in 域.receipts.entries():
            自身.索引(标识,回执)

    def 关闭(自身):
        '等在途派发落定，再关域'
        自身.链.排空()
        with 自身.锁:
            在途=list(自身.在途)
        for 完成 in 在途:
            完成.wait()
        with 自身.锁:
            域=自身.域
            自身.域=None
            自身.回执表.clear()
            自身.归属表.clear()
        if 域 is not None:
            域.close()

    def 发送(自身,聊天:str,内容:dict,选项:dict|None=None)->dict:
        '发布一条消息。带 operationId 时耐久且幂等'
        选项={} if 选项 is None else 选项
        线程=自身.授权(聊天,选项.get('session'),选项)
        目标=自身.目标(聊天,选项,线程)
        引用=自身.引用标识(聊天,选项.get('quote'))
        标识=选项.get('operationId')
        if 标识 is None:
            结果=自身.立即发布(聊天,内容,目标,选项,引用)
            if 结果['status']!='confirmed' and 结果.get('dropped') is not True:
                会话说明=str(选项.get('session')) if 选项.get('session') is not None else '-'
                自身.上下文.日志.警告(
                    f'即时通讯发往 {聊天}（会话 {会话说明}）的发布没有确认（{结果["status"]}）：{结果.get("error")}')
            return 结果

        def 执行带回执发布():
            '同一个 operationId 上的发布串行：重放直接返回记录下来的结局'
            return 自身.带回执发布(标识,聊天,目标,内容,引用,选项)

        return 自身.链.运行(标识,执行带回执发布)

    def 立即发布(自身,聊天:str,内容:dict,目标:dict,选项:dict,引用:str|None)->dict:
        '不带回执的一次发布：先跑重写瀑布，再派发'
        草稿=自身.改写草稿(聊天,内容,选项)
        if 草稿.get('drop') is not None:
            return {'status':'failed','dropped':True,'error':丢弃前缀+草稿['drop']}
        完成=Future()
        with 自身.锁:
            自身.在途.add(完成)
        try:
            return 自身.派发(自身.机器人(聊天),目标,引用工具.加引用(草稿['content'],引用),选项)
        finally:
            with 自身.锁:
                自身.在途.discard(完成)
            完成.set()

    def 改写草稿(自身,聊天:str,内容:dict,选项:dict)->dict:
        '跑 im/before-send 瀑布：监听器可以替换内容，也可以置 drop 让这次不发出'
        草稿={'chat':聊天,'content':内容,'options':选项,'original':内容}

        def 最内层(*_位置参数:object)->object:
            '没有监听器时原样通过'
            return None

        try:
            自身.上下文.链式拦截('im/before-send',草稿,最内层)
        except Exception as 错误:
            #坏掉的改写者不能让模型丢掉这条消息
            自身.上下文.日志.警告(f'即时通讯 before-send 监听器在 {聊天} 上失败；按原样发出：{错误}')
            return {'chat':聊天,'content':内容,'options':选项,'original':内容}
        return 草稿

    def 带回执发布(自身,标识:str,聊天:str,目标:dict,内容:dict,引用:str|None,选项:dict)->dict:
        '先记 pending，再派发，最后记结局；同一个 id 重放只返回记录下来的结局'
        指纹=字节工具.摘要十六进制({'content':引用工具.加引用(内容,引用),'quote':选项.get('quote'),'thread':选项.get('thread')})
        with 自身.锁:
            先前=自身.回执表.get(标识)
        if 先前 is not None:
            if 先前['digest']!=指纹 or 先前['chat']!=聊天:
                raise 即时通讯冲突(f'即时通讯操作 {标识} 已经用于另一次发布')
            return 自身.回执结果(先前)
        机器人=自身.机器人(聊天)
        待定={'chat':聊天,'digest':指纹,'status':'pending','createdAt':当前毫秒()}
        if 选项.get('session') is not None:
            待定['session']=选项['session']
        自身.留位(标识,待定)
        草稿=自身.改写草稿(聊天,内容,选项)
        if 草稿.get('drop') is not None:
            结果={'status':'failed','dropped':True,'error':丢弃前缀+草稿['drop']}
        else:
            结果=自身.派发(机器人,目标,引用工具.加引用(草稿['content'],引用),选项)
        try:
            自身.结算(标识,待定,结果)
        except 即时通讯错误 as 错误:
            自身.上下文.日志.错误(f'即时通讯发布 {标识} 的结局没能存下；再次发送之前先看聊天：{错误}')
            return {'status':'uncertain','error':未记录结局}
        return 结果

    def 派发(自身,机器人:dict,目标:dict,内容:dict,选项:dict)->dict:
        '往平台发一次；失败按其性质落成回执状态，绝不声称已投递'
        发送选项={}
        标识键=选项.get('idempotencyKey')
        if 标识键 is None:
            标识键=选项.get('operationId')
        if 标识键 is not None:
            发送选项['idempotencyKey']=标识键
        try:
            结果=机器人['send'](目标,内容,发送选项)
        except Exception as 错误:
            return 发布结果工具.失败结果(错误)
        自身.归属(结果['handle'],选项.get('session'))
        return 自身.发布结果(结果)

    def 发布结果(自身,结果:dict)->dict:
        '把平台发送结果整成发布结果，并补上存下的自有消息'
        部件=结果['handle'].get('parts') or []
        键=None
        if len(部件)>0:
            键=键工具.消息键(结果['handle']['bot'],部件[0]['id'])
        消息=None
        if 键 is not None:
            消息=自身.依赖['store'].获取(键)
            if 消息 is None and 自身.依赖.get('announced') is not None:
                try:
                    消息=自身.依赖['announced'](键)
                except 即时通讯错误 as 错误:
                    #平台已经发出并答复了，只有本机这份拷贝没存下：本机写失败不能把已确认的发布改成结果不明
                    自身.上下文.日志.警告(f'即时通讯自有消息 {键} 没有存下：{错误}')
        发布={'status':'confirmed','handle':结果['handle']}
        if 结果.get('report') is not None:
            发布['report']=结果['report']
        if 消息 is not None:
            发布['message']=消息
        return 发布

    def 流(自身,聊天:str,选项:dict|None=None)->dict:
        '打开一条流式发布。带 operationId 时回执随流一起结算'
        选项={} if 选项 is None else 选项
        线程=自身.授权(聊天,选项.get('session'),选项)
        目标=自身.目标(聊天,选项,线程)
        机器人=自身.机器人(聊天)
        引用=自身.引用标识(聊天,选项.get('quote'))
        标识=选项.get('operationId')
        if 标识 is None:
            流=机器人['stream'](目标,选项)
            return 引用工具.包上引用(流,引用)
        with 自身.锁:
            先前=自身.回执表.get(标识)
        if 先前 is not None:
            raise 即时通讯冲突(f'即时通讯操作 {标识} 已经打开过一条流（{先前["status"]}）')
        待定={'chat':聊天,'digest':字节工具.摘要十六进制({'stream':True}),'status':'pending','createdAt':当前毫秒()}
        if 选项.get('session') is not None:
            待定['session']=选项['session']
        自身.留位(标识,待定)
        try:
            流=机器人['stream'](目标,选项)
        except Exception as 错误:
            结果=发布结果工具.失败结果(错误)
            自身.结算(标识,待定,结果)
            raise
        return 引用工具.包上引用(流,引用)

    def 授权(自身,聊天:str,会话:object,选项:dict)->str|None:
        '会话（或托管祖先）必须在这个聊天上有可写绑定；全部可写绑定都被线程限定时，发布只能落在那些线程里'
        #先收可写绑定；一条都没有就是 access
        if 会话 is None:
            return None
        可写=[]
        for 记录 in 授予链工具.授予链(自身.依赖['sessions'],会话):
            for 绑定 in 记录['bindings']:
                if 绑定['chat']==聊天 and 绑定['writable']:
                    可写.append(绑定)
        if len(可写)==0:
            raise 即时通讯准入错误(f'聊天 {聊天} 对会话 {会话} 不可写')
        限定=[绑定 for 绑定 in 可写 if 绑定.get('thread') is not None]
        允许线程=set(绑定['thread'] for 绑定 in 限定)
        显式=None
        if isinstance(选项.get('thread'),str):
            显式=选项['thread'].strip()
        引用=None
        if 选项.get('quote') is not None:
            引用=自身.依赖['store'].获取(选项['quote'])
        同聊天=None
        if 引用 is not None and 引用['chat']['key']==聊天:
            同聊天=引用
        #既没点线程也没点消息的发布，留在这次会话正在说话的线程里：渲染器引用触发器并继承那个线程
        被回答=None
        if 显式 is None and 同聊天 is None:
            被回答=自身.已答消息(聊天,会话)
        #有一条不限线程的绑定就放行，否则必须落在允许的线程里
        if len(限定)<len(可写):
            if 被回答 is None or 被回答.get('thread') is None:
                return None
            return 被回答['thread']['id']
        if 显式 is not None:
            if 显式 not in 允许线程:
                raise 线程工具.线程越界错误(聊天,会话,允许线程)
            return None
        if 同聊天 is not None:
            if not 线程工具.在允许线程里(同聊天,允许线程):
                raise 线程工具.线程越界错误(聊天,会话,允许线程)
            if 同聊天.get('thread') is not None:
                return None
            return 键工具.拆分键(同聊天['key'])['id']
        if 被回答 is None or not 线程工具.在允许线程里(被回答,允许线程):
            raise 线程工具.线程越界错误(聊天,会话,允许线程)
        if 被回答.get('thread') is not None:
            return 被回答['thread']['id']
        return 键工具.拆分键(被回答['key'])['id']

    def 已答消息(自身,聊天:str,会话:object)->dict|None:
        '这次会话最后回答的那条消息，且它属于这个聊天'
        触发器=自身.依赖['sessions'].触发器(会话)
        if 触发器 is None or 触发器['chat']['key']!=聊天:
            return None
        return 触发器

    def 目标(自身,聊天:str,选项:dict,线程:str|None=None)->dict:
        '一次发布的平台目标：已准入聊天的引用、线程要求，以及被引用或被回答消息的适配器回复上下文'
        已知=自身.依赖['store'].聊天(聊天)
        if 已知 is None:
            raise 即时通讯准入错误(f'聊天 {聊天} 没有被即时通讯准入')
        来源=自身.依赖['source'](已知['source'])
        if 来源 is None or not 准入工具.准入聊天(来源,已知['bot'],已知['ref']):
            raise 即时通讯准入错误(f'聊天 {聊天} 已经不再被即时通讯准入')
        要求线程=选项.get('thread') if 线程 is None else 线程
        目标={'chat':dict(已知['ref'])}
        if 要求线程 is not None:
            目标['thread']=要求线程
        回复上下文=选项.get('referrer')
        if 回复上下文 is None:
            回复上下文=自身.回复上下文(聊天,选项.get('quote'),要求线程)
        if 回复上下文 is not None:
            目标['referrer']=回复上下文
        return 目标

    def 回复上下文(自身,聊天:str,引用键:object,线程:object)->object:
        '被引用消息存下的 referrer，或该线程里一条已存消息的'
        if 引用键 is not None:
            引用=自身.依赖['store'].获取(引用键)
            if 引用 is None or 引用['chat']['key']!=聊天:
                return None
            return 引用.get('referrer')
        if isinstance(线程,str):
            标识=线程.strip()
            if len(标识)==0:
                return None
            for 消息 in 自身.依赖['store'].之前(聊天,float('inf'),1,自身.同线程且带上下文(标识)):
                return 消息.get('referrer')
        return None

    def 同线程且带上下文(自身,线程标识:str)->object:
        '线程里一条带 referrer 的消息'
        def 判定(候选:dict)->bool:
            '线程 id 或根 id 对上，并且存过 referrer'
            if 候选.get('referrer') is None:
                return False
            线程=候选.get('thread')
            if 线程 is None:
                return False
            return 线程.get('id')==线程标识 or 线程.get('root')==线程标识
        return 判定

    def 引用标识(自身,聊天:str,引用键:str|None)->str|None:
        '被引用消息在平台上的 id：有别名（如 QQ msg_idx）就用它；跨机器人、跨聊天、未存的引用一律拒绝'
        if 引用键 is None:
            return None
        if 键工具.拆分键(引用键)['bot']!=键工具.拆分键(聊天)['bot']:
            raise 即时通讯准入错误(f'被引用消息 {引用键} 属于另一个机器人，不能在 {聊天} 里引用')
        存下的=自身.依赖['store'].获取(引用键)
        if 存下的 is None or 存下的['chat']['key']!=聊天:
            raise 即时通讯准入错误(f'被引用消息 {引用键} 没有存在聊天 {聊天} 里，不能引用')
        别名=存下的.get('aliases')
        if 别名 is not None and len(别名)>0:
            return 别名[0]
        return 键工具.拆分键(引用键)['id']

    def 会话之(自身,消息键值:str)->object:
        '这条自有消息是哪个会话发的（按钮归属）'
        with 自身.锁:
            return 自身.归属表.get(消息键值)

    def 归属(自身,句柄:dict,会话:object):
        '记住一次发布的第一条平台消息属于哪个会话'
        部件=句柄.get('parts') or []
        if len(部件)==0 or 会话 is None:
            return
        with 自身.锁:
            自身.归属表[键工具.消息键(句柄['bot'],部件[0]['id'])]=会话

    def 结算(自身,标识:str,待定:dict,结果:dict):
        '记下一次操作实际观察到的结局'
        句柄=结果.get('handle')
        下一=dict(待定)
        下一['status']=结果['status']
        if 句柄 is not None and len(句柄.get('parts') or [])>0:
            下一['message']=键工具.消息键(句柄['bot'],句柄['parts'][0]['id'])
        if 结果.get('error') is not None:
            下一['error']=结果['error']
        自身.写回执(标识,下一)

    def 留位(自身,标识:str,回执:dict):
        '耐久记下 pending；容量满时先丢掉最旧的已结算回执，未结算的永不丢'
        with 自身.锁:
            表=自身.域.receipts
            while 表.size>=自身.配置.最大记录数:
                牺牲=None
                for 键,值 in 表.entries():
                    if 值['status']=='pending':
                        continue
                    if 牺牲 is None or 值['createdAt']<牺牲[1]['createdAt']:
                        牺牲=(键,值)
                if 牺牲 is None:
                    raise 即时通讯容量('即时通讯回执全是未结算的操作；再发之前先看聊天')
                表.pop(牺牲[0])
                自身.回执表.pop(牺牲[0],None)
            表[标识]=回执
            自身.索引(标识,回执)

    def 写回执(自身,标识:str,回执:dict):
        '覆盖一条回执'
        with 自身.锁:
            自身.域.receipts[标识]=回执
            自身.索引(标识,回执)

    def 索引(自身,标识:str,回执:dict):
        '把回执挂进两张表'
        自身.回执表[标识]=回执
        if 回执.get('message') is not None and 回执.get('session') is not None:
            自身.归属表[回执['message']]=回执['session']

    def 回执结果(自身,回执:dict)->dict:
        '已存回执当作一次发送结果。记着 pending 的派发读作 uncertain'
        消息=None
        if 回执.get('message') is not None:
            消息=自身.依赖['store'].获取(回执['message'])
        if 回执['status']=='pending':
            结果={'status':'uncertain','error':未记录结局}
            if 消息 is not None:
                结果['message']=消息
            return 结果
        结果={'status':回执['status']}
        if 回执.get('error') is not None:
            结果['error']=回执['error']
        if 消息 is not None:
            结果['message']=消息
        return 结果

    def 机器人(自身,聊天:str)->dict:
        '聊天对应的已挂载机器人'
        标识=键工具.拆分键(聊天)['bot']
        for 候选 in 自身.上下文.bots:
            if 候选['id']==标识:
                return 候选
        raise 即时通讯不可用(f'聊天 {聊天} 没有已挂载的机器人 {标识}')


################################ 结果 ################################

class 发布结果工具:
    '一次抛出的发布该落成什么回执状态'
    @staticmethod
    def 失败结果(错误:object)->dict:
        '按平台错误分类，绝不说成已确认'
        种类=getattr(错误,'kind',None)
        已发布=getattr(错误,'published',None)
        句柄=getattr(错误,'handle',None)
        if 种类=='partial' or 句柄 is not None:
            结果={'status':'partial'}
            if 句柄 is not None:
                结果['handle']=句柄
            if getattr(错误,'report',None) is not None:
                结果['report']=错误.report
            结果['error']=str(错误)
            return 结果
        if 种类=='render':
            结果={'status':'failed','error':str(错误)}
            if getattr(错误,'report',None) is not None:
                结果['report']=错误.report
            return 结果
        if 已发布=='no':
            return {'status':'failed','error':被拒前缀+str(错误)}
        return {'status':'uncertain','error':str(错误)}


class 引用工具:
    '回复引用在发布内容与流上的套用'
    @staticmethod
    def 加引用(内容:dict,引用标识:str|None)->dict:
        '把回复的 <quote> 元素放在一条发布内容的最前面；内容本身已是 <message> 根时就插成第一个子节点'
        if 引用标识 is None:
            return 内容
        引用节点={'type':'quote','attrs':{'id':引用标识},'children':[]}
        if 内容.get('type')=='message':
            拷贝=dict(内容)
            拷贝['children']=[引用节点]+list(内容.get('children') or [])
            return 拷贝
        return {'type':'message','children':[引用节点,内容]}

    @staticmethod
    def 包上引用(流:dict,引用标识:str|None)->dict:
        '给流式发布的每个状态套上回复引用'
        if 引用标识 is None:
            return 流

        def 更新(内容:dict)->object:
            '带引用的更新'
            return 流['update'](引用工具.加引用(内容,引用标识))

        def 关闭(终稿:dict|None=None)->object:
            '带引用的收尾'
            if 终稿 is None:
                return 流['close']()
            return 流['close'](引用工具.加引用(终稿,引用标识))

        包装={'update':更新,'close':关闭}
        for 键 in ('abort','state','handle','strategy','done'):
            if 键 in 流:
                包装[键]=流[键]
        return 包装


class 授予链工具:
    '一个会话与它托管祖先的记录'
    @staticmethod
    def 授予链(会话宿主:会话宿主,会话标识:str)->list:
        '最近的在前'
        链=[]
        记录=会话宿主.属于(会话标识)
        while 记录 is not None:
            链.append(记录)
            父=记录.get('parent')
            if 父 is None:
                break
            上级=会话宿主.获取(父)
            if 上级 is None or any(项['sessionId']==上级['sessionId'] for 项 in 链):
                break
            记录=上级
        return 链


class 线程工具:
    '获准线程上的消息判定与越界错误'
    @staticmethod
    def 在允许线程里(消息:dict,允许线程:set)->bool:
        '消息是否落在获准的某个线程里（按线程 id、根 id 或根消息 id）'
        线程=消息.get('thread')
        标识=键工具.拆分键(消息['key'])['id']
        if 线程 is not None:
            if 线程.get('id') in 允许线程:
                return True
            if 线程.get('root') is not None and 线程['root'] in 允许线程:
                return True
        return 标识 in 允许线程

    @staticmethod
    def 线程越界错误(聊天:str,会话:object,允许线程:set)->object:
        '一次越界线程发布'
        return 即时通讯准入错误(
            f'聊天 {聊天} 对会话 {会话} 只允许线程 {", ".join(sorted(允许线程))}；请指定其中一个线程')

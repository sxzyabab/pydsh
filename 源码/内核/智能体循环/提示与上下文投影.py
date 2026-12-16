'系统提示与运行时上下文两条表面投影：决定消息怎么到达表面，但不拥有提交'
from ...模型后端.llm import 创建消息,创建用户消息
from ..会话 import 是否替换表面事件

系统提示种类='system-prompt'
运行时上下文种类='runtime-context'
清空文案='<system-reminder>\n当前运行时上下文：无。更早的运行时上下文快照不再适用。\n</system-reminder>'

def 创建系统消息(文本,section列表=None):
    '创建并冻结一条已标识系统角色消息；空串表示无系统提示'
    return 创建消息({
        'role':'system',
        'content':[] if len(文本)==0 else [{'type':'text','text':文本}],#空串不放文本块
        'source':{'kind':系统提示种类,'sections':[] if section列表 is None else section列表},
    })

def 是否本源(消息):
    '消息是否由本投影插件拥有'
    来源=消息['source'] if 'source' in 消息 else None
    if 来源 is None:
        return False
    return 来源.get('kind')==运行时上下文种类

def 获取文本(消息):
    '取出单文本块消息的文本；否则缺省。空内容视为空串'
    内容=消息['content'] if 'content' in 消息 and 消息['content'] is not None else []
    if len(内容)==0:
        return ''
    if len(内容)!=1:
        return None
    内容块=内容[0]
    if 内容块['type']!='text':
        return None
    return 内容块['text']

def 事件最新优先(会话):
    '从最新往回的已提交事件'
    return list(reversed(list(会话.events)))

class 系统提示投影:
    '决定已渲染系统提示如何到达表面，但不拥有提交'
    def __init__(自身,会话):
        '持有目标会话'
        自身.会话=会话

    def _系统节点(自身):
        '按表面顺序仍存活的 system/message 节点'
        节点列表=[]
        事件列表=自身.会话.events
        for 序号 in 自身.会话.surface.nodes:
            事件=事件列表[序号]
            if 事件 is None or 事件['type']!='system/message':
                continue
            内容=事件['data']['message']['content']
            文本='' if len(内容)==0 else 获取文本(事件['data']['message'])#空内容按空串，不再取文本
            节点列表.append({'seq':序号,'text':文本})
        return 节点列表

    def _替换(自身,序号,文本):
        '替换单节点的未提交项'
        return {
            'message':创建系统消息(文本),
            'intent':{'surfaceOp':{'op':'replace','startSeq':序号,'endSeq':序号},'sourceEventSeqs':[序号]},
        }

    def 投影(自身,渲染文本,输入):
        '按准备好的路由与系列调和有效文本与保留节点'
        节点列表=自身._系统节点()
        if len(节点列表)==0:
            return [{'message':创建系统消息(渲染文本),'intent':{'surfaceOp':'append'}}]
        首节点=节点列表[0]
        最近非空=首节点
        for 节点 in reversed(节点列表):
            if 节点['text']!='':
                最近非空=节点
                break
        历史内=输入['inHistory'] if 'inHistory' in 输入 else False
        开新系列=输入['startsSeries'] if 'startsSeries' in 输入 else False
        if (not 历史内) or 开新系列 or len(渲染文本)==0:#不在历史内、新系列或空文本时，把头改成渲染结果并清空后面的节点
            更新=[]
            for 节点 in 节点列表[1:]:
                if 节点['text']!='':
                    更新.append(自身._替换(节点['seq'],''))
            if 首节点['text']!=渲染文本:
                更新.append(自身._替换(首节点['seq'],渲染文本))
            return 更新
        if 最近非空['text']==渲染文本:
            return []
        return [{'message':创建系统消息(渲染文本),'intent':{'surfaceOp':'append'}}]#历史内且文本变了才追加

class 运行时上下文投影:
    '跟踪上次保留的运行时上下文快照，但不拥有其提交'
    def __init__(自身,上下文,会话):
        '先一次性恢复投影状态，再跟随权威会话事件'
        自身.保留=None#尚未扫描；见过后 None 表示扫描过但没留下
        自身._已见本源=False
        表面=set(会话.surface.nodes)
        for 事件 in 事件最新优先(会话):
            if 事件['type']!='user/message' or not 是否本源(事件['data']):
                continue
            if not 自身._已见本源:
                自身._已见本源=True
            if 事件['seq'] in 表面:
                自身.保留={'seq':事件['seq'],'text':获取文本(事件['data'])}
                break#倒序下第一个仍在表面上的就是最近保留
        def 跟随(派发对象,主题,事件):
            '跟随本会话事件'
            if 主题 is not 会话:
                return
            if 事件['type']=='user/message' and 是否本源(事件['data']):
                自身.保留={'seq':事件['seq'],'text':获取文本(事件['data'])}
                自身._已见本源=True
            elif 自身.保留 is not None and 是否替换表面事件(事件):
                来源序号=事件['sourceEventSeqs'] if 'sourceEventSeqs' in 事件 else None
                if 来源序号 is not None and 自身.保留['seq'] in 来源序号:
                    自身.保留=None
        上下文.监听('session/event',跟随)

    def 投影(自身,当前,段落列表):
        '仅当保留值与当前渲染不同时才创建未提交快照'
        从未有过=not 自身._已见本源 and 自身.保留 is None
        if 从未有过 and len(当前)==0:
            return None
        快照=清空文案 if len(当前)==0 else 当前#空渲染写成清空标记，避免表面留下旧快照
        保留文本=自身.保留['text'] if isinstance(自身.保留,dict) else None
        if 保留文本==快照:
            return None
        if len(段落列表)==0:
            来源={'kind':运行时上下文种类,'form':'snapshot','sections':[]}
        else:
            来源={'kind':运行时上下文种类,'form':'snapshot','sections':段落列表}
        return 创建用户消息({
            'content':[{'type':'text','text':快照}],
            'source':来源,
        })

from dataclasses import dataclass as 数据类
from ...模型后端.llm import 创建用户消息,截上下文摘要

__all__=('安装模型选择','安装模型选择投影','选择持有','已安装选择')

def 选择相同(选择一,选择二):
    '两条模型选择是否相同。二者为 dict 或 None'
    if 选择一 is 选择二:
        return True
    if 选择一 is None or 选择二 is None:
        return False
    左力度=选择一['reasoningEffort'] if 'reasoningEffort' in 选择一 else None
    右力度=选择二['reasoningEffort'] if 'reasoningEffort' in 选择二 else None
    return 选择一['provider']==选择二['provider'] and 选择一['model']==选择二['model'] and 左力度==右力度


def 初值模型选择():
    '投影初值'
    return {'lastUsed':None,'pending':None}


def 应用模型选择投影(状态,事件):
    '按事件推进持久 modelSelection 状态。状态与事件为 dict'
    种类=事件['type']
    if 种类=='model/selection':
        数据=事件['data']
        待定=状态['pending'] if 'pending' in 状态 else None
        if 选择相同(待定,数据):
            return 状态
        return {'lastUsed':状态['lastUsed'] if 'lastUsed' in 状态 else None,'pending':数据}
    if 种类!='request/header':
        return 状态
    配置=事件['data']['header']['config']
    最近使用={'provider':配置['provider'],'model':配置['model']}
    if 'reasoningEffort' in 配置 and 配置['reasoningEffort'] is not None:
        最近使用['reasoningEffort']=str(配置['reasoningEffort'])
    待定=状态['pending'] if 'pending' in 状态 else None
    待定=None if 选择相同(待定,最近使用) else 待定
    上次使用=状态['lastUsed'] if 'lastUsed' in 状态 else None
    if 选择相同(上次使用,最近使用) and 待定 is (状态['pending'] if 'pending' in 状态 else None):
        return 状态
    return {'lastUsed':最近使用,'pending':待定}


def 视图模型选择(状态):
    '线上视图：next 回退 pending 否则 lastUsed。状态为 dict'
    待定=状态['pending'] if 'pending' in 状态 else None
    上次使用=状态['lastUsed'] if 'lastUsed' in 状态 else None
    return {'lastUsed':上次使用,'next':待定 if 待定 is not None else 上次使用}


def 安装模型选择投影(上下文):
    '在 sessionProjections 注册 modelSelection 列。重复登记按版本冲突拒绝'
    上下文.sessionProjections.登记({
        'key':'modelSelection',
        'init':初值模型选择,
        'apply':应用模型选择投影,
        'wire':{'view':视图模型选择},
        'stateVersion':2,
    })


class 已安装选择:
    '可变选择持有。组装与请求两个监听器都读同一个对象'
    __slots__=('当前','组装时')

    def __init__(自身,当前=None):
        '装当前选择，组装时留空等组装时填'
        自身.当前=当前
        自身.组装时=None

    def 取(自身):
        '读当前选择'
        return 自身.当前

    def 设(自身,值):
        '写当前选择'
        自身.当前=值

    def __repr__(自身):
        return f'已安装选择({自身.当前!r})'


def 选择持有(智能体):
    '取或安装这一智能体的模型选择箱。已安装过就直接交回'
    已有=getattr(智能体,'模型选择',None)
    if 已有 is not None:
        return 已有
    上下文=智能体.ctx
    状态=上下文.sessionProjections.状态(智能体.session,'modelSelection')
    if 状态 is None:
        raise RuntimeError('agent '+str(智能体.id)+': 需要的 modelSelection 投影没有登记')
    待定=状态['pending'] if 'pending' in 状态 else None
    持有=已安装选择(待定)
    安装模型选择(上下文,持有)
    智能体.模型选择=持有
    return 持有


def 同一路由(左,右):
    '提供方与模型都相同'
    return 左['provider']==右['provider'] and 左['model']==右['model']

def 路由标签(路由,对方):
    '同提供方只写模型，否则写 提供方/模型'
    if 路由['provider']==对方['provider']:
        return 路由['model']
    return 路由['provider']+'/'+路由['model']

def 模型切换须知(先前,所选):
    '把提供方/模型切换写成耐久用户角色通知'
    自=路由标签(先前,所选)
    至=路由标签(所选,先前)
    return 创建用户消息({
        'content':[{
            'type':'text',
            'text':'[模型已切换：此点之前的助手回合由 '+自+' 生成；会话改用 '+至+' 继续]',
        }],
        'source':{
            'kind':'model-selection',
            'form':'notice',
            'summary':截上下文摘要(自+' → '+至),
        },
    })

def 安装模型选择(智能体上下文,持有):
    '把一份可变选择接到 Agent 作用域的提示词组装与请求路由'
    def 组装监听(派发对象,_组装,_上下文,下一步):
        """组装时快照所选模型。
        选择是 dict 或 None"""
        所选=持有.当前
        组装结果=下一步()
        持有.组装时=所选
        if 所选 is None:
            return 组装结果
        结果=dict(组装结果)
        变量源=结果['variables'] if 'variables' in 结果 and 结果['variables'] is not None else {}
        变量=dict(变量源)
        变量['provider']=所选['provider']
        变量['model']=所选['model']
        结果['variables']=变量
        return 结果
    拆除组装=智能体上下文.监听('system-prompt/assemble',组装监听)

    def 请求监听(_载体,_载荷,下一步):
        '请求时套用已捕获选择'
        已解析=下一步()
        所选=持有.组装时
        if 所选 is None:
            return 已解析
        去掉=dict(已解析)
        去掉.pop('reasoningEffort',None)
        去掉['provider']=所选['provider']
        去掉['model']=所选['model']
        力度=所选['reasoningEffort'] if 'reasoningEffort' in 所选 else None
        if 力度 is not None:
            去掉['reasoningEffort']=力度
        return 去掉
    拆除请求=智能体上下文.监听('agent/request',请求监听)

    def 须知监听(派发对象,载荷,下一步):
        '提供方/模型变化时在下一步追加耐久通知'
        决定=下一步()
        if 决定['kind']=='reject':
            return 决定
        消息=决定['messages'] if 'messages' in 决定 else []
        步=载荷['step'] if 'step' in 载荷 else None
        入站=载荷['messages'] if 'messages' in 载荷 else []
        if len(消息)==0 and (步==1 or len(入站)>0):
            return 决定
        所选=持有.组装时
        智能体=载荷['agent']
        头=智能体.session.请求头()
        先前=None if 头 is None else (头['config'] if 'config' in 头 else None)
        if 所选 is None or 先前 is None or 同一路由(所选,先前):
            return 决定
        结果=dict(决定)
        结果['messages']=list(消息)+[模型切换须知(先前,所选)]
        return 结果
    拆除须知=智能体上下文.监听('agent/pre-step',须知监听,{'前置':True})

    def 拆除():
        '一并拆除三个监听器'
        拆除组装()
        拆除请求()
        拆除须知()
    return 拆除

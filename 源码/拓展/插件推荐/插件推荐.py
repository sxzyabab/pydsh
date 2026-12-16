'''明确需求下的官方插件推荐：enable_official_plugin 卡片只提议，只有人点击才启用。
插件名是校验后的名字，线上字段仍是 name。可推荐指随安装提供、可选、且没有缺失或错误的官方插件。
'''
from dataclasses import dataclass as 数据类
from dataclasses import field as 字段默认
from ...依赖.工具 import 设置内部数据
from ...依赖.cordis import 服务
from ...依赖.cordis import 纤程状态
from . import 类型,技能
from .类型 import 插件名
from .技能 import 判断可推荐,登记官方插件技能

__all__=['插件推荐','插件推荐入口插件','类型','技能']

动作名='enable_official_plugin'

def 作成落定回执(决定):
    '决定已经生效'
    return {'status':'settled','decision':决定}

def 拒绝操作(原因):
    '没有改配置档'
    return {'status':'refused','reason':原因}

@数据类
class 解析结果:
    '通过时数据是插件名。失败时只有问题，数据为空'
    通过:bool
    数据:object=None
    问题:list=字段默认(default_factory=list)

class 细节模式:
    'details 只有去掉空白后的非空 name'
    def 解析(自身,输入值):
        '通过则数据.name 已去掉空白。name 是 details 的线上字段，只在这里读'
        if not isinstance(输入值,dict) or not isinstance(输入值.get('name'),str) or len(输入值['name'].strip())==0:
            return 解析结果(False,问题=[{'path':['name'],'message':'name 必须是非空字符串'}])
        return 解析结果(True,插件名(输入值['name'].strip()))

细节模式实例=细节模式()

def 插件正在停止(所有者,正在排空):
    '纤程或祖先已拆除、正在卸载，或本插件已经开始排空'
    纤程=所有者
    while True:
        if 纤程.编号 is None or 纤程.状态==纤程状态.卸载中:
            return True
        父纤程=纤程.父上下文.纤程
        if 父纤程 is 纤程:
            return 正在排空
        纤程=父纤程

def 找到组合包(上下文,名字):
    '按名字找一条组合包。没有则 None'
    for 组合包条目 in 上下文.pluginManager.列出组合包():
        if 组合包条目.get('name')==名字:
            return 组合包条目
    return None

class 插件推荐(服务):
    '卡片文本的目录查询，以及 enable_official_plugin 背后的启用'
    依赖=['pluginManager','agents','skills','actionCards']

    def __init__(自身,上下文,配置值=None):
        '登记 pluginRecommendations。这个服务没有自己的配置'
        super().__init__(上下文,'pluginRecommendations')
        自身.所有者=上下文.纤程
        自身.正在关闭=False
        设置内部数据(自身,服务.初始化,自身.初始化)

    def 初始化(自身):
        '登记技能和卡片种类。卸载后不再接受新的启用'
        登记官方插件技能(自身.ctx)
        def 对齐(智能体,提案):
            '每次操作前确认被打断的启用是否已经落地'
            return 自身.确认(智能体,提案)
        def 执行(智能体,提案,_动词=None,_载荷=None):
            '点击启用'
            return 自身.启用(智能体,提案)
        自身.ctx.actionCards.登记({
            'action':动作名,
            'skill':'official-plugins',
            'details':细节模式实例,
            'invitation':'用用户的语言，最多以一句短邀请结束，请其点击下方的启用；'
                +'不要说该插件已经开启。',
            'verbs':{'enable':{'global':True}},
            'openPhases':['failed','unconfirmed'],
            'statusGuidance':'插件卡片：enabled 表示插件现在已开启，或当 application 为 restart-required 时在重启 DSH 之后开启；'
                +'already-enabled 表示它之前已经开启；failed，或重载把启用打断时的 unconfirmed，可以从卡片重试；'
                +'dismissed 表示用户拒绝了它，所以不要在这次对话里再次提供；启用不会授权该插件之外的任何东西。',
            'reconcile':对齐,
            'act':执行,
        })
        def 排空():
            '不再接受新的启用'
            def 拆除():
                '开始关闭'
                自身.正在关闭=True
            return 拆除
        自身.ctx.副作用(排空,'plugin-recommendations: drain enabling')

    def 描述(自身,智能体,调用标识):
        '读取已记录卡片当前的目录文本'
        if 自身.正在停止():
            return {'status':'refused','reason':'closing'}
        if 智能体 not in 自身.ctx.agents.诸根():
            return {'status':'refused','reason':'not-live-root'}
        提案=自身.ctx.actionCards.视图(智能体.session)['proposals'].get(调用标识)
        细节=细节模式实例.解析(提案['details']) if 提案 is not None and 提案.get('action')==动作名 else None
        if 细节 is None or not 细节.通过:
            return {'status':'refused','reason':'unknown'}
        组合包=找到组合包(自身.ctx,细节.数据.name)
        if 组合包 is None or not 判断可推荐(组合包):
            return {'status':'refused','reason':'unavailable'}
        组合包元数据=组合包.get('meta') if isinstance(组合包.get('meta'),dict) else {}
        标题=组合包元数据.get('title') if 组合包元数据.get('title') is not None else 组合包['name']
        说明=组合包元数据.get('description')
        if 说明 is None:
            说明=组合包.get('description') if 组合包.get('description') is not None else ''
        return {'status':'available','title':标题,'description':说明,'enabled':组合包.get('enabled')}

    def 正在停止(自身):
        '所有者正在停，或排空已经开始'
        return 插件正在停止(自身.所有者,自身.正在关闭)

    def 确认(自身,智能体,提案):
        '未确认的卡片如果插件后来开了，就记成 enabled'
        卡片=自身.ctx.actionCards
        决定=卡片.视图(智能体.session)['decisions'].get(提案['callId'])
        if 决定 is None or 决定.get('phase')!='unconfirmed':
            return None
        组合包=找到组合包(自身.ctx,提案['details'].name)
        if 组合包 is not None and 组合包.get('enabled') is True:
            卡片.记录(智能体,{'callId':提案['callId'],'action':动作名,'phase':'enabled'})
        return None

    def 启用(自身,智能体,提案):
        '启用卡片上的插件一次。已启用的卡片原样落定，失败或未确认可以重试'
        #已经落定且不是失败或未确认，就原样交回
        卡片=自身.ctx.actionCards
        def 记下(阶段,数据=None):
            '去掉空字段后写入决定'
            if 数据 is None:
                数据={}
            字段={字段名:字段值 for 字段名,字段值 in 数据.items() if 字段值 is not None}
            决定={'callId':提案['callId'],'action':动作名,'phase':阶段}
            if len(字段)>0:
                决定['data']=字段
            卡片.记录(智能体,决定)
            return 作成落定回执(决定)
        先前=卡片.视图(智能体.session)['decisions'].get(提案['callId'])
        if 先前 is not None and 先前.get('phase') not in ('failed','unconfirmed'):
            return 作成落定回执(先前)
        组合包=找到组合包(自身.ctx,提案['details'].name)
        if 组合包 is None or not 判断可推荐(组合包):
            return 拒绝操作('unavailable')
        if 自身.正在停止():
            return 拒绝操作('closing')
        if 智能体 not in 自身.ctx.agents.诸根():
            return 拒绝操作('not-live-root')
        #还没启用就交给插件管理器；停机中途记成未确认
        if 组合包.get('enabled'):
            阶段='enabled' if 先前 is not None and 先前.get('phase')=='unconfirmed' else 'already-enabled'
            return 记下(阶段)
        try:
            结果=自身.ctx.pluginManager.设置组合包启用(组合包['name'],True)
        except Exception as 错误:
            自身.ctx.日志.警告('启用 '+组合包['name']+' 被拒绝：'+str(错误))
            return 记下('failed',{'errorCode':'operation-error'})
        if 结果 is None or 自身.正在停止():
            记下('unconfirmed')
            return {'status':'unconfirmed','reason':'closing'}
        应用态=结果.get('application')
        错误码=None
        if isinstance(结果.get('error'),dict):
            错误码=结果['error'].get('code')
        return 记下('failed' if 应用态=='failed' else 'enabled',{
            'application':'restart-required' if 应用态=='restart-required' else None,
            'errorCode':错误码,
        })

class 插件推荐入口插件:
    '没有配置项。加载器仍会把配置作为第二个参数传入'
    依赖=['pluginManager','agents','skills','actionCards']

    def __init__(自身,上下文,配置值=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        自身.上下文.启动插件(插件推荐)

default=插件推荐入口插件

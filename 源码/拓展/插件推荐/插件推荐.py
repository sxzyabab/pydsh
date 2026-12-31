'''明确需求下的官方插件推荐：enable_official_plugin 卡片只提议，只有人点击才启用。
插件名是校验后的名字，线上字段仍是 name。可推荐指随安装提供、可选、且没有缺失或错误的官方插件。
'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...依赖.工具 import 设置内部数据
lazy from ...依赖.cordis import 服务
lazy from ...依赖.cordis import 纤程状态
lazy from ...交互.操作卡片 import 卡片种类
lazy from .类型 import 插件名
lazy from .技能 import 官方插件技能工具,技能文件路径,描述文本
lazy from ...基础设施.通用工具 import 紧凑json编码
lazy from ...技能.技能 import 技能,固定来源,技能根,捆绑排名,来源随包
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['插件推荐','插件推荐入口插件']

动作名='enable_official_plugin'

class 插件推荐工具:
    '插件推荐卡片的落定回执、拒绝与组合包查找'

    @staticmethod
    def 作成落定回执(决定:dict)->dict:
        '决定已经生效'
        return {'status':'settled','decision':决定}

    @staticmethod
    def 拒绝操作(原因:str)->dict:
        '没有改配置档'
        return {'status':'refused','reason':原因}

    @staticmethod
    def 找到组合包(上下文:上下文,名字:str)->dict|None:
        '按名字找一条组合包。没有则 None'
        for 组合包条目 in 上下文.pluginManager.列出组合包():
            if 'name' in 组合包条目 and 组合包条目['name']==名字:
                return 组合包条目
        return None

class 细节模式:
    'details 只有去掉空白后的非空 name。失败抛 ValueError'
    def 解析(自身,输入值:object)->插件名:
        '通过则交出已去掉空白的插件名。name 是 details 的线上字段，只在这里读'
        名字=插件名.从原始(输入值)
        if 名字 is None:
            raise ValueError('name: 必须是非空字符串')
        return 名字

细节模式实例=细节模式()

class 插件推荐(服务):
    '卡片文本的目录查询，以及 enable_official_plugin 背后的启用'
    依赖=['pluginManager','agents','skills','actionCards']

    def __init__(自身,上下文:上下文,配置值:object=None):
        '登记 pluginRecommendations。这个服务没有自己的配置'
        super().__init__(上下文,'pluginRecommendations')
        自身.所有者=上下文.纤程
        自身.正在关闭=False
        设置内部数据(自身,服务.初始化,自身.初始化)

    def 初始化(自身):
        '登记技能和卡片种类。卸载后不再接受新的启用'
        def 插件技能库()->固定来源:
            '随包 official-plugins 一条。正文按当前可推荐插件现拼'

            def 读一份(_名字:str)->技能:
                '政策文本来自文件，可推荐目录来自当前插件状态'
                with open(技能文件路径,encoding='utf-8') as 文件:
                    政策=文件.read()
                插件行=[]
                for 组合包 in 自身.ctx.pluginManager.列出组合包():
                    if not 官方插件技能工具.判断可推荐(组合包):
                        continue
                    元数据=组合包['meta'] if type(组合包.get('meta')) is dict else {}
                    插件行.append({
                        'name':组合包['name'],
                        'title':元数据.get('title') or 组合包['name'],
                        'description':元数据.get('description') or 组合包.get('description') or '',
                        'enabled':组合包.get('enabled'),
                    })
                return 技能(
                    名字='official-plugins',描述=描述文本,
                    正文=政策+'\n## Official plugins\n\n'+紧凑json编码(插件行),
                )

            return 固定来源({
                'official-plugins':(读一份,技能根(技能文件路径,来源随包,捆绑排名)),
            },'dsh-official-plugins')
        自身.ctx.skills.登记来源(lambda 使失效: 插件技能库())
        def 对齐(智能体:object,提案:object)->object:
            '每次操作前确认被打断的启用是否已经落地'
            return 自身.确认(智能体,提案)
        def 执行(智能体:object,提案:object,_动词:object=None,_载荷:object=None)->dict:
            '点击启用'
            return 自身.启用(智能体,提案)
        自身.ctx.actionCards.登记种类(卡片种类(
            动作名,
            'official-plugins',
            '用用户的语言，最多以一句短邀请结束，请其点击下方的启用；'
                +'不要说该插件已经开启。',
            {'enable':{'global':True}},
            细节模式实例,
            开放阶段=('failed','unconfirmed'),
            状态指引='插件卡片：enabled 表示插件现在已开启，或当 application 为 restart-required 时在重启 DSH 之后开启；'
                +'already-enabled 表示它之前已经开启；failed，或重载把启用打断时的 unconfirmed，可以从卡片重试；'
                +'dismissed 表示用户拒绝了它，所以不要在这次对话里再次提供；启用不会授权该插件之外的任何东西。',
            对齐回调=对齐,
            执行回调=执行,
        ))
        def 排空()->可调用:
            '不再接受新的启用'
            def 拆除():
                '开始关闭'
                自身.正在关闭=True
            return 拆除
        自身.ctx.副作用(排空,'plugin-recommendations: drain enabling')

    def 描述(自身,智能体:object,调用标识:object)->dict:
        '读取已记录卡片当前的目录文本'
        if 自身.正在停止():
            return {'status':'refused','reason':'closing'}
        if 智能体 not in 自身.ctx.agents.诸根():
            return {'status':'refused','reason':'not-live-root'}
        提案=自身.ctx.actionCards.视图(智能体.session).提案于(调用标识)
        if 提案 is None or 提案.动作!=动作名:
            return {'status':'refused','reason':'unknown'}
        try:
            细节=细节模式实例.解析(提案.细节)
        except ValueError:
            return {'status':'refused','reason':'unknown'}
        组合包=插件推荐工具.找到组合包(自身.ctx,细节.名称)
        if 组合包 is None or not 官方插件技能工具.判断可推荐(组合包):
            return {'status':'refused','reason':'unavailable'}
        组合包元数据=组合包['meta'] if 'meta' in 组合包 and type(组合包['meta']) is dict else {}
        标题=组合包元数据['title'] if 'title' in 组合包元数据 and 组合包元数据['title'] is not None else 组合包['name']
        说明=组合包元数据['description'] if 'description' in 组合包元数据 else None
        if 说明 is None:
            说明=组合包['description'] if 'description' in 组合包 and 组合包['description'] is not None else ''
        启用=组合包['enabled'] if 'enabled' in 组合包 else None
        return {'status':'available','title':标题,'description':说明,'enabled':启用}

    def 正在停止(自身)->bool:
        '所有者正在停，或排空已经开始'
        纤程=自身.所有者
        while True:
            if 纤程.编号 is None or 纤程.状态==纤程状态.卸载中:
                return True
            父纤程=纤程.父上下文.纤程
            if 父纤程 is 纤程:
                return 自身.正在关闭
            纤程=父纤程

    def 确认(自身,智能体:object,提案:object)->object:
        '未确认的卡片如果插件后来开了，就记成 enabled'
        卡片=自身.ctx.actionCards
        决定=卡片.视图(智能体.session)['decisions'].get(提案['callId'])
        if 决定 is None or 决定.get('phase')!='unconfirmed':
            return None
        组合包=插件推荐工具.找到组合包(自身.ctx,提案['details'].名称)
        if 组合包 is not None and 组合包.get('enabled') is True:
            卡片.记录(智能体,{'callId':提案['callId'],'action':动作名,'phase':'enabled'})
        return None

    def 启用(自身,智能体:object,提案:dict)->dict:
        '启用卡片上的插件一次。已启用的卡片原样落定，失败或未确认可以重试'
        #已经落定且不是失败或未确认，就原样交回
        卡片=自身.ctx.actionCards
        def 记下(阶段:str,数据:dict|None=None)->dict:
            '去掉空字段后写入决定'
            if 数据 is None:
                数据={}
            字段={字段名:字段值 for 字段名,字段值 in 数据.items() if 字段值 is not None}
            决定={'callId':提案['callId'],'action':动作名,'phase':阶段}
            if len(字段)>0:
                决定['data']=字段
            卡片.记录(智能体,决定)
            return 插件推荐工具.作成落定回执(决定)
        先前=卡片.视图(智能体.session)['decisions'].get(提案['callId'])
        if 先前 is not None and 先前.get('phase') not in ('failed','unconfirmed'):
            return 插件推荐工具.作成落定回执(先前)
        组合包=插件推荐工具.找到组合包(自身.ctx,提案['details'].名称)
        if 组合包 is None or not 官方插件技能工具.判断可推荐(组合包):
            return 插件推荐工具.拒绝操作('unavailable')
        if 自身.正在停止():
            return 插件推荐工具.拒绝操作('closing')
        if 智能体 not in 自身.ctx.agents.诸根():
            return 插件推荐工具.拒绝操作('not-live-root')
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

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        自身.上下文.启动插件(插件推荐)

default=插件推荐入口插件

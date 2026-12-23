'智能体侧当前配置档装载工具；与 Web 控件共用同一服务'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from ....基础设施.通用工具 import 紧凑json编码

from ....内核.工具 import 工具定义工具
from ....沙盒.沙盒 import 批准升级
from ....沙盒.沙盒策略 import 政策解析请求
if 仅类型检查:
    from ....依赖.cordis import 上下文
    from ....内核.工具 import 工具执行
__all__=['装载工具插件']

class 装载工具插件:
    '登记一条装载工具：发现与四种持久动作'
    依赖=['tools','pluginManager','sandboxPolicy']

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        def 渲染(_参数:object,展示文本:object)->list:
            '文本块渲染'
            return [{'type':'text','text':展示文本}]
        def 执行(参数:dict,执行上下文:工具执行)->str:
            '经危险完全放开审批后执行装载动作'
            #动作开始前，按当前会话沙盒模式请求危险完全放开
            智能体=执行上下文.智能体
            策略=上下文.sandboxPolicy.解析(政策解析请求(None if 智能体 is None else 智能体.session))
            生效=策略.模式
            批准升级({
                'requestedMode':'danger-full-access',
                'effectiveMode':生效,
                'subject':'plugin management operation',
                'justification':'plugin_manager '+紧凑json编码(参数)+'。配置档变更会跨会话保留；安装的宿主代码在工作区沙箱之外运行。',
            },{
                'approver':getattr(上下文,'approval',None),
                'agent':智能体,
                'callId':执行上下文.调用号,
                'toolName':'plugin_manager',
                'signal':None,
            })
            装载=上下文.pluginManager
            动作=参数['action']
            #列出时先卡页界，去掉 meta 后只交一页
            if 动作=='list_plugins' or 动作=='list_bundles':
                偏移=参数['offset'] if 'offset' in 参数 and 参数['offset'] is not None else 0
                限额=参数['limit'] if 'limit' in 参数 and 参数['limit'] is not None else 25
                if (isinstance(偏移,bool) or not isinstance(偏移,int) or 偏移<0 or
                        isinstance(限额,bool) or not isinstance(限额,int) or 限额<1 or 限额>100):
                    raise ValueError('offset 必须是非负整数，limit 必须是 1 到 100 的整数')
                结果行表=装载.列出插件() if 动作=='list_plugins' else 装载.列出组合包()
                页=结果行表[偏移:偏移+限额]
                条目=[]
                for 结果行 in 页:
                    公开=dict(结果行)
                    公开.pop('meta',None)
                    if isinstance(公开.get('rows'),list):
                        公开['rows']=[{字段名:字段值 for 字段名,字段值 in 声明.items() if 字段名!='meta'} for 声明 in 公开['rows']]
                    条目.append(公开)
                下一=偏移+len(条目) if 偏移+len(条目)<len(结果行表) else None
                return 紧凑json编码({'entries':条目,'total':len(结果行表),'nextOffset':下一})
            #启停、安装和移除在字段齐全后交给装载服务
            if 动作=='set_plugin' or 动作=='set_bundle':
                if 'target' not in 参数 or 参数['target'] is None or 'enabled' not in 参数 or 参数['enabled'] is None:
                    raise ValueError('必须提供 target 与 enabled')
                if 动作=='set_plugin':
                    结果=装载.设置插件启用(参数['target'],参数['enabled'])
                else:
                    结果=装载.设置组合包启用(参数['target'],参数['enabled'])
                return 紧凑json编码(结果)
            if 动作=='install_bundle':
                if 'target' not in 参数 or 参数['target'] is None:
                    raise ValueError('必须提供目标包规格')
                选项={}
                if 'enabled' in 参数 and 参数['enabled'] is not None:
                    选项['enabled']=参数['enabled']
                if 'approvedBuilds' in 参数 and 参数['approvedBuilds'] is not None:
                    选项['approvedBuilds']=参数['approvedBuilds']
                if 'registry' in 参数 and 参数['registry'] is not None:
                    选项['registry']=参数['registry']
                return 紧凑json编码(装载.安装组合包(参数['target'],选项))
            if 动作=='remove_bundle':
                if 'target' not in 参数 or 参数['target'] is None:
                    raise ValueError('必须提供目标组合包名')
                return 紧凑json编码(装载.移除组合包(参数['target']))
            raise ValueError('插件管理动作不认识：'+repr(动作))
        def 呈现调用(参数:dict)->dict:
            '调用卡片'
            种类='read' if 参数['action'].startswith('list_') else 'other'
            return {'card':'generic','title':'管理配置档插件','kind':种类,'rawInput':参数}
        上下文.tools.登记(工具定义工具.定义工具({
            'name':'plugin_manager',#工具名（线协议）
            'description':'列出当前配置档中的插件或组合包，启用或停用它们，安装组合包，或移除已安装的组合包。每个动作都需要 danger-full-access 权限，或对本调用的审批。审批不会改变会话的权限模式。变更影响此配置档中的每个会话。先列出以取得精确标识。安装包可以执行被允许的构建脚本。活动配置档会立即应用变更；启动配置档需要重启。对于 install_bundle，若用户指定了注册表 URL 则先询问它；否则询问已配置的注册表，并在某个注册表不可达时询问其已配置的回退。',#描述字面量
            'parameters':{
                'action':{'type':'string','required':True,'enum':['list_plugins','list_bundles','set_plugin','set_bundle','install_bundle','remove_bundle'],'description':'管理操作。'},
                'target':{'type':'string','description':'按动作而定：插件条目 id、组合包包名或安装规格。'},
                'enabled':{'type':'boolean','description':'设置操作必填；安装时默认为 true。'},
                'approvedBuilds':{'type':'array','items':{'type':'string'},'description':'用于 install_bundle：仅在用户于对话中明确批准运行其安装脚本之后，传入 pendingBuilds 里的名称。这会授予此配置档的持久权限。'},
                'registry':{'type':'string','description':'用于 install_bundle：用户指定时先询问的 npm 注册表 URL；否则询问已配置的注册表，并在某个注册表不可达时询问其已配置的回退。'},
                'offset':{'type':'number','description':'从零开始的列表偏移；默认为 0。'},
                'limit':{'type':'number','description':'列表页大小，从 1 到 100；默认为 25。'},
            },
            'output':{'schema':{'type':'string'},'render':渲染},
            'execute':执行,
            'presentCall':呈现调用,
        }))

default=装载工具插件

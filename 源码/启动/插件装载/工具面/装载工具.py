'面向模型的插件管理工具。装载动作先过危险完全放开审批，再交给装载服务'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查,Annotated
lazy from pydantic import BaseModel,ConfigDict
lazy from ....基础设施.通用工具 import 紧凑json编码
lazy from ....沙盒.沙盒 import 升级工具
lazy from ....沙盒.沙盒策略 import 政策解析请求
lazy from ....内核.工具 import 工具参数错误,线上键
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=['装载工具插件','装载工具配置']


class 装载工具配置(BaseModel):
    '装载工具的配置。本工具不收任何键'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)


class 装载工具插件:
    '登记 plugin_manager'
    依赖=['tools','pluginManager','sandboxPolicy']
    Config=装载工具配置

    def __init__(自身,上下文:上下文,配置值:装载工具配置):
        '记下上下文'
        自身.上下文=上下文

    def 初始化(自身):
        '登记 plugin_manager'
        上下文=自身.上下文

        def 渲染(_参数:object,展示文本:object)->list:
            '文本块渲染'
            return [{'type':'text','text':展示文本}]

        def 呈现调用(动作:str,目标:str|None,启用:bool|None,
                    注册表:str|None,偏移:float|None,条数:float|None)->dict:
            '调用卡片'
            种类='read' if 动作.startswith('list_') else 'other'
            原始={'action':动作}
            if 目标 is not None:
                原始['target']=目标
            return {'card':'generic','title':'管理配置档插件','kind':种类,'rawInput':原始}

        @上下文.tools.登记(
            名称='plugin_manager',
            描述='列出当前配置档中的插件或组合包，启用或停用它们，安装组合包，或移除已安装的组合包。'
                +'每个动作都需要 danger-full-access 权限，或对本调用的审批。审批不会改变会话的权限模式。'
                +'变更影响此配置档中的每个会话。先列出以取得精确标识。'
                +'活动配置档会立即应用变更；启动配置档需要重启。对于 install_bundle，若用户指定了索引源 URL '
                +'则先询问它；否则询问已配置的索引源，并在某个索引源不可达时询问其已配置的回退。',
            渲染=渲染,
            呈现调用=呈现调用,
        )
        def 管理插件(
            动作:Annotated[str,线上键('action'),'管理操作。'],
            目标:Annotated[str|None,线上键('target'),'按动作而定：插件条目 id、组合包包名或安装规格。']=None,
            启用:Annotated[bool|None,线上键('enabled'),'设置操作必填；安装时默认为 true。']=None,
            注册表:Annotated[str|None,线上键('registry'),'用于 install_bundle：用户指定时先询问的 PyPI 索引源 URL；否则询问已配置的索引源，并在某个索引源不可达时询问其已配置的回退。']=None,
            偏移:Annotated[float|None,线上键('offset'),'从零开始的列表偏移；默认为 0。']=None,
            条数:Annotated[float|None,线上键('limit'),'列表页大小，从 1 到 100；默认为 25。']=None,
            *,
            执行,
        )->str:
            '经危险完全放开审批后执行装载动作'
            #动作开始前，按当前会话沙盒模式请求危险完全放开
            智能体=执行.智能体
            策略=上下文.sandboxPolicy.解析(政策解析请求(None if 智能体 is None else 智能体.session))
            生效=策略.模式
            原始参数={'action':动作}
            for 名,值 in (('target',目标),('enabled',启用),
                          ('registry',注册表),('offset',偏移),('limit',条数)):
                if 值 is not None:
                    原始参数[名]=值
            升级工具.批准升级({
                'requestedMode':'danger-full-access',
                'effectiveMode':生效,
                'subject':'plugin management operation',
                'justification':'plugin_manager '+紧凑json编码(原始参数)+'。配置档变更会跨会话保留；安装的宿主代码在工作区沙箱之外运行。',
            },{
                'approver':getattr(上下文,'approval',None),
                'agent':智能体,
                'callId':执行.调用号,
                'toolName':'plugin_manager',
                'signal':None,
            })
            装载=上下文.pluginManager
            #列出时先卡页界，去掉 meta 后只交一页
            if 动作=='list_plugins' or 动作=='list_bundles':
                收偏移=偏移 if 偏移 is not None else 0
                收条数=条数 if 条数 is not None else 25
                if (isinstance(收偏移,bool) or not isinstance(收偏移,int) or 收偏移<0 or
                        isinstance(收条数,bool) or not isinstance(收条数,int) or 收条数<1 or 收条数>100):
                    raise ValueError('offset 必须是非负整数，limit 必须是 1 到 100 的整数')
                结果行表=装载.列出插件() if 动作=='list_plugins' else 装载.列出组合包()
                页=结果行表[收偏移:收偏移+收条数]
                条目=[]
                for 结果行 in 页:
                    公开=dict(结果行)
                    公开.pop('meta',None)
                    if isinstance(公开.get('rows'),list):
                        公开['rows']=[{字段名:字段值 for 字段名,字段值 in 声明.items() if 字段名!='meta'} for 声明 in 公开['rows']]
                    条目.append(公开)
                下一=收偏移+len(条目) if 收偏移+len(条目)<len(结果行表) else None
                return 紧凑json编码({'entries':条目,'total':len(结果行表),'nextOffset':下一})
            #启停、安装和移除在字段齐全后交给装载服务
            if 动作=='set_plugin' or 动作=='set_bundle':
                if 目标 is None or 启用 is None:
                    raise ValueError('必须提供 target 与 enabled')
                if 动作=='set_plugin':
                    结果=装载.设置插件启用(目标,启用)
                else:
                    结果=装载.设置组合包启用(目标,启用)
                return 紧凑json编码(结果)
            if 动作=='install_bundle':
                if 目标 is None:
                    raise ValueError('必须提供目标包规格')
                选项={}
                if 启用 is not None:
                    选项['enabled']=启用
                if 注册表 is not None:
                    选项['registry']=注册表
                return 紧凑json编码(装载.安装组合包(目标,选项))
            if 动作=='remove_bundle':
                if 目标 is None:
                    raise ValueError('必须提供目标组合包名')
                return 紧凑json编码(装载.移除组合包(目标))
            raise ValueError('插件管理动作不认识：'+repr(动作))

        return 管理插件


default=装载工具插件

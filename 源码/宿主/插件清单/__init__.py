'当前加载器插件条目的只读投影'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...依赖.cordis import 服务
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['插件清单网关','插件清单行','插件清单','预设行','预设组合']

#已拆除对外不报阶段名。下标就是纤程状态数值
纤程阶段表=('pending','loading','active','failed',None,'unloading')

@数据类(frozen=True)
class 插件清单行:
    '一条加载器条目的只读投影'
    条目编号:str
    模块名:str
    已启用:bool
    纤程阶段:str|None
    诊断:str|None=None
    元数据:object=None

    def 转字典(自身)->dict:
        '写成界面仍在读的线路字典'
        结果={
            'entryId':自身.条目编号,
            'moduleName':自身.模块名,
            'enabled':自身.已启用,
            'fiberPhase':自身.纤程阶段,
        }
        if 自身.诊断 is not None:
            结果['diagnostic']=自身.诊断
        if 自身.元数据 is not None:
            结果['meta']=自身.元数据
        return 结果

@数据类(frozen=True)
class 插件清单:
    '当前条目，以及可选的预设组合与管理可用标记'
    条目:tuple
    智能体预设:tuple|None=None
    管理可用:bool=False

    def 转字典(自身)->dict:
        '写成界面仍在读的线路字典'
        结果={'entries':[一行.转字典() for 一行 in 自身.条目]}
        if 自身.管理可用 is True:
            结果['managementAvailable']=True
        if 自身.智能体预设 is not None:
            结果['agentPresets']=[一项.转字典() for 一项 in 自身.智能体预设]
        return 结果


@数据类(frozen=True)
class 预设行:
    '一条预设组合里的插件行'
    行标识:str|None
    模块名:str
    启用:object
    纤程阶段:str|None=None
    元数据:object=None
    条件:object=None

    def 转字典(自身)->dict:
        '写成界面仍在读的线路字典'
        结果={'moduleName':自身.模块名,'enabled':自身.启用,'fiberPhase':自身.纤程阶段}
        if 自身.行标识 is not None:
            结果['rowId']=自身.行标识
            结果['entryId']=自身.行标识
        if 自身.元数据 is not None:
            结果['meta']=自身.元数据
        if 自身.条件 is not None:
            结果['disabled']=自身.条件
        return 结果


@数据类(frozen=True)
class 预设组合:
    '一份智能体预设及其插件行'
    标识:str
    是默认:bool
    行:tuple
    名称:str|None=None
    说明:str|None=None
    损坏:str|None=None

    def 转字典(自身)->dict:
        '写成界面仍在读的线路字典'
        结果={'id':自身.标识,'isDefault':自身.是默认,'rows':[一行.转字典() for 一行 in 自身.行]}
        if 自身.名称 is not None:
            结果['name']=自身.名称
        if 自身.说明 is not None:
            结果['description']=自身.说明
        if 自身.损坏 is not None:
            结果['broken']=自身.损坏
        return 结果

class 插件清单网关(服务):
    '本树直接读加载器当前非 group 条目状态'
    依赖=['加载器']

    def __init__(自身,上下文:上下文,配置值:object=None):
        '以 pluginInventory 登记。加载器传入的配置本服务不读'
        super().__init__(上下文,'pluginInventory')

    def 列出(自身)->插件清单:
        '每次调用直接读加载器。读取当前加载器条目，以及可选的预设组合。不另做缓存'
        上下文=自身.所属上下文
        条目列表=[]
        包表=上下文.获取服务('pluginPackages')
        加载器=上下文.加载器
        for 条目 in 加载器.列出插件配置():
            if 'group' in 条目.选项 and 条目.选项['group']:
                continue
            纤程=条目.纤程
            if 纤程 is None:
                阶段=None
            else:
                阶段=纤程阶段表[纤程.状态]
            诊断=None
            if 纤程 is not None and 阶段=='failed':
                try:
                    纤程.等待()
                except Exception as 错误:
                    诊断=str(错误)
            元数据=None
            基准=条目.父组.所属树.所属上下文.基准网址
            if 基准 is not None and 包表 is not None:
                展示元=包表.元属于(条目.选项['name'],基准)
                if 展示元 is not None:
                    元数据=展示元
            条目列表.append(插件清单行(
                条目.编号,条目.选项['name'],not 条目.已禁用,阶段,诊断,元数据,
            ))
        预设=上下文.获取服务('agentPresets')
        管理可用=上下文.获取服务('pluginManager') is not None
        if 预设 is None:
            return 插件清单(tuple(条目列表),None,管理可用)
        智能体预设=[]
        根基准=上下文.基准网址
        for 组合 in 预设.组合体库存清单():
            行列表=[]
            for 组合行 in 组合.行:
                阶段=None if 组合行.纤程状态 is None else 纤程阶段表[组合行.纤程状态]
                展示元=None
                if 根基准 is not None and 包表 is not None:
                    展示元=包表.元属于(组合行.模块名,根基准)
                行列表.append(预设行(组合行.编号,组合行.模块名,组合行.启用,阶段,展示元,组合行.条件))
            智能体预设.append(预设组合(
                组合.标识,组合.是默认,tuple(行列表),组合.名称,组合.说明,组合.损坏说明,
            ))
        return 插件清单(tuple(条目列表),tuple(智能体预设),管理可用)

default=插件清单网关

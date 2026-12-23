'按需做页面规划，并用当前插件做重复检查。页面候选是随包技能 personalized-pages，官方插件行是交给模型对照的已有插件'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
import os
from dataclasses import replace as 替换
from ...基础设施.通用工具 import 紧凑json编码
from ...技能.技能 import 捆绑技能排名,技能,技能调用策略,技能提供方,技能提供方观察
if 仅类型检查:
    from ...依赖.cordis import 上下文
__all__=['登记创建技能']

技能文件=os.path.join(os.path.dirname(__file__),'skills','personalized-pages.md')
页面候选=技能(
    技能名='personalized-pages',
    描述='当用户要求本应用里的页面、标签、面板、工具或界面（即使只用一次），想要以后保留、再看或更新的东西，会持续改你回答里的数据，或想要本应用自身数据（会话、任务、日志、工作区）的实时视图时，规划一个可选页面或小工具。在读取任何文件或源码之前加载；它说明如何提交提案。不用于用户要求的文件或代码、普通回答、已有功能的问题、引用的愿望或已拒绝的提议。',
    提供方名='dsh-personalized-pages',
    来源='bundled',
    排名=捆绑技能排名,
    调用=技能调用策略(模型可调用=True,用户可调用=False),
)

class 页面提供方(技能提供方):
    '随包的页面规划技能'
    def __init__(自身,上下文:上下文):
        '记下上下文，正文里要列当前官方插件'
        super().__init__(页面候选.提供方名)
        自身.上下文=上下文

    def 列出(自身,选项:object)->技能提供方观察:
        '目录里只有这一条'
        return 技能提供方观察([页面候选],True)

    def 获取(自身,候选:object,选项:object)->技能:
        '正文按随包候选拼。排名只属于候选。说明后面附上当前官方插件'
        with open(技能文件,'r',encoding='utf-8') as 文件:
            说明=文件.read()
        官方插件行=[]
        for 组合包 in 自身.上下文.pluginManager.列出组合包():
            if 'official' not in 组合包 or not 组合包['official']:
                continue
            组合包元数据=组合包['meta'] if 'meta' in 组合包 and type(组合包['meta']) is dict else {}
            标题=组合包元数据['title'] if 'title' in 组合包元数据 and 组合包元数据['title'] is not None else 组合包['name']
            描述=组合包元数据['description'] if 'description' in 组合包元数据 else None
            if 描述 is None:
                描述=组合包['description'] if 'description' in 组合包 and 组合包['description'] is not None else ''
            启用=组合包['enabled'] if 'enabled' in 组合包 else None
            官方插件行.append({'name':组合包['name'],'title':标题,'description':描述,'enabled':启用})
        return 替换(页面候选,排名=None,正文=说明+'\n## 对照此页面计划要检查的已有能力\n\n'+紧凑json编码(官方插件行))

def 登记创建技能(上下文:上下文):
    '登记本实验的技能，不增加系统提示段落'
    def 构造(控制:object)->页面提供方:
        '注册表传入提供方控制。正文要读的是插件上下文，不是这次控制'
        return 页面提供方(上下文)
    上下文.skills.登记提供方(构造)

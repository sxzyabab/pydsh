'回复智能体的字段：预设、服务商、模型、工作目录。全空表示这个机器人暂时没有智能体'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pywebbridge.元素 import div,p
lazy from .部件 import 部件工具
lazy from .样式_对话框 import 样式模块
if 仅类型检查:
    from .数据 import 派发草稿
    from .选择 import 候选名单

__all__=['智能体字段工具']


class 智能体字段工具:
    '回复智能体那一段的描述构造'

    @staticmethod
    def 渲染(草稿:派发草稿,选择:候选名单,改预设:可调用,改服务商:可调用,改模型:可调用,改工作目录:可调用,工作区列:tuple,显示问题:bool)->object:
        '''回复智能体那一段。预设与服务商有名单时出下拉，名单读不到时退回文字框；
        工作目录可以直接填，也可以从已知工作区里挑一个'''
        子=[部件工具.分段标题('回复消息的 Agent')]
        if 草稿.是空草稿():
            子.append(p({'class':'提示','data-dsh-css':样式模块},
                '可以稍后再设置。设置之前，机器人不会回复任何消息。'))
        预设列=选择.预设
        if 预设列 is None:
            子.append(部件工具.字段('机器人预设','Agent 预设',草稿.预设,
                改预设,占位='预设标识'))
        else:
            预设条目=tuple((项.标识,项.名称) for 项 in 预设列)
            子.append(部件工具.选择字段('机器人预设','Agent 预设',草稿.预设,预设条目,
                改预设))
        提供方列=选择.提供方
        if 提供方列 is None:
            子.append(部件工具.字段('机器人服务商','服务商',草稿.服务商,改服务商,占位='提供方标识'))
            子.append(部件工具.字段('机器人模型','模型',草稿.模型,改模型,占位='模型标识'))
        else:
            提供方条目=tuple((项.标识,项.名称) for 项 in 提供方列)
            子.append(部件工具.选择字段('机器人服务商','服务商',草稿.服务商,
                提供方条目,改服务商))
            模型列=选择.找模型列(草稿.服务商)
            if 模型列 is None:
                子.append(部件工具.字段('机器人模型','模型',草稿.模型,改模型,占位='模型标识'))
            else:
                模型条目=tuple((项.标识,项.名称) for 项 in 模型列)
                子.append(部件工具.选择字段('机器人模型','模型',草稿.模型,模型条目,改模型))
        子.append(部件工具.字段('机器人目录','工作目录',草稿.工作目录,改工作目录,占位='Host 上的绝对路径'))
        目录条目=tuple((工作区.路径,工作区.标题+' · '+工作区.路径) for 工作区 in 工作区列)
        if len(目录条目)>0:
            def 挑工作区(路径:str):
                '选了一个工作区就等于填了路径'
                改工作目录(路径)
            子.append(div({'class':'路径行','data-dsh-css':样式模块},
                部件工具.选择字段('机器人工作区','从工作区挑选','',目录条目,挑工作区,占位文案='选择工作区')))
        if 显示问题:
            问题=草稿.问题文()
            if 问题 is not None:
                子.append(p({'class':'问题','data-dsh-css':样式模块,'role':'alert'},问题))
        return div({'class':'段','data-dsh-css':样式模块},*子)

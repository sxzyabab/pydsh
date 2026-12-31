'''过程组的闭合标题。摘要来自组数据，形状由 读步骤摘要规格 收窄'''
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类

__all__=['完成标签','步骤摘要规格','步骤摘要读取']

完成标签=frozendict({
    'thinking':'已完成分析',
    'read':'已读取文件',
    'readImage':'已读取图片',
    'write':'已写入文件',
    'search':'已搜索代码',
    'edit':'修改了文件',
    'commands':'执行了命令',
    'code':'运行了代码',
    'webSearch':'已搜索网页',
    'webFetch':'已访问网页',
    'subagents':'已协调子智能体',
    'plan':'更新了计划',
    'questions':'向用户提出了问题',
    'tools':'已调用工具',
})


@数据类(frozen=True)
class 步骤摘要规格:
    'counts 非列表则空。未知 kind 跳过。标题最多三项，多了加「等」。'
    标签表:tuple=()
    总数:int=0


class 步骤摘要读取:
    '过程组闭合标题的归一'
    @staticmethod
    def 读步骤摘要规格(摘要:object)->步骤摘要规格:
        '份额只在这里读一次，标题只读字段'
        if type(摘要) is 步骤摘要规格:
            return 摘要
        if type(摘要) is not dict:
            return 步骤摘要规格()
        计数=摘要['counts'] if 'counts' in 摘要 else None
        if type(计数) is not list:
            return 步骤摘要规格()
        标签表=[]
        for 项 in 计数:
            if type(项) is not dict:
                continue
            种=项['kind'] if 'kind' in 项 else None
            if type(种) is not str or 种 not in 完成标签:
                continue
            标签表.append(完成标签[种])
        return 步骤摘要规格(标签表=tuple(标签表),总数=len(计数))

    @staticmethod
    def 过程标题(摘要:object)->str:
        '闭合组用前三类活动拼标题，不含计数'
        规格=步骤摘要读取.读步骤摘要规格(摘要)
        标签表=list(规格.标签表[:3])
        if len(标签表)==0:
            return '已完成分析'
        首=标签表[0]
        if len(标签表)==1:
            return 首
        次=标签表[1]
        if len(标签表)==2:
            前缀='已'
            共用=首.startswith(前缀) and 次.startswith(前缀)
            第二=次[len(前缀):] if 共用 else 次
            return f'{首}并{第二}'
        标题='，'.join(标签表)
        if 规格.总数>3:
            return f'{标题}等'
        return 标题

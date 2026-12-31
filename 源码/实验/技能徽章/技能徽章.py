'随包 dsh-badge 技能：一条候选，按名字取时再读正文'
from __future__ import annotations
lazy import os
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...技能.技能 import 技能,固定来源,技能根,捆绑排名,来源随包
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['技能徽章插件','提供方名']

提供方名='dsh-badge'
资源目录=os.path.abspath(os.path.join(os.path.dirname(__file__),'资源'))#技能提示要拿绝对目录解析相对资源
技能正文路径=os.path.join(资源目录,'dsh-badge.md')
技能描述='Add the official “powered by dsh” badge to documents, pull requests, merge requests, and other content produced with DeepSeek Harness. Use whenever creating a pull request or merge request. Also use when the user asks for a dsh badge, powered-by-dsh attribution, or a reusable dsh badge asset or snippet.'#模型在技能目录里读到的说明，须保持这份原文


class 技能徽章插件:
    '没有配置项。加载器仍会把配置作为第二个参数传入'
    依赖=['skills']

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        def 读一份(_名字:str)->技能:
            '正文从资源目录里读'
            with open(技能正文路径,encoding='utf-8') as 文件:
                return 技能(名字='dsh-badge',描述=技能描述,正文=文件.read())

        自身.上下文.skills.登记来源(lambda 使失效: 固定来源({
            'dsh-badge':(读一份,技能根(资源目录,来源随包,捆绑排名)),
        },提供方名))


default=技能徽章插件

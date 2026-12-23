'随包 dsh-badge 技能：列出一条候选，获取时再读正文。徽章候选是这条随包技能'
from __future__ import annotations
import os
from dataclasses import replace as 替换
from typing import TYPE_CHECKING as 仅类型检查
from ...技能.技能 import (
    捆绑技能排名,
    技能,
    技能调用策略,
    目录基址,
    技能提供方,
    技能提供方观察,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['技能徽章插件','提供方名']

提供方名='dsh-badge'
资源目录=os.path.abspath(os.path.join(os.path.dirname(__file__),'资源'))#技能提示要拿绝对目录解析相对资源
技能正文路径=os.path.join(资源目录,'dsh-badge.md')
技能描述='Add the official “powered by dsh” badge to documents, pull requests, merge requests, and other content produced with DeepSeek Harness. Use whenever creating a pull request or merge request. Also use when the user asks for a dsh badge, powered-by-dsh attribution, or a reusable dsh badge asset or snippet.'#模型在技能目录里读到的说明，须保持这份原文
徽章候选=技能(
    技能名='dsh-badge',
    描述=技能描述,
    调用=技能调用策略(模型可调用=True,用户可调用=True),
    提供方名=提供方名,
    来源='bundled',
    资源基址=目录基址(资源目录),
    排名=捆绑技能排名,
    定位器=技能正文路径,
)

class 徽章提供方(技能提供方):
    '随包只有 dsh-badge 这一条'
    def __init__(自身,控制:object):
        '注册表会传入提供方控制。这条技能没有拆除订阅'
        super().__init__(提供方名)

    def 列出(自身,选项:object)->技能提供方观察:
        '目录里固定这一条'
        return 技能提供方观察([徽章候选],True)

    def 获取(自身,候选:object,选项:object)->技能:
        '传入候选不参与拼装。排名和定位器只属于候选，定义里清掉'
        with open(技能正文路径,'r',encoding='utf-8') as 文件:
            正文=文件.read()
        return 替换(徽章候选,正文=正文,排名=None,定位器=None)

class 技能徽章插件:
    '没有配置项。加载器仍会把配置作为第二个参数传入'
    依赖=['skills']

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        上下文.skills.登记提供方(徽章提供方)

default=技能徽章插件

'打包的飞书入口技能'
from __future__ import annotations
lazy import os
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...技能.技能 import 技能,技能文件,固定来源,技能根,捆绑排名,来源随包
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['飞书技能库','入口路径']

入口路径=os.path.join(os.path.dirname(__file__),'技能','feishu','SKILL.md')
资源说明='内嵌的 lark-cli 指南；用已加载技能给出的 skills 读取命令打开它们。'


def 飞书技能库(入口:str|None=None)->固定来源:
    '打包入口技能。名字取自 SKILL.md 的前栏，因此构造时要读一次文件'
    路径=入口路径 if 入口 is None else 入口
    文件=技能文件(路径)

    def 读名字()->str:
        '前栏里的 name。读不了就退回包名，让这份技能不至于整个消失'
        try:
            return 文件.读().名字
        except (OSError,ValueError):
            return 'feishu'

    return 固定来源({
        读名字():(lambda _名字: 文件.读(),技能根(路径,来源随包,捆绑排名)),
    },'feishu')

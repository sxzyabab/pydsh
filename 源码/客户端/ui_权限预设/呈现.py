'权限预设的标识与产品标签'
from __future__ import annotations
lazy import re

__all__=[
    '完全权限预设','自动审查预设','短横线名','呈现工具',
]

完全权限预设='danger-full-access'#需要风险确认的内置档
自动审查预设='auto'#实验性的当前会话档，只有准入登记在线时才出现在目录里

短横线名=re.compile(r'^[a-z0-9]+(-[a-z0-9]+)*$')#常规预设名的形态，形如 read-only


class 呈现工具:
    '权限档在界面上的产品标签'

    @staticmethod
    def 展示档位标签(标识:str,名称:str)->str:
        '自动审查用中文产品标签，内置档用产品标签，宿主改过名字的按词首大写展开'
        if 标识==自动审查预设:
            return '自动审查'
        if 标识=='read-only' and 名称 in ('read-only','Read Only'):
            return '仅可查看'
        if 标识=='workspace-write' and 名称 in ('workspace-write','Workspace Write'):
            return '工作区内修改'
        if 标识==完全权限预设 and 名称 in (完全权限预设,'Full access'):
            return '完全权限'
        if 短横线名.match(名称) is None:
            return 名称
        return ' '.join(词[0].upper()+词[1:] for 词 in 名称.split('-'))

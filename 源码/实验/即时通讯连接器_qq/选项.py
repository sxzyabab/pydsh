'一个 QQ 连接器机器人的平台选项。适配器配置的其余项保留默认值'
from __future__ import annotations
from ...依赖.schemastery import 字典字段,布尔字段,数据校验错误
from .异常 import 即时通讯连接器qq错误

__all__=['机器人选项模式','解析选项']

机器人选项模式=字典字段(字典结构={
    'sandbox':布尔字段(),
    'markdown':布尔字段(),
    'keyboard':布尔字段(),
    'stream':布尔字段(),
})

默认选项={'sandbox':False,'markdown':False,'keyboard':False,'stream':False}


def 解析选项(选项:object)->dict:
    '补上默认值并校验；四项都是布尔'
    if 选项 is None:
        选项={}
    if not isinstance(选项,dict):
        raise 即时通讯连接器qq错误('QQ 机器人选项必须是对象')
    完整={}
    for 键,缺省 in 默认选项.items():
        候选=选项[键] if 键 in 选项 else None
        完整[键]=缺省 if 候选 is None else 候选
    try:
        机器人选项模式.校验数据(完整)
    except 数据校验错误 as 错误:
        raise 即时通讯连接器qq错误(f'QQ 机器人选项不合法：{错误}') from None
    return 完整

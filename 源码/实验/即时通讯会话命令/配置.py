'会话命令插件的运营方配置'
from __future__ import annotations
from ...依赖.schemastery import 字典字段,字符串字段,布尔字段,整数字段,列表字段,枚举字段,数据校验错误
from .异常 import 即时通讯会话命令错误

__all__=['默认配置','配置模式','校验配置']

一天毫秒=86400000

默认配置={
    'allow':'all',
    'admins':[],
    'passthrough':['compact'],
    'resettable':['dispatcher'],
    'locale':'zh',
    'retentionMs':7*一天毫秒,
}

配置模式=字典字段(字典结构={
    'allow':枚举字段('all','admins'),
    'admins':列表字段(字符串字段()),
    'passthrough':列表字段(字符串字段()),
    'resettable':列表字段(字符串字段()),
    'locale':枚举字段('zh','en'),
    'retentionMs':整数字段(最小=1),
})


def 校验配置(配置值:object)->dict:
    '补默认值并校验'
    if 配置值 is None:
        配置值={}
    if not isinstance(配置值,dict):
        raise 即时通讯会话命令错误('会话命令配置必须是对象')
    完整={}
    for 键,缺省 in 默认配置.items():
        候选=配置值[键] if 键 in 配置值 else None
        完整[键]=缺省 if 候选 is None else 候选
    完整['admins']=list(完整['admins'])
    完整['passthrough']=list(完整['passthrough'])
    完整['resettable']=list(完整['resettable'])
    try:
        配置模式.校验数据(完整)
    except 数据校验错误 as 错误:
        raise 即时通讯会话命令错误(f'会话命令配置不合法：{错误}') from None
    return 完整

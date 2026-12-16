'连接器的记录与协议：机器人记录、平台登记、准入规则与运行状态。跨包一律 dict，键名保持上游原文'
from ...依赖.schemastery import 字典字段,字符串字段,布尔字段,列表字段,数字字段,任意字段
from .异常 import 即时通讯连接器配置错误

__all__=[
    '准入模式','机器人记录模式','域名称','域版本',
    '规范化准入','平台登记','机器人','运行状态','准入规则','状态种类表',
]

域名称='im_connector'
域版本=1
状态种类表=('stopped','unavailable','conflict','starting','running','failed')

################################ 记录模式 ################################

准入模式=字典字段(字典结构={
    'chats':列表字段(字符串字段()),
    'users':列表字段(字符串字段()),
    'writable':布尔字段(),
    'dispatch':任意字段(可空=True),
})

机器人记录模式=字典字段(字典结构={
    'id':字符串字段(),
    'platform':字符串字段(),
    'label':字符串字段(),
    'appId':字符串字段(),
    'satoriId':字符串字段(),
    'options':字典字段(键值结构=(字符串字段(),任意字段())),
    'owner':字符串字段(可空=True),
    'enabled':布尔字段(),
    'access':准入模式,
    'createdAt':数字字段(),
    'updatedAt':数字字段(),
})

################################ 规范化 ################################

def 规范化准入(准入):
    '校验一份机器人准入；dispatch 缺省写 None，列表与布尔必须给对'
    if not isinstance(准入,dict):
        raise 即时通讯连接器配置错误('机器人准入必须是对象')
    for 字段名 in ('chats','users'):
        候选=准入[字段名] if 字段名 in 准入 else None
        if not isinstance(候选,list) or any(not isinstance(项,str) for 项 in 候选):
            raise 即时通讯连接器配置错误(f'机器人准入的 {字段名} 必须是字符串列表')
    可写=准入['writable'] if 'writable' in 准入 else None
    if not isinstance(可写,bool):
        raise 即时通讯连接器配置错误('机器人准入的 writable 必须是布尔值')
    return {
        'chats':list(准入['chats']),
        'users':list(准入['users']),
        'writable':可写,
        'dispatch':准入['dispatch'] if 'dispatch' in 准入 else None,
    }

def 运行状态(种类,状态值=None,头像=None,错误=None):
    '给界面读的运行状态。只有该种类带的键才出现'
    if 种类 not in 状态种类表:
        raise 即时通讯连接器配置错误(f'未知的机器人运行状态 {种类!r}')
    状态={'kind':种类}
    if 种类=='running':
        if 状态值 is not None:
            状态['status']=状态值
        if 头像 is not None:
            状态['avatar']=头像
    if 种类=='failed':
        状态['error']='' if 错误 is None else 错误
    return 状态

################################ 平台登记 ################################

def 平台登记(标识,选项模式,适配器,撒托里标识,适配器配置,开通=None,检查=None,用户头像=None):
    '平台插件交给连接器的登记。选项模式必须提供 校验数据，交回补过默认值的选项'
    if not isinstance(标识,str) or len(标识.strip())==0:
        raise 即时通讯连接器配置错误('平台登记的 id 不能为空')
    if not hasattr(选项模式,'校验数据') or not callable(撒托里标识) or not callable(适配器配置):
        raise 即时通讯连接器配置错误(f'平台 {标识} 的登记缺少 options、satoriId 或 adapterConfig')
    登记={
        'id':标识,
        'options':选项模式,
        'adapter':适配器,
        'satoriId':撒托里标识,
        'adapterConfig':适配器配置,
    }
    if 开通 is not None:
        登记['provision']=开通
    if 检查 is not None:
        登记['check']=检查
    if 用户头像 is not None:
        登记['userAvatar']=用户头像
    return 登记

################################ 读取 ################################

def 机器人(机器人记录):
    '公开的机器人值；密钥从不在这份值里'
    return {
        'id':机器人记录['id'],
        'platform':机器人记录['platform'],
        'label':机器人记录['label'],
        'appId':机器人记录['appId'],
        'satoriId':机器人记录['satoriId'],
        'options':dict(机器人记录['options']),
        'owner':机器人记录['owner'],
        'enabled':机器人记录['enabled'],
        'access':机器人记录['access'],
        'createdAt':机器人记录['createdAt'],
        'updatedAt':机器人记录['updatedAt'],
    }

def 准入规则(机器人标识,撒托里标识,准入):
    '一个机器人准入规则的载荷，交给 im.sources.provide'
    规则={
        'id':'im-connector:'+机器人标识,
        'bot':撒托里标识,
        'chats':list(准入['chats']),
        'users':list(准入['users']),
        'writable':准入['writable'],
    }
    if 准入['dispatch'] is not None:
        规则['dispatch']=准入['dispatch']
    return 规则

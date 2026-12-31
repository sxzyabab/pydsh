'''登录请求上的设备描述：由请求头推出设备种类与展示字段。

认证提供方在发凭据之前调用这里，拿到的就是目录要登记的初始身份。
'''
from __future__ import annotations
lazy from .浏览器请求 import 浏览器请求工具
lazy from .浏览器详情 import 详情合并工具
lazy from .识别 import 识别工具,浏览器配置来源
lazy from .类型 import 设备浏览器,设备身份

__all__=[
    '读浏览器设备详情','浏览器配置标识',
]

系统版本不显示的平台=('windows',)#Windows 报的是接口契约版本，不是用户看到的系统版本


def 读浏览器设备详情(头表:dict,签署平台:str|None=None)->设备身份:
    '把请求头折成目录字段。签署平台存在时以它为准，冲突时丢掉型号与版本'
    信息=浏览器请求工具.读浏览器请求信息(头表)
    上报平台=信息.平台
    if isinstance(上报平台,str):
        上报平台=上报平台.lower().replace(' ','')
    平台=签署平台 if 签署平台 is not None else 上报平台
    同平台=平台 is not None and 平台==上报平台
    型号=信息.型号 if 同平台 else None
    平台版本=None
    if 同平台 and 平台 not in 系统版本不显示的平台:
        if 信息.平台版本 is not None:
            平台版本=信息.平台版本
        elif 信息.系统版本 is not None:
            平台版本=信息.系统版本
        else:
            平台版本=信息.系统构建
    种类='unknown'
    if 上报平台 in ('android','ios') or 信息.形态 in ('mobile','tablet'):
        种类='phone'
    elif 信息.浏览器名=='Electron':
        种类='desktop'
    elif 信息.有浏览器用户代理 is True or 信息.浏览器名 is not None:
        种类='browser'
    浏览器=None
    if 信息.浏览器名 is not None:
        浏览器=设备浏览器(详情合并工具.目录浏览器名(信息.浏览器名),信息.浏览器版本)
    return 设备身份('',种类,False,型号,平台,平台版本,浏览器)


def 浏览器配置标识(键:object)->str|None:
    '由浏览器私有配置键推出目录标识。键不合格式时没有标识'
    if not 识别工具.是浏览器配置键(键):
        return None
    return 识别工具.识别设备标识(浏览器配置来源,键)

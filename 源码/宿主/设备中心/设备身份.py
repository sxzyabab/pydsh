'''登录请求上的设备描述：由请求头推出设备种类与展示字段。

认证提供方在发凭据之前调用这里，拿到的就是目录要登记的初始身份。
'''
from .浏览器请求 import 读浏览器请求信息
from .浏览器详情 import 目录浏览器名
from .识别 import 是浏览器配置键, 识别设备标识, 浏览器配置来源

__all__=[
    '读浏览器设备详情','浏览器配置标识',
]

系统版本不显示的平台=('windows',)#Windows 报的是接口契约版本，不是用户看到的系统版本


def 读浏览器设备详情(头表,签署平台=None):
    '把请求头折成目录字段。签署平台存在时以它为准，冲突时丢掉型号与版本'
    信息=读浏览器请求信息(头表)
    上报平台=信息.get('platform')
    if isinstance(上报平台,str):
        上报平台=上报平台.lower().replace(' ','')
    平台=签署平台 if 签署平台 is not None else 上报平台
    同平台=平台 is not None and 平台==上报平台
    型号=信息.get('model') if 同平台 else None
    平台版本=None
    if 同平台 and 平台 not in 系统版本不显示的平台:
        平台版本=信息.get('platformVersion') or 信息.get('osVersion') or 信息.get('osBuild')
    种类='unknown'
    if 上报平台 in ('android','ios') or 信息.get('formFactor') in ('mobile','tablet'):
        种类='phone'
    elif 信息.get('browserName')=='Electron':
        种类='desktop'
    elif 信息.get('hasBrowserUserAgent') is True or 'browserName' in 信息:
        种类='browser'
    名称=信息.get('browserName')
    版本=信息.get('browserVersion')
    浏览器=None
    if 名称 is not None:
        浏览器={'name':目录浏览器名(名称)}
        if 版本 is not None:
            浏览器['version']=版本
    详情={'kind':种类}
    if 平台 is not None:
        详情['platform']=平台
    if 平台版本 is not None:
        详情['platformVersion']=平台版本
    if 型号 is not None:
        详情['model']=型号
    if 浏览器 is not None:
        详情['browser']=浏览器
    return 详情


def 浏览器配置标识(键):
    '由浏览器私有配置键推出目录标识。键不合格式时没有标识'
    if not 是浏览器配置键(键):
        return None
    return 识别设备标识(浏览器配置来源,键)

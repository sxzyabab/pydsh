'''页面上报的展示字段，以及它们进入目录时的优先级。

目录原样显示页面报的平台名；只有型号与系统版本确实属于所显示的平台时才保留。
平台名比较用浏览器登录里的紧凑小写拼法，空格不计。
'''
from __future__ import annotations
from .浏览器请求 import 读浏览器型号
from .类型 import 设备浏览器,设备身份,浏览器详情

__all__=['同一平台','目录浏览器名','读上报','合并详情','加详情到身份']

浏览器显示名={'Edge':'Microsoft Edge','Samsung Internet':'Samsung Internet for Android'}#登录与页面对同一浏览器的两种叫法

平台名上限=128#线路字段的长度上限
型号上限=128
版本上限=32


def 是干净文本(文本:object,上限:int)->bool:
    '长度不超过上限，且不含控制字符或格式字符。空格与普通标点都允许'
    if not isinstance(文本,str) or 文本=='' or len(文本)>上限:
        return False
    for 字符 in 文本:
        #控制与格式字符能伪造显示顺序，例如零宽连接符与双向控制符
        if not 字符.isprintable():
            return False
    return True


def 是版本号(文本:object)->bool:
    '纯数字与点组成的版本号'
    if not isinstance(文本,str) or 文本=='' or len(文本)>版本上限:
        return False
    for 段 in 文本.split('.'):
        if 段=='' or not 段.isdigit():
            return False
    return True


def 同一平台(左:str|None,右:str|None)->bool:
    '两个平台名是否指同一个平台，都缺席也算相同'
    if 左 is None and 右 is None:
        return True
    if 左 is None or 右 is None:
        return False
    return 左.lower().replace(' ','')==右.lower().replace(' ','')


def 目录浏览器名(名称:str)->str:
    '把 UA 与 Client Hints 两种叫法归到目录显示名'
    if 名称 in 浏览器显示名:
        return 浏览器显示名[名称]
    return 名称


def 读浏览器(上报:object)->设备浏览器|None:
    '校验上报里的浏览器对象。不合格时返回 None'
    if type(上报) is not dict:
        return None
    if 'name' not in 上报:
        return None
    名称=上报['name']
    if not 是干净文本(名称,型号上限):
        return None
    版本=None
    if 'version' in 上报 and 上报['version'] is not None:
        版本=上报['version']
        if not 是版本号(版本):
            return None
    return 设备浏览器(目录浏览器名(名称),版本)


def 读上报(上报:object)->浏览器详情|None:
    '校验并快照一次页面上报。任何一处不合格都整份丢弃，返回 None'
    if type(上报) is not dict:
        return None
    平台=None
    if 'platform' in 上报 and 上报['platform'] is not None:
        平台=上报['platform']
        if not 是干净文本(平台,平台名上限) or 平台.strip()=='':
            return None
    平台版本=None
    if 'platformVersion' in 上报 and 上报['platformVersion'] is not None:
        平台版本=上报['platformVersion']
        if not 是版本号(平台版本):
            return None
    型号=None
    if 'model' in 上报 and 上报['model'] is not None:
        型号=上报['model']
        if not 是干净文本(型号,型号上限):
            return None
    浏览器原始=None
    if 'browser' in 上报:
        浏览器原始=上报['browser']
    浏览器=None
    if 浏览器原始 is not None:
        浏览器=读浏览器(浏览器原始)
        if 浏览器 is None:
            return None
    平板=False
    if 'desktopModeIPad' in 上报 and 上报['desktopModeIPad'] is True:
        平板=True
    #桌面模式平板只在平台确为 iOS 时成立
    if 平板 and not 同一平台(平台,'iOS'):
        return None
    #没有平台就没有平台版本与型号的归属
    if 平台 is None and (型号 is not None or 平台版本 is not None):
        return None
    公布型号=读浏览器型号(型号)
    return 浏览器详情(平台,平台版本,公布型号,浏览器,平板)


def 选浏览器(主:设备浏览器|None,备:设备浏览器|None)->设备浏览器|None:
    '同一浏览器的两个版本取更精确的那个'
    if 主 is None:
        return 备
    if 备 is not None and 主.名称==备.名称:
        版本=主.版本
        备版本='' if 备.版本 is None else 备.版本
        if 版本 is None or 备版本.startswith(版本+'.'):
            return 备
    return 主


def 合并详情(当前:浏览器详情,先前:浏览器详情|None)->浏览器详情:
    '后来的上报省略字段时保留先前的，但平台的专属字段不跨平台沿用'
    if 先前 is None:
        return 当前
    平台=当前.平台 if 当前.平台 is not None else 先前.平台
    同平台=同一平台(平台,先前.平台)
    型号=当前.型号 if 当前.型号 is not None else (先前.型号 if 同平台 else None)
    平台版本=当前.平台版本 if 当前.平台版本 is not None else (
        先前.平台版本 if 同平台 else None)
    浏览器=选浏览器(当前.浏览器,先前.浏览器)
    平板=当前.桌面模式平板 if 当前.桌面模式平板 is True else (
        先前.桌面模式平板 if 同平台 else False)
    return 浏览器详情(平台,平台版本,型号,浏览器,平板 is True)


def 加详情到身份(身份:设备身份,详情:浏览器详情)->设备身份:
    '把页面详情叠到登记身份上。平台换了，登录里的型号与系统版本就不再适用'
    平台=详情.平台 if 详情.平台 is not None else 身份.平台
    同平台=同一平台(平台,身份.平台)
    型号=(身份.型号 if 同平台 else None) or 详情.型号
    平台版本=(身份.平台版本 if 同平台 else None) or 详情.平台版本
    浏览器=选浏览器(身份.浏览器,详情.浏览器)
    种类=身份.种类
    #桌面模式的平板浏览器按手机类设备显示
    if 详情.桌面模式平板 is True and 种类 in ('browser','unknown','phone'):
        种类='phone'
    return 设备身份(身份.标识,种类,身份.安全,型号,平台,平台版本,浏览器)

'''页面上报的展示字段，以及它们进入目录时的优先级。

目录原样显示页面报的平台名；只有型号与系统版本确实属于所显示的平台时才保留。
平台名比较用浏览器登录里的紧凑小写拼法，空格不计。
'''
from __future__ import annotations
lazy from .类型 import 设备浏览器,浏览器详情

__all__=['详情合并工具']

浏览器显示名={'Edge':'Microsoft Edge','Samsung Internet':'Samsung Internet for Android'}#登录与页面对同一浏览器的两种叫法

平台名上限=128#线路字段的长度上限
型号上限=128
版本上限=32


class 详情合并工具:
    '页面详情字段的校验、平台比较与合并'
    @staticmethod
    def 是干净文本(文本:object,上限:int)->bool:
        '长度不超过上限，且不含控制字符或格式字符。空格与普通标点都允许'
        if not isinstance(文本,str) or 文本=='' or len(文本)>上限:
            return False
        for 字符 in 文本:
            #控制与格式字符能伪造显示顺序，例如零宽连接符与双向控制符
            if not 字符.isprintable():
                return False
        return True

    @staticmethod
    def 是版本号(文本:object)->bool:
        '纯数字与点组成的版本号'
        if not isinstance(文本,str) or 文本=='' or len(文本)>版本上限:
            return False
        for 段 in 文本.split('.'):
            if 段=='' or not 段.isdigit():
                return False
        return True

    @staticmethod
    def 同一平台(左:str|None,右:str|None)->bool:
        '两个平台名是否指同一个平台，都缺席也算相同'
        if 左 is None and 右 is None:
            return True
        if 左 is None or 右 is None:
            return False
        return 左.lower().replace(' ','')==右.lower().replace(' ','')

    @staticmethod
    def 目录浏览器名(名称:str)->str:
        '把 UA 与 Client Hints 两种叫法归到目录显示名'
        if 名称 in 浏览器显示名:
            return 浏览器显示名[名称]
        return 名称

    @staticmethod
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

    @staticmethod
    def 合并详情(当前:浏览器详情,先前:浏览器详情|None)->浏览器详情:
        '后来的上报省略字段时保留先前的，但平台的专属字段不跨平台沿用'
        if 先前 is None:
            return 当前
        平台=当前.平台 if 当前.平台 is not None else 先前.平台
        同平台=详情合并工具.同一平台(平台,先前.平台)
        型号=当前.型号 if 当前.型号 is not None else (先前.型号 if 同平台 else None)
        平台版本=当前.平台版本 if 当前.平台版本 is not None else (
            先前.平台版本 if 同平台 else None)
        浏览器=详情合并工具.选浏览器(当前.浏览器,先前.浏览器)
        平板=当前.桌面模式平板 if 当前.桌面模式平板 is True else (
            先前.桌面模式平板 if 同平台 else False)
        return 浏览器详情(平台,平台版本,型号,浏览器,平板 is True)

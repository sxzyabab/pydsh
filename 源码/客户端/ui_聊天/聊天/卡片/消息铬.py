'''消息上的时间与速度文字。纯函数，不碰页面'''
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from datetime import datetime as 日期时间
lazy import time as 时间模块

__all__=[
    '消息时钟','实况时钟间隔毫秒',
]


@数据类(frozen=True)
class 时长段:
    '用时文字里的一段。数字段要单独套样式，单位段跟在后面'
    文本:str
    数字:bool


实况时钟间隔毫秒=1000


class 消息时钟:
    '消息上的时间与速度文字'
    @staticmethod
    def 补两位(数:int)->str:
        '左侧补零到两位'
        return str(数).zfill(2)

    @staticmethod
    def 格式化运行时长(毫秒:int|float)->list:
        '数字和单位交替。满 60 秒才写分钟，满 60 分钟才写小时'
        总秒=max(0,毫秒//1000)
        时=总秒//3600
        分=(总秒//60)%60
        秒=总秒%60
        段=[]
        if 时>0:
            段.append(时长段(文本=str(时),数字=True))
            段.append(时长段(文本='小时',数字=False))
        if 总秒>=60:
            段.append(时长段(文本=str(分),数字=True))
            段.append(时长段(文本='分',数字=False))
        段.append(时长段(文本=str(秒),数字=True))
        段.append(时长段(文本='秒',数字=False))
        return 段

    @staticmethod
    def 格式化延迟秒(毫秒:int|float)->str:
        '十秒以下一位小数，以上整秒'
        秒=max(0,毫秒)/1000
        if 秒<10:
            return str(round(秒*10)/10)
        return str(round(秒))

    @staticmethod
    def 格式化每秒令牌(吞吐:int|float)->str:
        '十及以上取整，以下一位小数'
        值=max(0,吞吐)
        if 值>=10:
            return str(round(值))
        return str(round(值*10)/10)

    @staticmethod
    def 格式化消息时钟(时间:int|float,现在:int|float|None=None)->str:
        '当日 HH:mm；本年 m月d日；跨年 y年m月d日'
        if 现在 is None:
            现在=int(时间模块.time()*1000)
        消息=日期时间.fromtimestamp(时间/1000)
        参照=日期时间.fromtimestamp(现在/1000)
        时钟=f'{消息时钟.补两位(消息.hour)}:{消息时钟.补两位(消息.minute)}'
        if (
            消息.year==参照.year
            and 消息.month==参照.month
            and 消息.day==参照.day
        ):
            return 时钟
        if 消息.year==参照.year:
            日期=f'{消息.month}月{消息.day}日'
        else:
            日期=f'{消息.year}年{消息.month}月{消息.day}日'
        return f'{日期} {时钟}'

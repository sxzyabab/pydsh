'全局对象存储的插件入口：内容寻址与键值两种功能各一个插件，介质格式由配置给出'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查,Literal
from pydantic import BaseModel,ConfigDict,Field
from .内容寻址数据库 import 文件式内容寻址对象库
from .键值数据库 import sqlite键值数据库
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['内容寻址存储配置','键值存储配置','内容寻址存储插件','键值存储插件']


class 内容寻址存储配置(BaseModel):
    '内容寻址面的配置。格式只收文件式：调用方要把对象算成宿主绝对路径，只有它给得出'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    格式:Literal['文件']=Field('文件',alias='format',description='介质格式')
    根:str=Field(min_length=1,alias='root',description='对象库根目录，对象按摘要前两位分桶')

class 内容寻址存储插件:
    '按配置打开内容寻址对象库，并以 内容寻址存储 之名交出'
    Config=内容寻址存储配置

    def __init__(自身,上下文:上下文,配置值:内容寻址存储配置):
        '记下上下文与已校验配置。库到初始化时才建'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '建库并登记服务。文件式库不持有连接，拆除只需撤掉服务'
        库=文件式内容寻址对象库(自身.配置值.根)
        自身.上下文.提供服务('内容寻址存储',库)


class 键值存储配置(BaseModel):
    '键值面的配置。格式只收 sqlite，一个库文件一张表'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    格式:Literal['sqlite']=Field('sqlite',alias='format',description='介质格式')
    路径:str=Field(min_length=1,alias='path',description='库文件路径，:memory: 是内存库')

class 键值存储插件:
    '按配置打开键值库，并以 键值存储 之名交出'
    Config=键值存储配置

    def __init__(自身,上下文:上下文,配置值:键值存储配置):
        '记下上下文与已校验配置。库到初始化时才建'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '建库并登记服务。sqlite键值数据库 没有关闭入口，连接只能随进程结束，这里没有可登记的拆除'
        库=sqlite键值数据库(自身.配置值.路径)
        自身.上下文.提供服务('键值存储',库)

default=内容寻址存储插件

'消息存储的耐久状态：平台事件去重记录、已存消息与聊天计数器'
from __future__ import annotations
lazy from typing import Any,Literal
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ...存储.存储域 import 域声明,域表
lazy from .异常 import 即时通讯持久化错误

__all__=['事件记录模式','消息记录模式','聊天记录模式','消息域声明','域名称','记录判定工具']

域名称='im_messages'
域版本=1

################################ 记录形态 ################################

class 事件记录模式(BaseModel):
    '一条平台事件的去重记录'
    model_config=ConfigDict(extra='allow',populate_by_name=True,frozen=True)
    摘要:str=Field(alias='digest',description='事件摘要')
    消息:str|None=Field(None,alias='message',description='消息标识')
    接收时刻:float=Field(alias='receivedAt',description='接收时刻的纪元毫秒')


class 消息记录模式(BaseModel):
    '一条已存消息'
    model_config=ConfigDict(extra='allow',populate_by_name=True,frozen=True)
    消息:Any=Field(alias='message',description='消息正文与身份')
    派发:Literal['pending','done','none']=Field(alias='dispatch',description='派发状态')
    结局:Any=Field(None,alias='outcome',description='派发结局')
    存储时刻:float=Field(alias='storedAt',description='存储时刻的纪元毫秒')


class 聊天引用模式(BaseModel):
    '一个聊天在平台侧的引用'
    model_config=ConfigDict(extra='allow',populate_by_name=True,frozen=True)
    标识:str=Field(alias='id',description='聊天标识')
    种类:Literal['direct','group','topic']=Field(alias='type',description='聊天种类')
    名称:str|None=Field(None,alias='name',description='聊天名')


class 聊天记录模式(BaseModel):
    '一条聊天计数器记录'
    model_config=ConfigDict(extra='allow',populate_by_name=True,frozen=True)
    键:str=Field(alias='key',description='聊天键')
    机器人:str=Field(alias='bot',description='机器人标识')
    引用:聊天引用模式=Field(alias='ref',description='平台侧引用')
    来源:str=Field(alias='source',description='来源标识')
    序号:int=Field(alias='seq',ge=0,description='消息序号')
    更新时刻:float=Field(alias='updatedAt',description='更新时刻的纪元毫秒')


消息域声明=域声明(
    名称=域名称,
    版本=域版本,
    表声明项=(
        ('events',域表(事件记录模式)),
        ('messages',域表(消息记录模式)),
        ('chats',域表(聊天记录模式)),
    ),
)

################################ 判定 ################################

class 记录判定工具:
    '从介质读回的值是不是普通对象'
    @staticmethod
    def 是否普通记录(值:object)->bool:
        '从介质读回的值是不是普通对象（这三张表的记录都是）'
        return isinstance(值,dict)

def 断言已存消息(消息:object,位置:str)->dict:
    '一条已存消息读回来的形态必须仍是写进去的那个，否则说明介质里那份不是本包写的'
    合格=False
    if 记录判定工具.是否普通记录(消息):
        if isinstance(消息.get('key'),str) and isinstance(消息.get('text'),str):
            序号=消息.get('seq')
            if not isinstance(序号,bool) and isinstance(序号,int):
                聊天=消息.get('chat')
                if 记录判定工具.是否普通记录(聊天) and isinstance(聊天.get('key'),str):
                    if 记录判定工具.是否普通记录(消息.get('sender')):
                        合格='content' in 消息
    if not 合格:
        raise 即时通讯持久化错误(f'{位置} 的已存消息不符合预期形态')
    return 消息

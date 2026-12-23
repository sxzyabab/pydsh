'消息存储的耐久状态：平台事件去重记录、已存消息与聊天计数器'
from __future__ import annotations
from ...依赖.schemastery import 字典字段,字符串字段,数字字段,任意字段,整数字段
from ...存储.存储域 import 域声明,域表
from .异常 import 即时通讯持久化错误

__all__=['事件记录模式','消息记录模式','聊天记录模式','消息域声明','域名称','是否普通记录','是否已存消息','读取聊天值']

域名称='im_messages'
域版本=1

################################ 记录形态 ################################

事件记录模式=字典字段(字典结构={
    'digest':字符串字段(),
    'message':字符串字段(可空=True),
    'receivedAt':数字字段(),
})

消息记录模式=字典字段(字典结构={
    'message':任意字段(),
    'dispatch':字符串字段(格式='^(pending|done|none)\\Z'),
    'outcome':任意字段(可空=True),
    'storedAt':数字字段(),
})

聊天引用模式=字典字段(字典结构={
    'id':字符串字段(),
    'type':字符串字段(格式='^(direct|group|topic)\\Z'),
    'name':字符串字段(可空=True),
})

聊天记录模式=字典字段(字典结构={
    'key':字符串字段(),
    'bot':字符串字段(),
    'ref':聊天引用模式,
    'source':字符串字段(),
    'seq':整数字段(最小=0),
    'updatedAt':数字字段(),
})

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

def 是否普通记录(值:object)->bool:
    '从介质读回的值是不是普通对象（这三张表的记录都是）'
    return isinstance(值,dict)

def 是否已存消息(值:object)->bool:
    '读回的值是否带着已存消息的身份与内容：键、序号、正文、聊天键、发送者与元素树'
    if not 是否普通记录(值):
        return False
    if not isinstance(值.get('key'),str) or not isinstance(值.get('text'),str):
        return False
    序号=值.get('seq')
    if isinstance(序号,bool) or not isinstance(序号,int):
        return False
    聊天=值.get('chat')
    if not 是否普通记录(聊天) or not isinstance(聊天.get('key'),str):
        return False
    if not 是否普通记录(值.get('sender')):
        return False
    return 'content' in 值

def 读取聊天值(记录:dict)->dict:
    '把已存聊天记录整形成聊天值。来源标识就是那个字符串本身'
    return {
        'key':记录['key'],
        'bot':记录['bot'],
        'ref':dict(记录['ref']),
        'source':记录['source'],
    }

def 断言已存消息(消息:object,位置:str)->dict:
    '一条已存消息读回来的形态必须仍是写进去的那个，否则说明介质里那份不是本包写的'
    if not 是否已存消息(消息):
        raise 即时通讯持久化错误(f'{位置} 的已存消息不符合预期形态')
    return 消息

'把库里存的头与事件还原成逻辑会话。校验留在这里，收养由上层做'
from __future__ import annotations
lazy import json
lazy from ...内核.会话 import 会话格式版本,会话头字段
lazy from ...内核.会话 import 会话事件信封字段
lazy from ...工具.值 import json值工具
lazy from ..会话持久化 import (
    持久化错误,
    会话持久化损坏错误,
    会话格式不支持错误,
)

__all__=['sqlite编解码工具','物化创建头','解码事件','建头文本']

必需头字段=('version','id','createdAt','isSeeded')#缺一个就是坏头。全允许集合见 会话头字段


class sqlite编解码工具:
    '围绕 SQLite 会话头还原与整数判定的操作'

    @staticmethod
    def 是否整数(值:object)->bool:
        '非布尔的整数'
        return (not isinstance(值,bool)) and isinstance(值,int)

    @staticmethod
    def 解码头(值:object,标识:object)->dict:
        '把库里解析出的头还原成会话头。字段不认识或类型不对就报损坏'
        if not isinstance(值,dict):
            raise 会话持久化损坏错误(f'会话 {标识!r} 的 SQLite 头不是对象')

        #未知字段与缺字段都算坏头
        for 键 in 值:
            if 键 not in 会话头字段:
                raise 会话持久化损坏错误(f'会话 {标识!r} 的 SQLite 头含未知字段 {键!r}')
        for 键 in 必需头字段:
            if 键 not in 值:
                raise 会话持久化损坏错误(f'会话 {标识!r} 的 SQLite 头缺字段 {键!r}')

        #必填字段的类型必须能进当代头
        if not sqlite编解码工具.是否整数(值['version']):
            raise 会话持久化损坏错误(f'会话 {标识!r} 的 SQLite 头版本不是整数')
        if 值['version']!=会话格式版本:
            raise 会话格式不支持错误(f'会话 {标识!r} 的存盘格式是 v{值["version"]}，本构建只支持 v{会话格式版本}')
        if not isinstance(值['id'],str):
            raise 会话持久化损坏错误(f'会话 {标识!r} 的 SQLite 头 id 不是字符串')
        if not sqlite编解码工具.是否整数(值['createdAt']) or 值['createdAt']<0:
            raise 会话持久化损坏错误(f'会话 {标识!r} 的 SQLite 头 createdAt 不是非负整数')
        if not isinstance(值['isSeeded'],bool):
            raise 会话持久化损坏错误(f'会话 {标识!r} 的 SQLite 头 isSeeded 不是布尔')
        结果={
            'version':值['version'],
            'id':值['id'],
            'createdAt':值['createdAt'],
            'isSeeded':值['isSeeded'],
        }
        for 可选 in ('cwd','parentSession','agentPreset'):
            if 可选 in 值:
                结果[可选]=值[可选]

        #origin 只接受 subagent，委托深度必须是非负整数
        if 'origin' in 值:
            if 值['origin']!='subagent':
                raise 会话持久化损坏错误(f'会话 {标识!r} 的 SQLite 头 origin 只能是 subagent')
            结果['origin']='subagent'
        if 'delegationDepth' in 值:
            if not sqlite编解码工具.是否整数(值['delegationDepth']) or 值['delegationDepth']<0:
                raise 会话持久化损坏错误(f'会话 {标识!r} 的 SQLite 头 delegationDepth 不是非负整数')
            结果['delegationDepth']=值['delegationDepth']
        return 结果


def 物化创建头(会话头:dict,继承事件数:int|None=None)->dict:
    '创建或导入前把头规整好。已播种会话必须给继承条数，未播种必须为 0'
    已播种='isSeeded' in 会话头 and 会话头['isSeeded']
    if 已播种 and 继承事件数 is None:
        raise 持久化错误('已播种的会话头必须给出继承事件数')
    if (not 已播种) and 继承事件数 not in (None,0):
        raise 持久化错误('未播种的会话头继承事件数必须为 0')
    try:
        快照=json值工具.快照json值(会话头)#深快照，之后写进库的就是这份
    except ValueError:
        raise 持久化错误('会话头无法无损 JSON 序列化') from None
    标识=快照['id'] if 'id' in 快照 else None
    return sqlite编解码工具.解码头(快照,标识)#与读回来的头走同一套字段校验


def 建头文本(会话头:dict)->str:
    '把会话头编成库里存的 JSON 文本'
    return json.dumps(会话头,ensure_ascii=False,separators=(',',':'),sort_keys=True)


def 解码事件(值:object,标识:str,序号:int)->dict:
    '把库里解析出的事件还原成逻辑事件。词汇门由上层过'
    if not isinstance(值,dict):
        raise 会话持久化损坏错误(f'会话 {标识!r} 的第 {序号} 条事件不是对象')
    for 键 in 值:
        if 键 not in 会话事件信封字段:
            raise 会话持久化损坏错误(f'会话 {标识!r} 的第 {序号} 条事件含未知字段 {键!r}')
    for 键 in ('type','seq','time','data'):
        if 键 not in 值:
            raise 会话持久化损坏错误(f'会话 {标识!r} 的第 {序号} 条事件缺字段 {键!r}')
    if not isinstance(值['type'],str):
        raise 会话持久化损坏错误(f'会话 {标识!r} 的第 {序号} 条事件 type 不是字符串')
    if not sqlite编解码工具.是否整数(值['seq']) or 值['seq']<0:
        raise 会话持久化损坏错误(f'会话 {标识!r} 的第 {序号} 条事件 seq 不是非负整数')
    if not sqlite编解码工具.是否整数(值['time']):
        raise 会话持久化损坏错误(f'会话 {标识!r} 的第 {序号} 条事件 time 不是整数')
    if 'ignorable' in 值 and 值['ignorable'] is not True:
        raise 会话持久化损坏错误(f'会话 {标识!r} 的第 {序号} 条事件 ignorable 只能是 true')
    return 值

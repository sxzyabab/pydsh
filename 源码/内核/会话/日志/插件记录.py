'插件记录：非内核事件类型（plugin: 前缀）的写入与读取。读者不认识时按 ignorable 保留并跳过'
import re
from ..异常 import 会话错误

__all__=['插件记录类型规则','是否插件记录类型','断言插件记录事件','追加插件记录','解析插件记录']

插件记录类型规则=re.compile(r'^plugin:[a-z0-9][a-z0-9._-]*(?:/[a-z0-9][a-z0-9._-]*)*\Z')


def 是否插件记录类型(类型):
    '类型名是否符合 plugin: 加小写斜杠分段'
    return isinstance(类型,str) and 插件记录类型规则.search(类型) is not None


def 断言插件记录事件(事件值):
    '插件记录类型必须落在文法内'
    类型=事件值.get('type') if isinstance(事件值,dict) else None
    if not 是否插件记录类型(类型):
        raise 会话错误(f'插件记录类型 {类型!r} 必须是 "plugin:" 后接小写斜杠分段')


def 追加插件记录(会话对象,类型,数据):
    '追加一条 ignorable 插件记录，返回其序号'
    return 会话对象.追加记录(类型,数据)


def 解析插件记录(事件):
    '把已提交事件读成插件记录；不是则 None'
    if not isinstance(事件,dict):
        return None
    类型=事件.get('type') or ''
    if 事件.get('ignorable') is not True or not 是否插件记录类型(类型):
        return None
    return {'type':类型,'seq':事件['seq'],'time':事件['time'],'data':事件['data']}

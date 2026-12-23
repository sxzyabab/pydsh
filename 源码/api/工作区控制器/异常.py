'工作区控制器的远程失败、创建失败、归档失败，以及多处共用的抛出'
from __future__ import annotations
from ...宿主.目录选择器 import 目录选择器错误,目录不可读,目录已存在,目录创建失败

__all__=[
    '远程错误','读取失败码','读取失败消息','读取错误消息','工作区未找到','浏览失败','可取消失败','命令错误',
    '工作区创建错误','工作区归档错误',
]


class 远程错误(Exception):
    '本包失败。附加信息做成属性'
    def __init__(自身,错误码:str,消息:str,详情:dict|None=None,原因:BaseException|None=None):
        '原因链只留本进程'
        super().__init__(消息)
        自身.code=错误码
        自身.message=消息
        自身.details={} if 详情 is None else 详情#缺省空对象
        if 原因 is not None:
            自身.__cause__=原因


def 读取失败码(失败:object)->str:
    '读远程失败的 code。失败是 dict 或带 code 的对象'
    if isinstance(失败,dict):
        return 失败['code']
    return 失败.code


def 读取失败消息(失败:object)->str:
    '读远程失败的 message。失败是 dict 或带 message 的对象'
    if isinstance(失败,dict):
        return 失败['message']
    return 失败.message


def 读取错误消息(错误:object)->str:
    '把抛出值收成字符串。异常优先用首个字符串参数'
    if isinstance(错误,BaseException):
        if len(错误.args)>0 and isinstance(错误.args[0],str):
            return 错误.args[0]
        return str(错误)
    return str(错误)


def 工作区未找到(工作区标识:object)->远程错误:
    '稳定的 workspace/not-found。工作区标识是登记 id'
    return 远程错误(
        'workspace/not-found',
        f'找不到工作区 "{工作区标识}"',
        {'workspaceId':工作区标识},
    )


def 浏览失败(错误:object)->远程错误:
    '把浏览原语的拒绝投影成 directory-picker/*。其余保持基础设施失败'
    if isinstance(错误,目录不可读):
        线路码='directory-picker/unreadable'
    elif isinstance(错误,目录已存在):
        线路码='directory-picker/exists'
    elif isinstance(错误,目录创建失败):
        线路码='directory-picker/create-failed'
    elif isinstance(错误,目录选择器错误):
        线路码='gateway/internal'
    else:
        return 远程错误('gateway/internal',读取错误消息(错误),{},原因=错误)
    return 远程错误(线路码,读取错误消息(错误),{'path':错误.path},原因=错误)


def 可取消失败(错误:object,信号:object,取消文案:str,失败前缀:str|None=None)->远程错误:
    '没有关闭码的动词用失败前缀，否则走浏览码'
    if 失败前缀 is None:
        return 浏览失败(错误)
    return 远程错误('gateway/internal',失败前缀+': '+读取错误消息(错误),{},原因=错误)


def 命令错误(操作:str,失败:object)->RuntimeError:
    '客户端命令失败。操作是英文动词短语，失败是远程失败'
    return RuntimeError(f'工作区{操作}失败: {读取失败码(失败)}: {读取失败消息(失败)}')


class 工作区创建错误(Exception):
    '创建或默认工作区准备失败。rpcError.code 区分宿主业务错误'

    def __init__(自身,远程失败:object):
        '记下宿主业务或折叠后的载体失败'
        super().__init__(f'工作区创建失败: {读取失败码(远程失败)}: {读取失败消息(远程失败)}')
        自身.name='WorkspaceCreateError'#调用方认的错误名
        自身.rpcError=远程失败


class 工作区归档错误(Exception):
    '归档被宿主拒绝。code 区分仍在运行与找不到会话'

    def __init__(自身,远程失败:object):
        '记下宿主业务或折叠后的载体失败'
        super().__init__(f'工作区会话归档失败：{读取失败码(远程失败)}：{读取失败消息(远程失败)}')
        自身.name='WorkspaceArchiveError'#调用方认的错误名
        自身.rpcError=远程失败

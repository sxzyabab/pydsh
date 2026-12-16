'差异的读取。参数里的意图差异与结果里的已应用差异都从块读'
from dataclasses import dataclass as 数据类
from .工具块 import 解析工具调用,已记录绝对路径

__all__=['差异块','差异卡','聊天差异最大行数','解析差异卡']

聊天差异最大行数=9
写入工具名='write'
编辑工具名='edit'
替换编辑器工具名='str_replace_editor'
空差异='empty'


@数据类(frozen=True)
class 差异块:
    '一处整段替换。旧文缺席表示新建文件'
    路径:str
    旧文:str|None
    新文:str


@数据类(frozen=True)
class 差异卡:
    '一段差异的只读材料。差异列已收窄，绘制端直接读'
    差异列:tuple

    def 计算份额(自身):
        '交给 差异块 的份额。键名是内容块的组件协议原文'
        return {'diffs':[{'path':块.路径,'oldText':块.旧文,'newText':块.新文}
            for 块 in 自身.差异列]}


def _收窄差异(差异列表):
    '非数组、空或畸形则 None'
    if type(差异列表) is not list or len(差异列表)==0:
        return None
    结果=[]
    for 块 in 差异列表:
        if type(块) is not dict:
            return None
        路径=块.get('path')
        旧文=块.get('oldText')
        新文=块.get('newText')
        if type(路径) is not str:
            return None
        if 旧文 is not None and type(旧文) is not str:
            return None
        if type(新文) is not str:
            return None
        结果.append(差异块(路径=路径,旧文=旧文,新文=新文))
    return tuple(结果)


def _替换编辑器意图(参数):
    'str_replace_editor 的两种改动命令'
    命令=参数.get('command')
    路径=参数.get('path')
    if type(路径) is not str or 路径.strip()=='':
        return None
    if 命令=='create':
        文件文本=参数.get('file_text')
        if 'file_text' in 参数 and type(文件文本) is not str:
            return None
        return {'name':替换编辑器工具名,'diff':差异块(
            路径=路径,旧文=None,新文=文件文本 if type(文件文本) is str else '')}
    if 命令!='str_replace':
        return None
    旧文=参数.get('old_str')
    新文=参数.get('new_str')
    if 'old_str' in 参数 and type(旧文) is not str:
        return None
    if 'new_str' in 参数 and type(新文) is not str:
        return None
    return {'name':替换编辑器工具名,'diff':差异块(
        路径=路径,
        旧文=旧文 if type(旧文) is str else None,
        新文=新文 if type(新文) is str else '',
    )}


def _意图差异(块):
    'write、edit，以及 str_replace_editor 的 create 与 str_replace'
    已解析=解析工具调用(块)
    if 已解析 is None:
        return None
    参数=已解析['args']
    名称=已解析['name']
    if 名称==替换编辑器工具名:
        return _替换编辑器意图(参数)
    if 名称!=写入工具名 and 名称!=编辑工具名:
        return None
    路径=参数.get('file_path')
    if type(路径) is not str or 路径.strip()=='':
        return None
    if 名称==写入工具名:
        内容=参数.get('content')
        if type(内容) is not str:
            return None
        return {'name':写入工具名,'diff':差异块(路径=路径,旧文=None,新文=内容)}
    旧文=参数.get('old_string')
    新文=参数.get('new_string')
    if type(旧文) is not str or type(新文) is not str:
        return None
    if 'replace_all' in 参数 and type(参数['replace_all']) is not bool:
        return None
    return {'name':编辑工具名,'diff':差异块(
        路径=路径,旧文=旧文 if 旧文!='' else None,新文=新文)}


def _已应用差异(元数据):
    '合法 hunk、空数组标记 empty，或不可用 None'
    if type(元数据) is not dict:
        return None
    差异=元数据.get('diffs')
    if type(差异) is not list:
        return None
    if len(差异)==0:
        return 空差异
    return _收窄差异(差异)


def 解析差异卡(块):
    '''根 write、edit 与 str_replace_editor 的 create、replace。子调用走通用。

    成功但没有可用元数据时，write 用参数派生的整文差异，edit 不给卡；
    有元数据时把记录里的绝对路径换回调用方看到的那个。'''
    if 块.get('parentCallId') is not None:
        return None
    意图=_意图差异(块)
    if 意图 is None:
        已结算='kind' in 块
        if not 已结算 or 块.get('isError'):
            return None
        已有=_已应用差异(块.get('meta'))
        if 已有 is None or 已有==空差异:
            return None
        return 差异卡(差异列=已有)
    if 'kind' not in 块:
        return 差异卡(差异列=(意图['diff'],))
    if 意图['name']==替换编辑器工具名 or 块.get('isError'):
        return None
    已有=_已应用差异(块.get('meta'))
    if 已有 is None or 已有==空差异:
        if 意图['name']==写入工具名:
            return 差异卡(差异列=(意图['diff'],))
        return None
    记录路径=已记录绝对路径(块.get('meta'),'path')
    差异列=[]
    for 差异 in 已有:
        if 差异.路径==记录路径:
            差异列.append(差异块(路径=意图['diff'].路径,旧文=差异.旧文,新文=差异.新文))
        else:
            差异列.append(差异)
    return 差异卡(差异列=tuple(差异列))

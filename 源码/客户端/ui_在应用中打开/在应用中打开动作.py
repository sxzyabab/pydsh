'把已安装的目录应用接到共用分体按钮。'
from __future__ import annotations
from .控制器 import 应用变了
from .应用列表 import 应用标签键
from .打开目标按钮 import (
    打开应用,
    打开目标规格,
    打开目标控件,
    快捷键提示,
    打开操作,
)

__all__=['在应用中打开动作']

快捷键变了='shortcuts/changed'#快捷键服务广播


def 找本地打开(行表:object)->dict|None:
    '快捷键目录里 workspace.openLocal 那一行。没有就是 None'
    if type(行表) not in (list,tuple):
        return None
    for 行 in 行表:
        if type(行) is dict and 行.get('id')=='workspace.openLocal':
            return 行
    return None


class 在应用中打开动作(打开目标控件):
    '''目录分体按钮。没有能命名的应用时不画，只留一个空壳。
    控制器与快捷键服务由外层注入，本组件只读当前快照。'''
    必需份额=('控制器','快捷键','launch','choose','iconUrl')
    __监听事件__=(应用变了,快捷键变了)

    def 取路径(自身)->str|None:
        '这一轮要打开的目录。会话头另有来源，这里读份额'
        路径=自身.属性.get('absolutePath')
        return None if 路径 is None else str(路径)

    def 算应用列(自身)->list:
        '读应用表，只留能命名的那些'
        应用列=[]
        原始列=自身.属性['控制器'].读应用表()
        if type(原始列) in (list,tuple):
            for 标识 in 原始列:
                if 标识 not in 应用标签键:
                    continue
                应用列.append(打开应用(
                    标识=str(标识),
                    名称=应用标签键[标识],
                    图标=str(自身.属性['iconUrl'](标识)),
                ))
        return 应用列

    def 算快捷键(自身)->快捷键提示|None:
        '快捷键目录里的那一行，只取 keys 与 aria'
        行表=找本地打开(自身.属性['快捷键'].读目录())
        if type(行表) is not dict:
            return None
        键列=[]
        原始键=行表.get('keys')
        if type(原始键) in (list,tuple):
            for 键 in 原始键:
                键列.append(str(键))
        无障碍=行表.get('aria')
        if 无障碍 is not None:
            无障碍=str(无障碍)
        return 快捷键提示(键列=tuple(键列),无障碍=无障碍)

    def 读规格(自身)->打开目标规格:
        '应用表、上次选择、打开阶段与快捷键读成一份规格'
        应用列=自身.算应用列()
        选择=自身.属性['控制器'].读选择()
        默认标识=None
        for 应用 in 应用列:
            if 应用.标识==选择:
                默认标识=应用.标识
                break
        if 默认标识 is None and len(应用列)>0:
            默认标识=应用列[0].标识
        阶段='idle'
        操作=自身.属性['控制器'].读操作()
        if 操作.阶段 is not None:
            阶段=str(操作.阶段)
        路径=自身.取路径()
        启动=自身.属性['launch']
        选定=自身.属性['choose']

        def 执行(操作:打开操作)->str|None:
            '默认用当前应用。点了菜单里的应用再记住'
            if 操作.种类=='application':
                标识=操作.标识
            else:
                标识=默认标识
            try:
                启动(标识,路径)
            except Exception:
                return 'openError'
            if 操作.种类=='application':
                选定(标识)
            return None

        return 打开目标规格(
            种类='directory',
            应用列=tuple(应用列),
            默认标识=默认标识,
            是否忙碌=阶段=='busy',
            路径=None if 路径 is None else str(路径),
            快捷键=自身.算快捷键(),
            执行=执行,
        )

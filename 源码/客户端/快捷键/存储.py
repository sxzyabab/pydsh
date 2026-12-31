'快捷键偏好适配器。文档存在进程内，不经浏览器存储'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from types import SimpleNamespace as 简易命名空间
lazy from .协议 import 快捷键持久化

__all__=['快捷键存储键','Web快捷键存储','桌面快捷键存储']

快捷键存储键='dsh.keybindings.v1'


def Web快捷键存储(窗口:object,平台:str,发布:可调用)->object:
    '把一份进程内文档面接到共享事务协调器'
    盒={'原文':None}

    def 读()->object:
        '读原文'
        return 盒['原文']

    def 写(原文:object):
        '整份替换'
        盒['原文']=原文

    持久=快捷键持久化(简易命名空间(read=读,write=写),'web',平台,True,发布,窗口)#写前重读

    #别的页面改了这份键时重读；录制在 Web 上没有对应能力
    def 变更(事件:object):
        '同源其他页面写入或清空时重读'
        键=事件.key
        if 键 is None or 键==快捷键存储键:
            持久.读当前()

    窗口.addEventListener('storage',变更)

    def 获取(定义表:list)->dict:
        '安装目录并读当前'
        持久.设定定义(定义表)
        return 持久.读当前()

    def 编辑(编辑:dict,修订:str)->dict:
        '转发一次已核对编辑'
        return 持久.编辑(编辑,修订)

    def 订阅(监听:可调用)->可调用:
        'Web 没有主进程推送'

        def 拆除():
            '没有订阅可卸'
            return None

        return 拆除

    def 录制(活跃:bool):
        'Web 没有原生菜单加速器。活跃与桌面桥的签名一致'
        return None

    def 拆除():
        '卸监听并停止接受后续发布'
        窗口.removeEventListener('storage',变更)
        持久.拆除()

    return 简易命名空间(
        get=获取,
        edit=编辑,
        subscribe=订阅,
        recording=录制,
        dispose=拆除,
    )

def 桌面快捷键存储(窗口:object)->object|None:
    '读当前源的 preload 能力。没有桥时返回 None'
    桌面=getattr(窗口,'dshDesktop',None)#preload。桥值可能是 undefined
    if 桌面 == None:
        return None
    快捷=getattr(桌面,'shortcuts',None)#受限 API
    if 快捷 == None:
        return None
    return 快捷

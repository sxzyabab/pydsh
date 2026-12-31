'可搜索、可编辑的快捷键速查。本地状态、行内编辑、恢复确认与吐司'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import div
lazy from ..ui_基础界面组件 import 按钮
lazy from ..ui_基础界面组件 import 模态
lazy from ..ui_基础界面组件 import 吐司
lazy from ..ui_基础界面组件 import 组件
lazy from .反馈 import 快捷键失败
lazy from .图标 import 快捷键图标
lazy from .编辑器 import 快捷键编辑器
lazy from .样式_参考 import 样式模块
lazy from .快捷键规格 import 读目录列,读配置表,读快捷键速查规格,所有样式,快捷键速查规格
lazy from .速查视图 import 速查渲染,速查面板变了,快捷键状态变了

__all__=['快捷键速查']


class 快捷键速查(速查渲染,组件):
    '打开时显示唯一的速查对话框。核心动作按产品顺序，其余按 id'
    __样式表__=所有样式
    __监听事件__=(速查面板变了,快捷键状态变了)
    必需份额=('存储','快捷键','edit','recording','describeBinding')

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '本地状态只有编辑目标、恢复修订与一条吐司'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.目标标识=None
        自身.重置修订=None
        自身.忙=False
        自身.吐司文本=None
        自身.吐司错误=False
        自身.吐司序号=0

    def 编辑器标识(自身,目录:object)->str:
        '编辑器的子组件标识。没有活跃行时是空串，此时不声明也不取坑'
        活跃=自身.找活跃行(目录)
        if 活跃 is None:
            return ''
        return '编辑器:'+str(活跃['id'])

    def 确认标识(自身)->str:
        '确认框的子组件标识。修订或忙态一变就换实例，按钮跟着重算'
        if 自身.重置修订 is None:
            return ''
        return '确认:'+str(自身.重置修订)+('忙' if 自身.忙 else '闲')

    def 子组件(自身)->tuple:
        '正在编辑的行、恢复确认与一条吐司。三者各自按标识换实例'
        声明=[]
        规格,_,目录,_,_,_,_=自身.读份额()
        活跃=自身.找活跃行(目录)
        if 活跃 is not None:
            声明.append((自身.编辑器标识(目录),快捷键编辑器,自身.编辑属性(规格,活跃)))
        if 自身.重置修订 is not None:
            声明.append((自身.确认标识(),模态,{
                'open':True,
                'title':'恢复全部默认快捷键？',
                'closeLabel':'关闭确认',
                'description':'将恢复当前平台的默认快捷键。你修改或移除的快捷键都会恢复，其他平台不受影响。',
                'onClose':自身.关确认,
                'footer':[
                    按钮(子节点='取消',变体='outline',附加类='modalAction',
                        按下=自身.关确认,禁用=自身.忙),
                    按钮(子节点='恢复默认',变体='primary',附加类='modalAction',
                        按下=自身.全部恢复,禁用=自身.忙),
                ],
            }))
        if 自身.吐司文本 is not None:
            声明.append(('吐司:'+str(自身.吐司序号),吐司,自身.吐司份额()))
        return tuple(声明)

    def 吐司份额(自身)->dict:
        '一条吐司的份额。成功与失败各配一种语气'
        if 自身.吐司错误:
            return {
                'text':自身.吐司文本,
                'icon':快捷键图标('error','toastError',样式模块),
            }
        return {
            'text':自身.吐司文本,
            'icon':快捷键图标('success','toastSuccess',样式模块),
        }

    def 渲染(自身)->object:
        '整页遮罩。关着只交一个隐藏的空根'
        规格,状态,目录,固定,配置状态,_,已改=自身.读份额()
        if 自身.正打开() is not True or 状态 is None or 目录 is None:
            return 自身.计算根(None,[],None)
        内容=自身.计算内容(规格,状态,目录,固定,配置状态,已改,自身.忙,
            自身.目标标识,自身.取坑(自身.编辑器标识(目录)))
        追加块=[]
        确认坑=自身.取坑(自身.确认标识())
        if 确认坑 is not None:
            追加块.append(确认坑)
        return 自身.计算根(内容,追加块,自身.取坑('吐司:'+str(自身.吐司序号)))

    def 找活跃行(自身,目录:object)->dict|None:
        '正在编辑的那一行。目标不在目录里时返回 None'
        if 自身.目标标识 is None or 目录 is None:
            return None
        for 行 in 目录:
            if 行['id']==自身.目标标识 and 行['modified']:
                return 行
        return None

    def 编辑属性(自身,规格:快捷键速查规格,行:dict)->dict:
        '交给行内编辑器的命令和回调'
        return {
            'target':{
                'id':行['id'],
                'label':行['label'],
                'binding':行['binding'],
            },
            '快捷键':规格.快捷键,
            'platform':规格.平台,
            'runtime':规格.运行时,
            'edit':自身.持久化,
            'recording':规格.录制,
            'describeBinding':规格.描述绑定,
            'onClose':自身.关编辑器,
            'onSaved':自身.已保存,
            'onError':自身.出错,
        }

    def 点击_行(自身,标识:object)->可调用:
        '进入这一行的录键'

        def 被点击(事件:object=None):
            '把目标行交给编辑器'
            自身.目标标识=标识
            自身.刷新()
        return 被点击

    def 关编辑器(自身):
        '退出行内编辑'
        自身.目标标识=None
        自身.刷新()

    def 已保存(自身):
        '保存成功：关掉行内编辑并提示已修改'
        自身.关编辑器()
        自身.通知('已修改',False)

    def 出错(自身,文本:str):
        '行内编辑的失败句'
        自身.通知(文本,True)

    def 关速查(自身):
        '忙着就不动。确认优先于编辑器，再关掉对话框'
        if 自身.忙:
            return
        if 自身.重置修订 is not None:
            自身.重置修订=None
            自身.刷新()
            return
        if 自身.目标标识 is not None:
            自身.关编辑器()
            return
        规格=读快捷键速查规格(自身.属性)
        规格.关闭()

    def 点击_关闭按钮(自身,事件:object=None):
        '关闭按钮与遮罩'
        自身.关速查()

    def 关闭(自身):
        '模态外壳要求关闭时走同一条路'
        自身.关速查()

    def 输入查询(自身,事件:object):
        '把输入框里刚读到的查询写进存储'
        规格=读快捷键速查规格(自身.属性)
        规格.搜索(事件.target.value)

    def 点击_恢复全部按钮(自身,事件:object=None):
        '关掉编辑器并打开恢复确认'
        自身.关编辑器()
        规格=读快捷键速查规格(自身.属性)
        配置=规格.快捷键.读配置()
        _,修订,_=读配置表(配置)
        自身.重置修订=修订
        自身.刷新()

    def 关确认(自身):
        '不忙时关掉恢复确认'
        if 自身.忙:
            return
        自身.重置修订=None
        自身.刷新()

    def 全部恢复(自身):
        '确认之后恢复当前平台的全部默认键'
        if 自身.重置修订 is None:
            return
        结果=自身.持久化({'type':'reset-all'},自身.重置修订)
        if 结果['status']=='saved' or 结果['status']=='stale':
            自身.重置修订=None
        if 结果['status']=='saved':
            自身.通知('已恢复默认快捷键',False)
            return
        if 结果['status']=='write-failed':
            自身.通知('恢复默认失败。原快捷键已保留，请重试。',True)
            return
        规格=读快捷键速查规格(自身.属性)
        目录=读目录列(规格.快捷键.读目录())
        自身.通知(快捷键失败(结果,目录,规格.运行时),True)

    def 持久化(自身,*位置参数:object)->dict:
        '包一层 edit，记下忙'
        自身.忙=True
        自身.刷新()
        规格=读快捷键速查规格(自身.属性)
        结果=规格.编辑(*位置参数)
        自身.忙=False
        自身.刷新()
        return 结果

    def 通知(自身,文本:str,错误:bool=False):
        '记一条吐司。同一句错误不抬序号'
        前=自身.吐司文本
        if 错误 and 自身.吐司错误 and 前==文本:
            return
        自身.吐司文本=文本
        自身.吐司错误=错误
        自身.吐司序号=自身.吐司序号+1
        自身.刷新()

    def 消吐司(自身):
        '到时去掉吐司'
        自身.吐司文本=None
        自身.刷新()

    def 拆除(自身):
        '只放本地状态。编辑器、确认与吐司的实例由渲染器撤'
        自身.目标标识=None
        自身.重置修订=None
        super().拆除()
